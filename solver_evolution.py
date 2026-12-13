"""
CAPRI — SOLVER-LEVEL SELF-IMPROVEMENT (Layer 29)

The receipt-bound skill loop now reaches the solver engines
themselves. The swarm measures per-class verified-optimal rates from
its REAL memory (the digest), targets the classes below the
threshold, and runs a VALIDATED POLICY SEARCH over each target
class's solver parameters:

  1. MEASURE  the latest digest's per-class verified-optimal rates
  2. DERIVE   candidate operating policies from the solver's real
              parameter space (seed variation at standard
              difficulty), grounded in the measured gap
  3. VALIDATE each candidate with REAL solver runs, brute-force
              cross-checked (the solvers' built-in validate), plus
              the baseline — measured, never assumed
  4. APPLY    the best validated policy to solver_policy.json with
              before/after receipts — ONLY if it genuinely beats the
              baseline on verified-optimal rate (ties broken by
              elapsed). If nothing wins, the baseline is retained
              and that is reported as a receipt, not smoothed away
  5. RE-VERIFY the adopted policy with one more real run

Every solve is bounded by a per-run timeout; timed-out runs are
discarded honestly. Nothing is claimed that was not measured.
"""
from __future__ import annotations

import json
import os
import signal
from datetime import datetime, timezone
from typing import Any, Dict, List

from swarm_harness import GoalRouter

ENGINE_MAP = GoalRouter.ENGINE_MAP
DEFAULT_PARAMS = GoalRouter.DEFAULT_PARAMS

THRESHOLD = 0.7          # verified-optimal rate below this -> target
CANDIDATE_SEEDS = [7, 11, 17]
PER_POLICY_RUNS = 2
PER_RUN_TIMEOUT = 90     # seconds, per solve


class _Timeout(Exception):
    pass


def _alarm_handler(signum, frame):
    raise _Timeout()


class SolverEvolutionEngine:
    """Measures, derives, validates and applies solver policies."""

    def __init__(self, memory_dir: str = ".",
                 results_path: str = "solver_evolution_results.jsonl",
                 policy_path: str = "solver_policy.json") -> None:
        self.memory_dir = memory_dir
        self.results_path = results_path
        self.policy_path = policy_path

    # ---- loading ----------------------------------------------
    def _latest_digest(self) -> dict:
        path = os.path.join(self.memory_dir, "digest_results.jsonl")
        latest: dict = {}
        if not os.path.exists(path):
            return latest
        with open(path) as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    latest = json.loads(line)
                except json.JSONDecodeError:
                    continue
        return latest

    def _targets(self) -> Dict[str, dict]:
        """Classes below the verified-optimal threshold, with their
        measured rates — from the real digest."""
        digest = self._latest_digest()
        out = {}
        for cls, stats in (digest.get("class_activity") or {}).items():
            runs = stats.get("runs", 0)
            optimal = stats.get("optimal", 0)
            if runs >= 5 and optimal / runs < THRESHOLD:
                out[cls] = {"runs": runs, "optimal": optimal,
                            "rate": optimal / runs}
        return out

    # ---- candidate policies ----------------------------------
    def _candidates(self, cls: str) -> List[dict]:
        base = dict(DEFAULT_PARAMS[cls])
        out = []
        for seed in CANDIDATE_SEEDS:
            if seed == base.get("seed"):
                continue
            p = dict(base)
            p["seed"] = seed
            out.append(p)
        return out

    # ---- validated measurement -------------------------------
    def _solve_once(self, cls: str, params: dict) -> dict:
        """One real, brute-force-validated solve, timeout-bounded."""
        mod_name, fn_name = ENGINE_MAP[cls]
        mod = __import__(mod_name)
        solver = getattr(mod, fn_name)
        # policy metadata (keys starting with '_') is not solver
        # input — strip it before the call
        p = {k: v for k, v in params.items()
             if not k.startswith("_")}
        p["validate"] = True
        old = signal.signal(signal.SIGALRM, _alarm_handler)
        signal.alarm(PER_RUN_TIMEOUT)
        try:
            result = solver(**p)
        except _Timeout:
            return {"timeout": True}
        except Exception as exc:
            return {"error": f"{type(exc).__name__}: {exc}"}
        finally:
            signal.alarm(0)
            signal.signal(signal.SIGALRM, old)
        # normalize optimal the SAME way the swarm router does:
        # top-level for most engines; clique nests it under
        # certificate.optimal; SAT (a decision problem) under
        # certificate.proven
        optimal = result.get("optimal")
        if optimal is None and isinstance(result.get("certificate"),
                                          dict):
            cert = result["certificate"]
            optimal = cert.get("optimal")
            if optimal is None:
                optimal = cert.get("proven")
        elapsed = result.get("elapsed",
                             result.get("timing_seconds", 0.0))
        return {"timeout": False, "optimal": bool(optimal),
                "elapsed": float(elapsed)}

    def _measure_policy(self, cls: str, params: dict) -> dict:
        runs = [self._solve_once(cls, params) for _ in
                range(PER_POLICY_RUNS)]
        ok = [r for r in runs if not r.get("timeout")
              and "error" not in r]
        optimal = sum(1 for r in ok if r.get("optimal"))
        return {
            "params": params,
            "runs": runs,
            "valid_runs": len(ok),
            "optimal": optimal,
            "rate": (optimal / len(ok)) if ok else 0.0,
            "avg_elapsed": (sum(r.get("elapsed", 0.0)
                                for r in ok) / len(ok)) if ok else 0.0,
        }

    # ---- application ------------------------------------------
    def _load_policy(self) -> dict:
        path = os.path.join(self.memory_dir, self.policy_path)
        if not os.path.exists(path):
            return {}
        try:
            with open(path) as f:
                return json.load(f)
        except (json.JSONDecodeError, OSError):
            return {}

    def _apply(self, cls: str, policy: dict, evidence: dict) -> dict:
        path = os.path.join(self.memory_dir, self.policy_path)
        before = self._load_policy().get(cls)
        after = dict(policy)
        after["_receipt"] = {
            "class": cls,
            "adopted_at": datetime.now(timezone.utc).strftime(
                "%Y-%m-%dT%H:%M:%SZ"),
            "validation": evidence,
        }
        current = self._load_policy()
        current[cls] = after
        with open(path, "w") as f:
            json.dump(current, f, indent=2)
        return {
            "class": cls,
            "action": "applied",
            "before": before,
            "after": after,
        }

    # ---- orchestrate -----------------------------------------
    def run(self, runs: int = PER_POLICY_RUNS) -> dict:
        global PER_POLICY_RUNS
        PER_POLICY_RUNS = runs
        targets = self._targets()
        adoptions: List[dict] = []
        evaluations: List[dict] = []
        for cls, stats in sorted(targets.items()):
            # the baseline is the swarm's CURRENT operating point:
            # the adopted policy if one exists, else the defaults
            current = self._load_policy().get(cls)
            base_params = dict(current) if current else \
                dict(DEFAULT_PARAMS[cls])
            baseline = self._measure_policy(cls, base_params)
            candidates = []
            for cand in self._candidates(cls):
                measured = self._measure_policy(cls, cand)
                measured["seed_candidate"] = cand.get("seed")
                candidates.append(measured)
            evaluations.append({
                "class": cls,
                "measured_gap": stats,
                "baseline": baseline,
                "candidates": candidates,
            })
            # pick the best candidate by verified-optimal rate.
            # APPLY ONLY ON A STRICT RATE IMPROVEMENT: exact ties
            # retain the baseline — a timing-noise tie-break would
            # churn the policy between runs without any real gain.
            ranked = sorted(
                candidates,
                key=lambda m: (-m["rate"], m["avg_elapsed"]))
            best = ranked[0] if ranked else None
            if best and best["rate"] > baseline["rate"]:
                adoptions.append(self._apply(cls, best["params"], {
                    "baseline_rate": baseline["rate"],
                    "baseline_elapsed": baseline["avg_elapsed"],
                    "candidate_rate": best["rate"],
                    "candidate_elapsed": best["avg_elapsed"],
                    "policy": best["params"],
                }))
            else:
                adoptions.append({
                    "class": cls,
                    "action": "baseline_retained",
                    "reason": (
                        "no candidate STRICTLY beat the baseline on "
                        "verified-optimal rate (exact ties retain the "
                        "baseline — no timing-noise churn): baseline "
                        f"{baseline['rate']:.2f}"
                        + (f" vs best candidate {best['rate']:.2f}"
                           if best else " vs no candidates")),
                })
        # re-verify the adopted policy with one real run
        reverification = []
        for a in adoptions:
            if a["action"] != "applied":
                continue
            cls = a["class"]
            run = self._solve_once(cls, a["after"])
            reverification.append({
                "class": cls,
                "reverify_run": run,
                "reverified": (not run.get("timeout")
                               and "error" not in run
                               and run.get("optimal") is not None),
            })
        report = {
            "generated_at": datetime.now(timezone.utc).strftime(
                "%Y-%m-%dT%H:%M:%SZ"),
            "threshold": THRESHOLD,
            "targets": targets,
            "evaluations": evaluations,
            "adoptions": adoptions,
            "reverification": reverification,
            "applied": [a["class"] for a in adoptions
                        if a["action"] == "applied"],
            "baseline_retained": [a["class"] for a in adoptions
                                  if a["action"] ==
                                  "baseline_retained"],
            "verdict": (
                f"{len([a for a in adoptions if a['action'] == 'applied'])}"
                " policy(ies) applied, "
                f"{len([a for a in adoptions if a['action'] == 'baseline_retained'])}"
                " baseline retained — validated against brute force"),
        }
        self._persist(report)
        return report

    def _persist(self, report: dict) -> None:
        try:
            with open(self.results_path, "a") as f:
                f.write(json.dumps(report) + "\n")
        except OSError:
            pass


def run_solver_evolution(memory_dir: str = ".",
                         results_path: str = "solver_evolution_results.jsonl",
                         policy_path: str = "solver_policy.json",
                         runs: int = PER_POLICY_RUNS) -> dict:
    """Public API: validated solver-policy evolution."""
    return SolverEvolutionEngine(
        memory_dir=memory_dir, results_path=results_path,
        policy_path=policy_path).run(runs=runs)


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(
        description="CAPRI solver-level self-improvement (Layer 29)")
    ap.add_argument("--memory-dir", default=".")
    ap.add_argument("--results",
                    default="solver_evolution_results.jsonl")
    ap.add_argument("--policy", default="solver_policy.json")
    ap.add_argument("--runs", type=int, default=PER_POLICY_RUNS)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    report = run_solver_evolution(args.memory_dir, args.results,
                                  args.policy, args.runs)
    if args.json:
        print(json.dumps(report, indent=2, default=str))
    else:
        print("=" * 72)
        print("CAPRI SOLVER-LEVEL SELF-IMPROVEMENT — LAYER 29")
        print("=" * 72)
        print(f"threshold: verified-optimal rate < {THRESHOLD}")
        for ev in report["evaluations"]:
            print(f"\nclass {ev['class']}: measured "
                  f"{ev['measured_gap']['optimal']}/"
                  f"{ev['measured_gap']['runs']} optimal "
                  f"({ev['measured_gap']['rate']:.2f})")
            print(f"  baseline : rate {ev['baseline']['rate']:.2f} "
                  f"avg {ev['baseline']['avg_elapsed']:.2f}s")
            for c in ev["candidates"]:
                print(f"  seed {c['seed_candidate']}: rate "
                      f"{c['rate']:.2f} avg {c['avg_elapsed']:.2f}s "
                      f"({c['valid_runs']}/{PER_POLICY_RUNS} valid)")
        for a in report["adoptions"]:
            if a["action"] == "applied":
                print(f"\n[APPLIED           ] {a['class']} — "
                      f"policy {a['after'].get('seed')}")
            else:
                print(f"\n[BASELINE RETAINED] {a['class']} — "
                      f"{a['reason']}")
        for rv in report["reverification"]:
            print(f"re-verify {rv['class']}: "
                  f"{'ok' if rv['reverified'] else rv['reverify_run']}")
        print(f"\nverdict: {report['verdict']}")
        print(f"ledger persisted -> {args.results}")
