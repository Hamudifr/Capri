"""
CAPRI — MEMORY DIGEST (Layer 24)

Adapted from the last30days-skill pattern: one structured rollup of
"what happened recently". The swarm keeps a rich memory (ledger,
evolving lexicon, audit, hardening, convergence, transfer,
curriculum records) — the digest reads that REAL memory over the last
N days and rolls it up into a single honest summary:

  - per-day activity (events, solves, quiet days)
  - per-class solve activity (runs, optimal)
  - risk trajectory (audit levels and hardening/convergence verdicts
    over time)
  - learnings (lexicon signals adopted, per class)
  - artifacts (the persisted result files and their sizes)

Every number comes from the persisted record — nothing is recalled or
invented. Days with no activity are shown as quiet, not filled in.
"""
from __future__ import annotations

import json
import os
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

# memory files the digest reads (all persisted, all real)
MEMORY_FILES = {
    "ledger": "skill_usage_ledger.jsonl",
    "lexicon": "evolving_lexicon.jsonl",
    "audit": "audit_results.jsonl",
    "hardening": "hardening_results.jsonl",
    "convergence": "convergence_results.jsonl",
    "transfer": "transfer_results.jsonl",
    "curriculum": "curriculum_results.jsonl",
}


class MemoryDigest:
    """Rollup of the swarm's persisted memory over the last N days."""

    def __init__(self, memory_dir: str = ".",
                 results_path: str = "digest_results.jsonl") -> None:
        self.memory_dir = memory_dir
        self.results_path = results_path

    # ---- loading ----------------------------------------------
    def _load(self, name: str) -> List[dict]:
        path = os.path.join(self.memory_dir, MEMORY_FILES[name])
        out = []
        if not os.path.exists(path):
            return out
        with open(path) as f:
            for line in f:
                line = line.strip()
                if line:
                    try:
                        out.append(json.loads(line))
                    except json.JSONDecodeError:
                        pass
        return out

    def _day(self, ts: str) -> Optional[str]:
        if not ts:
            return None
        try:
            dt = datetime.fromisoformat(ts.replace("Z", "+00:00"))
            return dt.astimezone(timezone.utc).strftime("%Y-%m-%d")
        except (ValueError, TypeError):
            return None

    # ---- sections --------------------------------------------
    def _activity(self, ledger: List[dict], cutoff: datetime) -> dict:
        per_day: Dict[str, int] = defaultdict(int)
        quiet_days: List[str] = []
        today = datetime.now(timezone.utc).date()
        for r in ledger:
            d = self._day(r.get("ts", ""))
            if not d:
                continue
            dt = datetime.strptime(d, "%Y-%m-%d").replace(
                tzinfo=timezone.utc)
            if dt < cutoff:
                continue
            per_day[d] += 1
        # quiet days within the window
        span = (today - cutoff.date()).days + 1
        for i in range(span):
            day = (cutoff.date() + timedelta(days=i)).isoformat()
            if day not in per_day:
                quiet_days.append(day)
        return {
            "days_in_window": span,
            "active_days": sorted(per_day),
            "events_per_day": dict(sorted(per_day.items())),
            "total_events": sum(per_day.values()),
            "quiet_days": quiet_days,
        }

    def _class_activity(self, ledger: List[dict],
                        cutoff: datetime) -> dict:
        runs = defaultdict(lambda: {"runs": 0, "optimal": 0})
        for r in ledger:
            if not (r.get("problem_class")
                    and isinstance(r.get("solve"), dict)):
                continue
            d = self._day(r.get("ts", ""))
            if not d:
                continue
            if datetime.strptime(d, "%Y-%m-%d").replace(
                    tzinfo=timezone.utc) < cutoff:
                continue
            c = r["problem_class"]
            runs[c]["runs"] += 1
            if r["solve"].get("optimal"):
                runs[c]["optimal"] += 1
        return dict(sorted(runs.items()))

    def _risk_trajectory(self, audits: List[dict],
                         hardening: List[dict],
                         convergence: List[dict]) -> List[dict]:
        traj = []
        for r in audits:
            traj.append({
                "day": self._day(r.get("generated_at", "")),
                "kind": "audit",
                "level": r.get("overall_risk", {}).get("level"),
                "flags": r.get("overall_risk", {}).get("risks", []),
            })
        for r in hardening:
            traj.append({
                "day": self._day(r.get("generated_at", "")),
                "kind": "hardening",
                "level": r.get("hardened_overall", {}).get("level"),
                "flags_cleared": r.get("delta", {}).get("flags_cleared", []),
            })
        for r in convergence:
            traj.append({
                "day": self._day(r.get("generated_at", "")),
                "kind": "convergence",
                "verdict": r.get("verdict"),
                "final_level": r.get("final_overall", {}).get("level"),
            })
        traj.sort(key=lambda e: e.get("day") or "")
        return traj

    def _learnings(self, lexicon: List[dict],
                   cutoff: datetime) -> dict:
        per_class: Counter = Counter()
        total = 0
        for r in lexicon:
            if r.get("kind") != "learned":
                continue
            d = self._day(r.get("ts", r.get("learned_at", ""))
                          or datetime.now(timezone.utc).isoformat())
            if not d:
                continue
            if datetime.strptime(d, "%Y-%m-%d").replace(
                    tzinfo=timezone.utc) < cutoff:
                continue
            for sig in r.get("signals", []):
                total += 1
                per_class[r.get("cls", "?")] += 1
        return {"signals_adopted": total,
                "signals_per_class": dict(per_class)}

    def _artifacts(self) -> List[dict]:
        arts = []
        for name, fname in MEMORY_FILES.items():
            path = os.path.join(self.memory_dir, fname)
            if os.path.exists(path):
                with open(path) as f:
                    lines = sum(1 for l in f if l.strip())
                arts.append({
                    "file": fname, "records": lines,
                    "size_bytes": os.path.getsize(path),
                })
        return arts

    # ---- orchestrate -----------------------------------------
    def run(self, days: int = 30) -> dict:
        cutoff = datetime.now(timezone.utc) - timedelta(days=days)
        ledger = self._load("ledger")
        lexicon = self._load("lexicon")
        result = {
            "generated_at": datetime.now(timezone.utc).strftime(
                "%Y-%m-%dT%H:%M:%SZ"),
            "window_days": days,
            "cutoff": cutoff.strftime("%Y-%m-%d"),
            "activity": self._activity(ledger, cutoff),
            "class_activity": self._class_activity(ledger, cutoff),
            "risk_trajectory": self._risk_trajectory(
                self._load("audit"), self._load("hardening"),
                self._load("convergence")),
            "learnings": self._learnings(lexicon, cutoff),
            "artifacts": self._artifacts(),
        }
        self._persist(result)
        return result

    def _persist(self, report: dict) -> None:
        try:
            with open(self.results_path, "a") as f:
                f.write(json.dumps(report) + "\n")
        except OSError:
            pass


def run_digest(memory_dir: str = ".", days: int = 30,
               results_path: str = "digest_results.jsonl") -> dict:
    """Public API: digest the swarm's memory over the last N days."""
    return MemoryDigest(memory_dir=memory_dir,
                        results_path=results_path).run(days=days)


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(
        description="CAPRI memory digest (Layer 24)")
    ap.add_argument("--memory-dir", default=".")
    ap.add_argument("--days", type=int, default=30)
    ap.add_argument("--results", default="digest_results.jsonl")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    report = run_digest(args.memory_dir, args.days, args.results)
    if args.json:
        print(json.dumps(report, indent=2, default=str))
    else:
        print("=" * 72)
        print(f"CAPRI MEMORY DIGEST — last {args.days} days")
        print("=" * 72)
        a = report["activity"]
        print(f"activity: {a['total_events']} events over "
              f"{len(a['active_days'])} active days "
              f"({a['days_in_window']}-day window, "
              f"{len(a['quiet_days'])} quiet)")
        ca = report["class_activity"]
        if ca:
            print("classes: " + ", ".join(
                f"{c} {v['runs']}r/{v['optimal']}opt" for c, v in ca.items()))
        rt = report["risk_trajectory"]
        if rt:
            print("risk trajectory:")
            for e in rt:
                if e["kind"] == "audit":
                    print(f"  {e['day']} audit   -> {e['level']} "
                          f"{e['flags']}")
                elif e["kind"] == "hardening":
                    print(f"  {e['day']} harden   -> {e['level']} "
                          f"cleared={e['flags_cleared']}")
                else:
                    print(f"  {e['day']} converge -> {e['verdict']} "
                          f"final={e['final_level']}")
        lg = report["learnings"]
        print(f"learnings: {lg['signals_adopted']} signals adopted "
              f"({lg['signals_per_class']})")
        print(f"artifacts: {len(report['artifacts'])} memory files")
        print(f"\ndigest persisted -> {args.results}")
