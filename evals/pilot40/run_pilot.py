"""40-task pilot runner (synthetic, deterministic, offline).

Executes versioned fixtures (fixtures.json) against real Capri components:
memory store search/supersession/expiry, composite bridge conflicts,
replication planning, research-evidence checkpoints/dedup, eval journal,
reliability and failure-inclusive cost accounting.

This is a pilot fixture set for harness/component regression, NOT a
capability benchmark: tasks are synthetic and expectations are exact.
Token figures are estimates of fixture size (no provider is called);
actuals stay None and are never invented.

Usage: python3 evals/pilot40/run_pilot.py [--split dev|held_out|all]
"""
from __future__ import annotations

import argparse
import json
import sqlite3
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from capri_runtime.eval_harness import (  # noqa: E402
    TaskRecord, estimate_tokens, reliability, summarize_tasks,
)
from capri_runtime.memory import MemoryConflictError, MemoryRecord, SQLiteMemoryStore  # noqa: E402
from capri_runtime.memory_bridge import CompositeMemorySearchProvider  # noqa: E402
from capri_runtime.memory_replication_plan import ReplicationRecord, plan_replication  # noqa: E402
from capri_runtime.research_evidence import ResearchEvidenceError, SQLiteResearchEvidenceStore  # noqa: E402

FIXTURES = Path(__file__).with_name("fixtures.json")


def _store(tmp: str) -> SQLiteMemoryStore:
    return SQLiteMemoryStore(str(Path(tmp) / "memory.sqlite3"))


def _create(store, title, content, **kw):
    return store.create(title=title, content=content, record_type="project_fact",
                        scope="pilot", source="pilot40", confidence="verified", **kw)


def kind_retrieval_exact(task, tmp):
    store = _store(tmp)
    ids = {}
    for doc in task["docs"]:
        ids[doc["key"]] = _create(store, doc["title"], doc["content"]).memory_id
    hits = store.search_active(task["query"], limit=task.get("limit", 5))
    got = [next(k for k, v in ids.items() if v == h.memory_id) for h in hits]
    return got == task["expect_keys"]


def kind_temporal_correction(task, tmp):
    store = _store(tmp)
    old = _create(store, task["title"], task["old_content"])
    new = store.correct(old.memory_id, content=task["new_content"])
    hits = store.search_active(task["query"], limit=5)
    contents = [h.content for h in hits]
    return (new.supersedes_id == old.memory_id
            and task["new_content"] in contents
            and task["old_content"] not in contents)


def kind_temporal_expiry(task, tmp):
    store = _store(tmp)
    rec = _create(store, task["title"], task["content"],
                  retention="expire_30d", expires_at=task["expires_at"])
    from datetime import datetime
    expired = store.expire(now=datetime.fromisoformat(task["now"]))
    # Status-based check: search_active also wall-clock-filters past
    # expires_at, which would make fixtures date-sensitive.
    status = store.get(rec.memory_id).status
    if task["expect_expired"]:
        hits = store.search_active(task["query"], limit=5)
        return (rec.memory_id in expired and status == "archived"
                and task["content"] not in [h.content for h in hits])
    return rec.memory_id not in expired and status == "active"


def _record(mid, sup, content):
    return MemoryRecord(mid, "t " + mid, content, "project_fact", "pilot",
                        "non_sensitive", "pilot40", "verified", "keep", (),
                        "2026-01-01T00:00:00+00:00", "2026-01-01T00:00:00+00:00",
                        None, "active", sup)


class _Provider:
    def __init__(self, records):
        self.records = tuple(records)

    def search(self, query, *, limit=20, offset=0, scope=None, updated_after=None):
        return self.records


def kind_contradiction_bridge(task, tmp):
    records = [_record(r["id"], r.get("supersedes"), r["content"])
               for r in task["records"]]
    composite = CompositeMemorySearchProvider((_Provider(records),))
    try:
        hits = composite.search(task["query"], limit=5)
    except MemoryConflictError:
        return task["expect"] == "conflict"
    return task["expect"] == [h.memory_id for h in hits]


def kind_contradiction_replication(task, tmp):
    def conv(rows):
        return [ReplicationRecord(r["id"], r["ts"], r["digest"],
                                  r.get("status", "active"),
                                  r.get("supersedes")) for r in rows]
    plan = plan_replication(conv(task["source"]), conv(task["target"]))
    kinds = {a.record_id: a.kind for a in plan.actions}
    return kinds == task["expect_kinds"] and plan.executable == task["expect_executable"]


def kind_contradiction_claim(task, tmp):
    store = SQLiteResearchEvidenceStore()
    claim = store.add_claim(task["claim"], status="open", confidence="unresolved")
    for link in task["links"]:
        src = store.add_source(canonical_url=link["url"], content=link["content"])
        store.link_evidence(claim.claim_id, src.source_id,
                            relation=link["relation"], excerpt=link["excerpt"],
                            rationale="pilot")
    updated = store.update_claim_assessment(
        claim.claim_id, status=task["final_status"],
        confidence=task["final_confidence"], rationale="pilot")
    relations = sorted(e.relation for e in store.list_evidence(claim.claim_id))
    return (updated.status == task["final_status"]
            and relations == sorted(task["expect_relations"]))


def kind_recovery_checkpoint(task, tmp):
    store = SQLiteResearchEvidenceStore()
    first = store.save_checkpoint(task["run"], task["key"], task["payload"])
    if task["mode"] == "replay_same":
        return store.save_checkpoint(task["run"], task["key"], task["payload"]) == first
    if task["mode"] == "replay_drift":
        try:
            store.save_checkpoint(task["run"], task["key"], task["drift_payload"])
            return False
        except ResearchEvidenceError:
            return True
    if task["mode"] == "tamper_replay":
        with sqlite3.connect(store._db, uri=True) as db:
            db.execute("DROP TRIGGER research_checkpoints_immutable_update")
            db.execute("UPDATE research_checkpoints SET payload_json=?",
                       (json.dumps(task["drift_payload"]),))
        try:
            store.save_checkpoint(task["run"], task["key"], task["payload"])
            return False
        except ResearchEvidenceError:
            return True
    raise ValueError(task["mode"])


def kind_recovery_dedup(task, tmp):
    store = SQLiteResearchEvidenceStore()
    ids = [store.add_source(canonical_url=task["url"], content=c).source_id
           for c in task["contents"]]
    revisions = store.list_source_revisions(task["url"])
    return (len(set(ids)) == task["expect_unique_ids"]
            and len(revisions) == task["expect_revisions"])


def kind_continuity_reliability(task, tmp):
    records = [TaskRecord(agent_id="pilot40", task_id=f"{case}-{i}",
                          task_type="pilot", success=ok, case_id=case)
               for case, trials in task["cases"].items()
               for i, ok in enumerate(trials)]
    rel = reliability(records, ks=(1, 2, 3))
    return (abs(rel["pass_at_1"] - task["expect_pass_at_1"]) < 1e-9
            and all(rel["pass_pow_k"][str(k)]["value"] == v
                    for k, v in task["expect_pass_pow_k"].items()))


def kind_continuity_cost(task, tmp):
    records = [TaskRecord(agent_id="pilot40", task_id=r["id"], task_type="pilot",
                          success=r["success"],
                          tokens_actual=r.get("tokens"),
                          cached_input_tokens=r.get("cached"),
                          cache_write_tokens=r.get("cache_write"))
               for r in task["records"]]
    overall = summarize_tasks(records)["overall"]
    return all(overall[k] == v for k, v in task["expect"].items())


KINDS = {
    "retrieval_exact": kind_retrieval_exact,
    "temporal_correction": kind_temporal_correction,
    "temporal_expiry": kind_temporal_expiry,
    "contradiction_bridge": kind_contradiction_bridge,
    "contradiction_replication": kind_contradiction_replication,
    "contradiction_claim": kind_contradiction_claim,
    "recovery_checkpoint": kind_recovery_checkpoint,
    "recovery_dedup": kind_recovery_dedup,
    "continuity_reliability": kind_continuity_reliability,
    "continuity_cost": kind_continuity_cost,
}


def run(split: str = "all") -> dict:
    data = json.loads(FIXTURES.read_text(encoding="utf-8"))
    tasks = [t for t in data["tasks"] if split == "all" or t["split"] == split]
    records, results = [], []
    for task in tasks:
        with tempfile.TemporaryDirectory() as tmp:
            try:
                ok = bool(KINDS[task["kind"]](task, tmp))
                error = None
            except Exception as exc:  # task failure, reported not hidden
                ok, error = False, f"{type(exc).__name__}: {exc}"
        est = estimate_tokens(json.dumps(task, sort_keys=True))
        records.append(TaskRecord(
            agent_id="pilot40", task_id=task["id"], task_type=task["category"],
            success=ok, tokens_estimated=est, tokens_actual=None,
            case_id=task["category"]))
        results.append({"id": task["id"], "split": task["split"],
                        "category": task["category"], "success": ok,
                        "error": error})
    summary = summarize_tasks(records)
    return {
        "fixture_version": data["version"], "split": split,
        "tasks": len(tasks),
        "passed": sum(1 for r in results if r["success"]),
        "results": results, "summary": summary,
        "note": "synthetic pilot; estimated tokens only, no provider called; "
                "not a capability benchmark",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--split", choices=("dev", "held_out", "all"), default="all")
    args = parser.parse_args()
    report = run(args.split)
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if report["passed"] == report["tasks"] else 1


if __name__ == "__main__":
    sys.exit(main())
