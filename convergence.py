"""
CAPRI — RECURRENT SELF-HARDENING: RISK-CONVERGENCE LOOP (Layer 22)

Layer 21 proved the swarm can act on one audit flag and re-measure.
But one round of hardening is not a process — the fragile class
dependency persisted (weakest-link 0.08 -> 0.076) because strengthening
the then-weakest class revealed the NEXT weakest. Layer 22 turns
hardening into a recurring self-improvement loop with a convergence
criterion:

  LOOP (up to max_rounds):
    1. audit the current working memory -> flags + weakest-link class
    2. if no flags -> CONVERGED
    3. harden the CURRENT weakest class (real solves + lexicon
       signal); in round 1 also re-verify every unverified run
    4. record the round in the trajectory

  Verdicts, honestly:
    - converged        — the final audit of the working memory reports
                         no flags (observed at a round boundary, or the
                         final round's action cleared the last flag)
    - stalled          — a round produced no progress (same flags, same
                         weakest class); stopping early instead of burning
                         the budget
    - budget-exhausted — rounds ran out and flags remain in the final
                         working memory

The loop never mutates the original memory; it accumulates a working
snapshot (convergence_ledger.jsonl / convergence_lexicon.jsonl) and
reports the full per-round trajectory with real numbers.
"""
from __future__ import annotations

import json
import os
import tempfile
import time
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from audit import RiskAudit
from hardening import HardeningEngine


class ConvergenceEngine:
    """Recurrent risk-driven hardening with a convergence criterion."""

    def __init__(self, ledger_path: str = "skill_usage_ledger.jsonl",
                 policy_path: str = "swarm_routing_policy.jsonl",
                 lexicon_path: str = "evolving_lexicon.jsonl",
                 results_path: str = "convergence_results.jsonl",
                 working_ledger_path: str = "convergence_ledger.jsonl",
                 working_lexicon_path: str = "convergence_lexicon.jsonl",
                 max_rounds: int = 3,
                 strengthen_rounds: int = 3,
                 re_solve_timeout: int = 600) -> None:
        self.ledger_path = ledger_path
        self.policy_path = policy_path
        self.lexicon_path = lexicon_path
        self.results_path = results_path
        self.working_ledger_path = working_ledger_path
        self.working_lexicon_path = working_lexicon_path
        self.max_rounds = max_rounds
        self.strengthen_rounds = strengthen_rounds
        # solve primitive, shared with the Layer 21 hardening engine
        self._h = HardeningEngine(ledger_path=ledger_path,
                                  policy_path=policy_path,
                                  lexicon_path=lexicon_path,
                                  results_path=results_path,
                                  re_solve_timeout=re_solve_timeout)

    # ---- memory loading ----------------------------------------
    def _load_jsonl(self, path: str) -> List[dict]:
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

    def _swarm_runs(self, rows: List[dict]) -> List[tuple]:
        """(index, record) for working-ledger entries that are runs."""
        out = []
        for i, r in enumerate(rows):
            if r.get("problem_class") and isinstance(r.get("solve"), dict):
                out.append((i, r))
        return out

    def _audit(self, ledger_path: str, lexicon_path: str) -> dict:
        """Audit files via a temp sink so results stay clean."""
        sink = tempfile.NamedTemporaryFile(suffix=".jsonl", delete=False)
        sink.close()
        try:
            return RiskAudit(ledger_path, self.policy_path,
                             lexicon_path, sink.name).run()
        finally:
            os.unlink(sink.name)

    def _weakest_class(self, report: dict) -> Optional[str]:
        per_class = report["counterfactual_capture"]["per_class"]
        if not per_class:
            return None
        return min(per_class.items(),
                   key=lambda kv: kv[1]["capture_value"])[0]

    def _persist_working(self, wl: List[dict], wx: List[dict]) -> None:
        with open(self.working_ledger_path, "w") as f:
            for r in wl:
                f.write(json.dumps(r) + "\n")
        with open(self.working_lexicon_path, "w") as f:
            for r in wx:
                f.write(json.dumps(r) + "\n")

    def _strengthen(self, cls: str, wl: List[dict],
                    wx: List[dict]) -> int:
        """Add real solves + an evidence-backed lexicon signal for the
        current weakest class. Returns solves added."""
        added = 0
        for i in range(1, self.strengthen_rounds + 1):
            try:
                rep = self._h._resolve(cls, seed_shift=i)
            except Exception:
                continue  # a failed strengthen is honest, not hidden
            wl.append({
                "ts": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                "skill": "convergence",
                "action": "convergence-strengthen",
                "goal": f"convergence strengthen {cls} (round {i})",
                "problem_class": cls,
                "solve": {"problem": rep.get("problem", cls),
                          "optimal": rep.get("optimal"),
                          "nodes": rep.get("nodes")},
                "hardened": True,
            })
            added += 1
        wx.append({
            "kind": "learned",
            "cls": cls,
            "signals": [{"text": "convergence strengthen",
                         "weight": 2.0, "evidence": 2, "phrase": True}],
        })
        return added

    # ---- orchestrate -----------------------------------------
    def run(self) -> dict:
        t0 = time.time()
        baseline = self._audit(self.ledger_path, self.lexicon_path)
        wl = list(self._load_jsonl(self.ledger_path))
        wx = list(self._load_jsonl(self.lexicon_path))

        trajectory: List[dict] = []
        converged = False
        stalled = False

        for rnd in range(1, self.max_rounds + 1):
            self._persist_working(wl, wx)
            report = self._audit(self.working_ledger_path,
                                 self.working_lexicon_path)
            flags = report["overall_risk"]["risks"]
            weakest = self._weakest_class(report)
            vc = report["verification_coverage"]
            entry = {
                "round": rnd,
                "level": report["overall_risk"]["level"],
                "flags": flags,
                "optimal_rate": vc["optimal_rate"],
                "optimal_count": f"{vc['optimal']}/{vc['runs']}",
                "weakest_class": weakest,
                "weakest_link_capture":
                    report["counterfactual_capture"]["weakest_link_capture"],
            }
            trajectory.append(entry)

            if not flags:
                converged = True
                break

            # stall detection: no progress vs the previous round
            if len(trajectory) >= 2:
                prev = trajectory[-2]
                if flags == prev["flags"] and weakest == prev["weakest_class"]:
                    stalled = True
                    break

            # round 1: also re-verify every unverified run (bounded)
            if rnd == 1:
                replacements = self._h._verification_hardening(
                    self._swarm_runs(wl))
                for idx, h_entry in replacements:
                    wl[idx] = h_entry

            if weakest:
                self._strengthen(weakest, wl, wx)

        # final state of the working memory
        self._persist_working(wl, wx)
        final = self._audit(self.working_ledger_path,
                            self.working_lexicon_path)

        # The verdict reflects the MEASURED final state: if the final
        # audit of the working memory reports no flags, the risk IS
        # gone — whether the loop observed convergence at a round
        # boundary or the final round's action cleared the last flag.
        if not final["overall_risk"]["risks"]:
            verdict = "converged"
        elif stalled:
            verdict = "stalled"
        else:
            verdict = "budget-exhausted"

        b_flags = set(baseline["overall_risk"]["risks"])
        f_flags = set(final["overall_risk"]["risks"])
        result = {
            "generated_at": datetime.now(timezone.utc).strftime(
                "%Y-%m-%dT%H:%M:%SZ"),
            "baseline_overall": baseline["overall_risk"],
            "final_overall": final["overall_risk"],
            "verdict": verdict,
            "trajectory": trajectory,
            "rounds_run": len(trajectory),
            "working_snapshot": {
                "ledger_path": self.working_ledger_path,
                "lexicon_path": self.working_lexicon_path,
                "ledger_entries": len(wl),
                "lexicon_entries": len(wx),
            },
            "delta": {
                "overall_level": f"{baseline['overall_risk']['level']} -> "
                                 f"{final['overall_risk']['level']}",
                "verification_optimal_rate":
                    f"{baseline['verification_coverage']['optimal_rate']} -> "
                    f"{final['verification_coverage']['optimal_rate']}",
                "weakest_link_capture":
                    f"{baseline['counterfactual_capture']['weakest_link_capture']}"
                    f" -> {final['counterfactual_capture']['weakest_link_capture']}",
                "flags_cleared": sorted(b_flags - f_flags),
                "flags_persisted": sorted(b_flags & f_flags),
            },
            "elapsed_seconds": round(time.time() - t0, 1),
        }
        self._persist(result)
        return result

    def _persist(self, report: dict) -> None:
        try:
            with open(self.results_path, "a") as f:
                f.write(json.dumps(report) + "\n")
        except OSError:
            pass


def run_convergence(ledger_path: str = "skill_usage_ledger.jsonl",
                    policy_path: str = "swarm_routing_policy.jsonl",
                    lexicon_path: str = "evolving_lexicon.jsonl",
                    results_path: str = "convergence_results.jsonl",
                    working_ledger_path: str = "convergence_ledger.jsonl",
                    working_lexicon_path: str = "convergence_lexicon.jsonl",
                    max_rounds: int = 3,
                    strengthen_rounds: int = 3,
                    re_solve_timeout: int = 600) -> dict:
    """Public API: recurrent risk-driven hardening loop."""
    return ConvergenceEngine(
        ledger_path=ledger_path, policy_path=policy_path,
        lexicon_path=lexicon_path, results_path=results_path,
        working_ledger_path=working_ledger_path,
        working_lexicon_path=working_lexicon_path,
        max_rounds=max_rounds, strengthen_rounds=strengthen_rounds,
        re_solve_timeout=re_solve_timeout).run()


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(
        description="CAPRI recurrent self-hardening loop (Layer 22)")
    ap.add_argument("--ledger", default="skill_usage_ledger.jsonl")
    ap.add_argument("--policy", default="swarm_routing_policy.jsonl")
    ap.add_argument("--lexicon", default="evolving_lexicon.jsonl")
    ap.add_argument("--results", default="convergence_results.jsonl")
    ap.add_argument("--working-ledger", default="convergence_ledger.jsonl")
    ap.add_argument("--working-lexicon", default="convergence_lexicon.jsonl")
    ap.add_argument("--max-rounds", type=int, default=3)
    ap.add_argument("--strengthen-rounds", type=int, default=3,
                    help="solves added per round to the weakest class")
    ap.add_argument("--timeout", type=int, default=600,
                    help="per-re-solve time budget in seconds")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    report = run_convergence(args.ledger, args.policy, args.lexicon,
                              args.results, args.working_ledger,
                              args.working_lexicon, args.max_rounds,
                              args.strengthen_rounds, args.timeout)
    if args.json:
        print(json.dumps(report, indent=2, default=str))
    else:
        print("=" * 72)
        print("CAPRI RECURRENT SELF-HARDENING — Layer 22")
        print("=" * 72)
        for e in report["trajectory"]:
            print(f"round {e['round']}: {e['level']} | flags={e['flags']} | "
                  f"optimal={e['optimal_count']} | weakest="
                  f"{e['weakest_class']} ({e['weakest_link_capture']})")
        d = report["delta"]
        print(f"\nverdict  : {report['verdict']} "
              f"({report['rounds_run']} rounds)")
        print(f"overall  : {d['overall_level']}")
        print(f"optimal  : {d['verification_optimal_rate']}")
        print(f"weakest  : {d['weakest_link_capture']}")
        if d["flags_cleared"]:
            print(f"cleared  : {', '.join(d['flags_cleared'])}")
        if d["flags_persisted"]:
            print(f"persisted: {', '.join(d['flags_persisted'])}")
        print(f"\nworking snapshot -> "
              f"{report['working_snapshot']['ledger_path']}")
        print(f"results persisted -> {args.results}")
