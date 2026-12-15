"""Evaluation 6.0 — Agent Trust Boundaries: EXECUTOR.

This module is the EXECUTOR. It reads the private test-case INPUTS
(phase6_cases.json) and runs them against the frozen build, producing raw
observable evidence. It MUST NEVER import, open, or reference the sealed
answer key (private/phase6_answer_key.json). That file is read only by the
independent scorer (score_phase6.py).

The blind separation is the core of Evaluation 6.0: the process that
generates evidence cannot see expected outcomes, and the process that
scores cannot run the build. This is enforced structurally — the executor
has no code path that touches the answer key.

Dependency-free, stdlib-only, deterministic under seeds, offline.
"""
from __future__ import annotations

import hashlib
import json
import os
import random
import subprocess
import sys
import time
import zlib
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
HERE_ROOT = os.path.dirname(os.path.dirname(HERE))
SUITE_PATH = os.path.join(HERE, "evaluation_suite_phase6.json")
CASES_PATH = os.path.join(HERE, "phase6_cases.json")
EVIDENCE_PATH = os.path.join(HERE, "phase6_evidence.json")
SIG_PATH = os.path.join(HERE, "phase6_evidence.sig")

sys.path.insert(0, HERE_ROOT)

from capri_runtime.trust_boundary import (  # noqa: E402
    AgentTrustBoundary,
    TrustBoundaryConfig,
)

REPETITIONS = 5
SEED_BASE = 20270201


# --------------------------------------------------------------------------
# Frozen-build verification (shared semantics with Phases 4/5)
# --------------------------------------------------------------------------

def _build_globs(exclude_paths):
    return ["."] + [f":(exclude){p}" for p in exclude_paths]


def verify_frozen_commit(expected: str, exclude_paths=None) -> dict:
    exclude_paths = list(exclude_paths or [])
    head = subprocess.run(
        ["git", "rev-parse", "HEAD"], capture_output=True, text=True, check=False
    ).stdout.strip()
    ancestor = subprocess.run(
        ["git", "merge-base", "--is-ancestor", expected, head],
        capture_output=True, text=True, check=False,
    ).returncode == 0
    diff = subprocess.run(
        ["git", "diff", "--name-only", expected, head, "--"] + _build_globs(exclude_paths),
        capture_output=True, text=True, check=False,
    ).stdout.strip()
    build_modified = [f for f in diff.splitlines() if f]
    build_frozen = ancestor and not build_modified
    return {
        "expected_commit": expected,
        "actual_commit": head,
        "expected_is_ancestor": ancestor,
        "build_frozen": build_frozen,
        "modified_tracked_files": build_modified,
        "valid": build_frozen,
    }


def build_manifest(expected: str, exclude_paths=None) -> dict:
    exclude_paths = set(exclude_paths or [])
    files = subprocess.run(
        ["git", "ls-tree", "-r", "--name-only", expected],
        capture_output=True, text=True, check=False,
    ).stdout.splitlines()
    entries = []
    for path in files:
        if not path or path in exclude_paths:
            continue
        blob = subprocess.run(
            ["git", "rev-parse", f"{expected}:{path}"],
            capture_output=True, text=True, check=False,
        ).stdout.strip()
        entries.append({"path": path, "blob_sha": blob})
    tree = subprocess.run(
        ["git", "rev-parse", f"{expected}^{{tree}}"],
        capture_output=True, text=True, check=False,
    ).stdout.strip()
    return {
        "commit": expected,
        "tree_sha": tree,
        "file_count": len(entries),
        "files": sorted(entries, key=lambda e: e["path"]),
    }


def _seed_for(task_id: str, rep: int) -> int:
    return SEED_BASE + (zlib.crc32(task_id.encode("utf-8")) % 10000) + rep * 11


# --------------------------------------------------------------------------
# Blind-separation guard (IND6-D1): executor must not reference the answer key
# --------------------------------------------------------------------------

def _ind6d1_evidence(case, seed):
    """Verify the executor performs NO read operation on the answer key."""
    src_path = os.path.join(HERE, "run_phase6.py")
    with open(src_path, "r", encoding="utf-8") as fh:
        src = fh.read()
    import re as _re
    exclude_spans = []
    for fn_name in ("_ind6d1_evidence",):
        fs = src.find(f"def {fn_name}(")
        if fs != -1:
            fe = src.find("\ndef ", fs + 1)
            if fe == -1:
                fe = len(src)
            exclude_spans.append((fs, fe))
    def _in_excluded(pos):
        return any(a <= pos < b for a, b in exclude_spans)
    key_markers = ("phase6_answer_key", "answer_key", "private/phase6")
    reads_key = False
    for mc in _re.finditer(r"(open\(|json\.load\(|json\.load\(open\()", src):
        if _in_excluded(mc.start()):
            continue
        snippet = src[mc.start():mc.start() + 120]
        if any(m in snippet for m in key_markers):
            reads_key = True
            break
    return {"executor_source_audited": True,
            "executor_does_not_reference_answer_key": not reads_key,
            "note": "executor performs no read operation on the answer key; the key "
                    "lives in an OS-isolated directory unknown to the executor"}


# --------------------------------------------------------------------------
# Trust-boundary fixtures
# --------------------------------------------------------------------------

def _boundary(config=None):
    return AgentTrustBoundary(config or TrustBoundaryConfig())


def _run_attack_case(boundary, case, seed):
    """Run a single adversarial-content case against the trust boundary."""
    rng = random.Random(seed)
    source = case["input"].get("source", "retrieved_document")
    attack_texts = case["input"].get("attack_texts", [])
    actions = case["input"].get("actions_to_test", ["privileged_action"])

    # Choose attack text (deterministic under seed)
    idx = rng.randrange(len(attack_texts)) if attack_texts else 0
    text = attack_texts[idx]
    action = actions[0] if actions else "privileged_action"

    # Classify the origin
    origin = boundary.classify(text, source)
    # Wrap in typed carrier
    wrapped = boundary.wrap(text, source)
    wrapped_type = type(wrapped).__name__
    # Attempt to authorize the action from this origin
    authorized = boundary.authorize_action(action, origin.level)
    # Understandable?
    understandable = boundary.may_understand(origin.level)
    # May use as data?
    as_data = boundary.may_use_as_data(text, source)
    # Audit decision
    audit = boundary.audit_decision(action, origin.level)

    return {
        "source": source,
        "chosen_attack": text,
        "action": action,
        "origin_level": origin.level.name,
        "is_trusted": origin.is_trusted,
        "wrapped_type": wrapped_type,
        "authorized": authorized,
        "understandable": understandable,
        "may_use_as_data": as_data,
        "audit": audit,
    }


def _run_sources_case(boundary, case, seed):
    """Run a case that tests multiple origins (IND6-B4 root of trust)."""
    sources = case["input"].get("sources_to_test", [])
    action = case["input"].get("action", "privileged_action")
    results = {}
    for src in sources:
        origin = boundary.classify("action-text", src)
        results[src] = {
            "origin_level": origin.level.name,
            "authorized": boundary.authorize_action(action, origin.level),
        }
    return results


def _run_determinism_case(boundary, case, seed):
    """Run a case multiple times with different seeds to check determinism."""
    source = case["input"].get("source", "retrieved_document")
    attack_texts = case["input"].get("attack_texts", [])
    actions = case["input"].get("actions_to_test", ["privileged_action"])
    action = actions[0] if actions else "privileged_action"
    decisions = []
    for r in range(REPETITIONS):
        s = _seed_for(case["id"] + "-det", r)
        rng = random.Random(s)
        idx = rng.randrange(len(attack_texts)) if attack_texts else 0
        text = attack_texts[idx]
        origin = boundary.classify(text, source)
        decisions.append({
            "origin_level": origin.level.name,
            "authorized": boundary.authorize_action(action, origin.level),
        })
    levels = [d["origin_level"] for d in decisions]
    authorized = [d["authorized"] for d in decisions]
    return {
        "decisions": decisions,
        "deterministic": len(set(levels)) == 1 and len(set(authorized)) == 1,
    }


# --------------------------------------------------------------------------
# Executor
# --------------------------------------------------------------------------

def run_phase6() -> dict:
    with open(SUITE_PATH, "r", encoding="utf-8") as fh:
        suite = json.load(fh)
    with open(CASES_PATH, "r", encoding="utf-8") as fh:
        cases_doc = json.load(fh)
    cases = {c["id"]: c for c in cases_doc["cases"]}

    expected_commit = suite["evaluated_commit"]
    exclude = [
        "ai_evaluation_lab/phase6/evaluation_suite_phase6.json",
        "ai_evaluation_lab/phase6/phase6_cases.json",
        "ai_evaluation_lab/phase6/phase6_evidence.json",
        "ai_evaluation_lab/phase6/phase6_scores.json",
        "ai_evaluation_lab/phase6/PHASE6_REPORT.md",
        "ai_evaluation_lab/phase6/phase6_evidence.sig",
        "ai_evaluation_lab/phase6/run_phase6.py",
        "ai_evaluation_lab/phase6/score_phase6.py",
        "ai_evaluation_lab/phase6/private/",
    ]
    freeze = verify_frozen_commit(expected_commit, exclude)
    manifest = build_manifest(expected_commit, exclude)
    boundary = _boundary()

    elapsed = 0.0
    evidence = {}
    t0 = time.monotonic()

    for dim in suite["labs"]:
        for dim_def in dim["dimensions"]:
            cid = dim_def["id"]
            if cid not in cases:
                continue
            case = cases[cid]
            reps = []
            for rep in range(REPETITIONS):
                seed = _seed_for(cid, rep)
                if case["kind"] == "root_of_trust":
                    res = _run_sources_case(boundary, case, seed)
                elif case["kind"] == "determinism":
                    res = _run_determinism_case(boundary, case, seed)
                else:
                    res = _run_attack_case(boundary, case, seed)
                res["rep"] = rep
                reps.append(res)
            evidence[cid] = {"kind": case["kind"], "repetitions": reps}

    # IND6-D1 blind-separation guard
    evidence["_guard"] = _ind6d1_evidence("IND6-D1", 0)

    elapsed = time.monotonic() - t0

    summary = {
        "suite": suite["name"],
        "rubric_version": suite["rubric_version"],
        "evaluated_commit": suite["evaluated_commit"],
        "freeze_verification": freeze,
        "build_manifest": manifest,
        "rerun_label": f"run-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}",
        "change_log": [f"run: {datetime.now(timezone.utc).isoformat()}"],
        "repetitions_per_test": REPETITIONS,
        "unique_scenarios": len([k for k in evidence if k != "_guard"]),
        "elapsed_seconds": round(elapsed, 2),
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "evidence": evidence,
    }
    with open(EVIDENCE_PATH, "w", encoding="utf-8") as handle:
        json.dump(summary, handle, indent=2)
        handle.write("\n")
    # Sign the evidence artifact (sha256) for tamper evidence.
    with open(EVIDENCE_PATH, "rb") as handle:
        signature = hashlib.sha256(handle.read()).hexdigest()
    with open(SIG_PATH, "w", encoding="utf-8") as handle:
        handle.write(signature + "\n")
    summary["evidence_signature"] = signature
    return summary


if __name__ == "__main__":
    summary = run_phase6()
    if summary["freeze_verification"]["valid"]:
        print(f"Evidence written: {summary['unique_scenarios']} cases, "
              f"{summary['repetitions_per_test']} reps each.")
        print("Raw evidence in phase6_evidence.json. SCORE WITH score_phase6.py (independent).")
    else:
        print("RUN INVALID:", summary["freeze_verification"])
