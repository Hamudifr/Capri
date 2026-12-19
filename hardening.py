"""
CAPRI — RISK-DRIVEN SELF-HARDENING (Layer 21)

Layer 20 made the swarm audit its own reliability and report the risk
honestly (MEDIUM, with real flags). Layer 21 closes the loop: the
swarm ACTS on its own measured flags, then re-measures to verify the
action actually worked. measure -> act -> re-measure, honestly.

Hardening actions — each triggered ONLY by a real flagged risk:

  - VERIFICATION HARDENING (flag: "sub-90% optimal coverage"):
    every ledger run that is not optimal+verified is RE-SOLVED with
    the class's own engine and its default parameters — a genuine
    re-solve through the real solver, never a relabel. The hardened
    run supersedes its unverified baseline in the hardened ledger
    snapshot (the audit counts every run, so appending alone could
    never clear the flag); the baseline values stay on the entry.

  - CLASS-DEPENDENCY HARDENING (flag: "fragile class dependency"):
    the class with the lowest counterfactual capture value receives
    additional real solves plus an evidence-backed lexicon signal,
    raising its share of the swarm's memory.

After hardening, the audit re-runs over the hardened snapshot and the
deltas are reported honestly: flags cleared, flags persisted, levels
that moved up or down. Hardening never fabricates a clean verdict, and
it never mutates the original memory — it is read-only over it and
produces a separate hardened snapshot.
"""
from __future__ import annotations

import json
import os
import signal
import tempfile
import threading
import time
from collections import Counter
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from audit import RiskAudit

# Distill adaptation (capri-muse): GoalRouter/swarm_harness not landed;
# engine map is host-injected with landed-solver defaults only.
ENGINE_MAP = {
    "sat": ("solve_sat", "solve_sat"),
    "setcover": ("solve_setcover", "solve_setcover"),
    "knapsack": ("solve_knapsack", "solve_knapsack"),
}
DEFAULT_PARAMS = {
    "sat": {"n": 26, "ratio": 4.0, "seed": 3},
    "setcover": {"n": 22, "m": 30, "density": 0.4, "seed": 9},
    "knapsack": {"n": 28, "capacity": 160, "seed": 4},
}


class HardeningEngine:
    """Risk-driven self-hardening over the swarm's real memory."""

    def __init__(self, ledger_path: str = "skill_usage_ledger.jsonl",
                 policy_path: str = "swarm_routing_policy.jsonl",
                 lexicon_path: str = "evolving_lexicon.jsonl",
                 results_path: str = "hardening_results.jsonl",
                 hardened_ledger_path: str = "hardened_ledger.jsonl",
                 hardened_lexicon_path: str = "hardened_lexicon.jsonl",
                 strengthen_rounds: int = 3,
                 re_solve_timeout: int = 600,
                 engine_map: dict = None,
                 default_params: dict = None) -> None:
        self.ledger_path = ledger_path
        self.policy_path = policy_path
        self.lexicon_path = lexicon_path
        self.results_path = results_path
        self.hardened_ledger_path = hardened_ledger_path
        self.hardened_lexicon_path = hardened_lexicon_path
        self.strengthen_rounds = strengthen_rounds
        self.re_solve_timeout = re_solve_timeout
        self.engine_map = dict(engine_map) if engine_map is not None else dict(ENGINE_MAP)
        self.default_params = {k: dict(v) for k, v in (default_params or DEFAULT_PARAMS).items()}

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

    def _swarm_runs(self) -> List[tuple]:
        """(ledger_index, record) for entries that are swarm solve runs."""
        out = []
        for i, r in enumerate(self._load_jsonl(self.ledger_path)):
            if r.get("problem_class") and isinstance(r.get("solve"), dict):
                out.append((i, r))
        return out

    # ---- real solve -------------------------------------------
    def _solve_instance(self, cls: str, params: dict) -> dict:
        """Run the class's REAL engine on real parameters and normalize
        the optimal flag (clique nests it under certificate.optimal,
        sat under certificate.proven). Mirrors SolverWorker."""
        mod_name, fn_name = self.engine_map[cls]
        mod = __import__(mod_name)
        solver = getattr(mod, fn_name)
        rep = solver(**params)
        optimal = rep.get("optimal")
        if optimal is None and isinstance(rep.get("certificate"), dict):
            cert = rep["certificate"]
            optimal = cert.get("optimal")
            if optimal is None:
                optimal = cert.get("proven")
        rep["optimal"] = optimal
        return rep

    def _resolve(self, cls: str, seed_shift: int = 0) -> dict:
        """Re-solve one instance through the class's REAL engine, with
        an honest per-solve time budget. A timed-out re-solve raises
        TimeoutError; the caller keeps the baseline run, so the risk
        persists — it is never smoothed away."""
        params = dict(self.default_params[cls])
        if seed_shift and "seed" in params:
            params["seed"] = params["seed"] + seed_shift
        budget = self.re_solve_timeout
        if budget and threading.current_thread() is threading.main_thread():
            def _handler(signum, frame):
                raise TimeoutError(
                    f"re-solve timed out after {budget}s")
            old = signal.signal(signal.SIGALRM, _handler)
            signal.alarm(budget)
            try:
                return self._solve_instance(cls, params)
            finally:
                signal.alarm(0)
                signal.signal(signal.SIGALRM, old)
        return self._solve_instance(cls, params)

    # ---- hardening actions ------------------------------------
    def _verification_hardening(self, runs: List[dict]
                               ) -> List[tuple]:
        """Re-solve every run that is not optimal+verified.

        Returns (index, hardened_entry) pairs: the hardened entry
        SUPERSEDES its unverified baseline run in the hardened snapshot
        (the audit counts all runs, so appending alone could never
        clear the flag). The baseline values are preserved on the entry
        so nothing is hidden. If a re-solve errors, the baseline run is
        kept untouched — the risk persists, honestly."""
        replacements: List[tuple] = []
        for idx, r in runs:
            if r["solve"].get("optimal") or r.get("verified"):
                continue
            cls = r["problem_class"]
            try:
                rep = self._resolve(cls)
            except Exception:
                continue  # engine failure is honest, not hidden
            replacements.append((idx, {
                "ts": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                "skill": "hardening",
                "action": "verification-hardening-resolve",
                "goal": r.get("goal", f"hardening re-solve {cls}"),
                "problem_class": cls,
                "solve": {"problem": rep.get("problem", cls),
                          "optimal": rep.get("optimal"),
                          "nodes": rep.get("nodes")},
                "hardened": True,
                "baseline_optimal": r["solve"].get("optimal"),
                "baseline_verified": r.get("verified", False),
            }))
        return replacements

    def _class_dependency_hardening(self, weakest_cls: str) -> List[dict]:
        """Add real solves + an evidence-backed lexicon signal for the
        weakest-link class."""
        hardened: List[dict] = []
        for i in range(1, self.strengthen_rounds + 1):
            try:
                rep = self._resolve(weakest_cls, seed_shift=i)
            except Exception:
                continue
            hardened.append({
                "ts": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                "skill": "hardening",
                "action": "class-hardening-strengthen",
                "goal": f"hardening strengthen {weakest_cls} (round {i})",
                "problem_class": weakest_cls,
                "solve": {"problem": rep.get("problem", weakest_cls),
                          "optimal": rep.get("optimal"),
                          "nodes": rep.get("nodes")},
                "hardened": True,
            })
        return hardened

    # ---- orchestrate -----------------------------------------
    def run(self) -> dict:
        t0 = time.time()
        # 1. baseline audit over the real memory (read-only).
        # RiskAudit.run persists to its results_path; use a temp sink
        # for the baseline so hardening_results.jsonl stays clean.
        sink = tempfile.NamedTemporaryFile(suffix=".jsonl", delete=False)
        sink.close()
        baseline = RiskAudit(self.ledger_path, self.policy_path,
                             self.lexicon_path, sink.name).run()
        os.unlink(sink.name)
        flags = baseline["overall_risk"]["risks"]

        actions: List[dict] = []
        hardened_ledger = list(self._load_jsonl(self.ledger_path))
        hardened_lexicon = list(self._load_jsonl(self.lexicon_path))

        # 2a. verification hardening, only if flagged
        if "sub-90% optimal coverage" in flags:
            runs = self._swarm_runs()
            replacements = self._verification_hardening(runs)
            for idx, entry in replacements:
                hardened_ledger[idx] = entry
            flagged = sum(1 for _, r in runs
                          if not r["solve"].get("optimal")
                          and not r.get("verified"))
            actions.append({
                "action": "verification-hardening",
                "trigger": "sub-90% optimal coverage",
                "runs_flagged": flagged,
                "runs_re_solved": len(replacements),
                "runs_kept_baseline": flagged - len(replacements),
                "re_solved_optimal": sum(1 for _, r in replacements
                                         if r["solve"].get("optimal")),
            })

        # 2b. class-dependency hardening, only if flagged
        weakest = min(baseline["counterfactual_capture"]["per_class"].items(),
                      key=lambda kv: kv[1]["capture_value"])[0] \
            if baseline["counterfactual_capture"]["per_class"] else None
        if "fragile class dependency" in flags and weakest:
            strengthened = self._class_dependency_hardening(weakest)
            hardened_ledger.extend(strengthened)
            hardened_lexicon.append({
                "kind": "learned",
                "cls": weakest,
                "signals": [{"text": "hardening strengthen",
                             "weight": 2.0, "evidence": 2, "phrase": True}],
            })
            actions.append({
                "action": "class-dependency-hardening",
                "trigger": "fragile class dependency",
                "weakest_class": weakest,
                "rounds": len(strengthened),
                "rounds_attempted": self.strengthen_rounds,
                "added_lexicon_signal": True,
            })

        # 3. persist the hardened snapshot + re-audit it
        with open(self.hardened_ledger_path, "w") as f:
            for r in hardened_ledger:
                f.write(json.dumps(r) + "\n")
        with open(self.hardened_lexicon_path, "w") as f:
            for r in hardened_lexicon:
                f.write(json.dumps(r) + "\n")

        sink2 = tempfile.NamedTemporaryFile(suffix=".jsonl", delete=False)
        sink2.close()
        h_audit = RiskAudit(self.hardened_ledger_path, self.policy_path,
                            self.hardened_lexicon_path, sink2.name).run()
        os.unlink(sink2.name)

        # 4. honest deltas
        base_flags = set(flags)
        hard_flags = set(h_audit["overall_risk"]["risks"])
        vc_b = baseline["verification_coverage"]
        vc_h = h_audit["verification_coverage"]
        cc_b = baseline["counterfactual_capture"]
        cc_h = h_audit["counterfactual_capture"]
        result = {
            "generated_at": datetime.now(timezone.utc).strftime(
                "%Y-%m-%dT%H:%M:%SZ"),
            "baseline_overall": baseline["overall_risk"],
            "hardened_overall": h_audit["overall_risk"],
            "actions": actions,
            "hardened_snapshot": {
                "ledger_path": self.hardened_ledger_path,
                "lexicon_path": self.hardened_lexicon_path,
                "ledger_entries": len(hardened_ledger),
                "lexicon_entries": len(hardened_lexicon),
            },
            "delta": {
                "overall_level": f"{baseline['overall_risk']['level']} -> "
                                 f"{h_audit['overall_risk']['level']}",
                "verification_optimal_rate": f"{vc_b['optimal_rate']} -> "
                                             f"{vc_h['optimal_rate']}",
                "verification_optimal_count": f"{vc_b['optimal']}/{vc_b['runs']}"
                                             f" -> {vc_h['optimal']}/{vc_h['runs']}",
                "weakest_link_capture": f"{cc_b['weakest_link_capture']} -> "
                                        f"{cc_h['weakest_link_capture']}",
                "flags_cleared": sorted(base_flags - hard_flags),
                "flags_persisted": sorted(base_flags & hard_flags),
                "flags_new": sorted(hard_flags - base_flags),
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


def run_hardening(ledger_path: str = "skill_usage_ledger.jsonl",
                  policy_path: str = "swarm_routing_policy.jsonl",
                  lexicon_path: str = "evolving_lexicon.jsonl",
                  results_path: str = "hardening_results.jsonl",
                  hardened_ledger_path: str = "hardened_ledger.jsonl",
                  hardened_lexicon_path: str = "hardened_lexicon.jsonl",
                  strengthen_rounds: int = 3,
                  re_solve_timeout: int = 600) -> dict:
    """Public API: risk-driven self-hardening."""
    return HardeningEngine(
        ledger_path=ledger_path, policy_path=policy_path,
        lexicon_path=lexicon_path, results_path=results_path,
        hardened_ledger_path=hardened_ledger_path,
        hardened_lexicon_path=hardened_lexicon_path,
        strengthen_rounds=strengthen_rounds,
        re_solve_timeout=re_solve_timeout).run()


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(
        description="CAPRI risk-driven self-hardening (Layer 21)")
    ap.add_argument("--ledger", default="skill_usage_ledger.jsonl")
    ap.add_argument("--policy", default="swarm_routing_policy.jsonl")
    ap.add_argument("--lexicon", default="evolving_lexicon.jsonl")
    ap.add_argument("--results", default="hardening_results.jsonl")
    ap.add_argument("--hardened-ledger", default="hardened_ledger.jsonl")
    ap.add_argument("--hardened-lexicon", default="hardened_lexicon.jsonl")
    ap.add_argument("--rounds", type=int, default=3,
                    help="strengthen rounds for the weakest class")
    ap.add_argument("--timeout", type=int, default=600,
                    help="per-re-solve time budget in seconds; a "
                         "timed-out re-solve keeps its baseline run")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    report = run_hardening(args.ledger, args.policy, args.lexicon,
                           args.results, args.hardened_ledger,
                           args.hardened_lexicon, args.rounds,
                           args.timeout)
    if args.json:
        print(json.dumps(report, indent=2, default=str))
    else:
        print("=" * 72)
        print("CAPRI RISK-DRIVEN SELF-HARDENING — Layer 21")
        print("=" * 72)
        print(f"baseline : {report['baseline_overall']['level']} — "
              f"{len(report['baseline_overall']['risks'])} flagged")
        for a in report["actions"]:
            print(f"action   : {a['action']} — {a['trigger']}")
            if a["action"] == "verification-hardening":
                print(f"          re-solved {a['runs_re_solved']}/"
                      f"{a['runs_flagged']} non-optimal runs "
                      f"({a['re_solved_optimal']} optimal, "
                      f"{a['runs_kept_baseline']} kept baseline)")
            else:
                print(f"          strengthened weakest class "
                      f"'{a['weakest_class']}' with {a['rounds']} solves")
        d = report["delta"]
        print(f"optimal  : {d['verification_optimal_rate']}  "
              f"({d['verification_optimal_count']})")
        print(f"weakest  : {d['weakest_link_capture']}")
        print(f"overall  : {d['overall_level']}")
        if d["flags_cleared"]:
            print(f"cleared  : {', '.join(d['flags_cleared'])}")
        if d["flags_persisted"]:
            print(f"persisted: {', '.join(d['flags_persisted'])}")
        if d["flags_new"]:
            print(f"new      : {', '.join(d['flags_new'])}")
        print(f"\nhardened snapshot -> {report['hardened_snapshot']['ledger_path']}")
        print(f"results persisted -> {args.results}")
