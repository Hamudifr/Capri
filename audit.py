"""
CAPRI — SWARM RISK & RELIABILITY AUDIT (Layer 20)

The swarm measures its frontiers (Layer 17) and what transfers across
classes (Layer 19), but it never audited ITS OWN reliability. Layer 20
closes that gap: a read-only risk audit over the swarm's real memory
(ledger + routing policy + evolving lexicon) that measures, honestly:

  - ROUTING CONCENTRATION — how much of the routing depends on a single
    class/engine (single-point-of-failure risk).
  - VERIFICATION COVERAGE — the fraction of runs that are optimal +
    verified, overall and per class.
  - CLASS BALANCE — whether effort and success are spread across all
    six classes or concentrated.
  - ENGINE CONCENTRATION — which engine modules carry the load.
  - LEXICON HEALTH — the learned signals' evidence distribution and
    class coverage.
  - COUNTERFACTUAL CAPTURE VALUE — what degrades if a class's history
    were removed (transfer resilience).

Every number is computed from real persisted memory. The audit reports
risks and recommendations honestly — it does not manufacture a clean
verdict. Read-only over the memory; it never fabricates a measurement.
"""
from __future__ import annotations

import json
import os
from collections import Counter, defaultdict
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional


class RiskAudit:
    """Read-only reliability audit over the swarm's persisted memory."""

    def __init__(self, ledger_path: str = "skill_usage_ledger.jsonl",
                 policy_path: str = "swarm_routing_policy.jsonl",
                 lexicon_path: str = "evolving_lexicon.jsonl",
                 results_path: str = "audit_results.jsonl") -> None:
        self.ledger_path = ledger_path
        self.policy_path = policy_path
        self.lexicon_path = lexicon_path
        self.results_path = results_path

    # ---- memory loading -----------------------------------------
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

    def _swarm_runs(self) -> List[dict]:
        """Ledger records that are actual swarm solve runs (have a
        problem_class + a solve), excluding capture/evolution events."""
        runs = []
        for r in self._load_jsonl(self.ledger_path):
            if r.get("problem_class") and isinstance(r.get("solve"), dict):
                runs.append(r)
        return runs

    # ---- metrics ------------------------------------------------
    def routing_concentration(self) -> dict:
        """How concentrated is routing on a single (class, engine)?"""
        policy = self._load_jsonl(self.policy_path)
        by_class = Counter(p.get("problem_class", "?") for p in policy)
        by_engine = Counter((p.get("problem_class", "?"),
                             p.get("engine_mod", "?")) for p in policy)
        total = sum(by_class.values()) or 1
        top_class, top_n = by_class.most_common(1)[0] if by_class else ("?", 0)
        top_engine, top_en = by_engine.most_common(1)[0] if by_engine else (("?", "?"), 0)
        top_share = round(top_n / total, 3)
        top_engine_share = round(top_en / total, 3)
        # single point of failure: top class > 50% of routing
        spof = top_share > 0.5
        return {
            "policy_entries": len(policy),
            "classes": dict(by_class),
            "top_class": top_class,
            "top_class_share": top_share,
            "top_engine": list(top_engine),
            "top_engine_share": top_engine_share,
            "single_point_of_failure": spof,
            "verdict": ("concentrated — single-point-of-failure risk"
                        if spof else "distributed across classes"),
        }

    def verification_coverage(self) -> dict:
        """Optimal + verified rate, overall and per class."""
        runs = self._swarm_runs()
        total = len(runs)
        optimal = sum(1 for r in runs if r["solve"].get("optimal"))
        verified = sum(1 for r in runs if r.get("verified")
                       or r["solve"].get("optimal"))
        per_class: Dict[str, dict] = defaultdict(lambda: {"n": 0, "opt": 0, "ver": 0})
        for r in runs:
            c = r["problem_class"]
            per_class[c]["n"] += 1
            if r["solve"].get("optimal"):
                per_class[c]["opt"] += 1
            if r.get("verified") or r["solve"].get("optimal"):
                per_class[c]["ver"] += 1
        return {
            "runs": total,
            "optimal": optimal,
            "verified": verified,
            "optimal_rate": round(optimal / total, 3) if total else 0.0,
            "verified_rate": round(verified / total, 3) if total else 0.0,
            "per_class": {c: {**v, "rate": round(v["opt"] / v["n"], 3) if v["n"] else 0.0}
                          for c, v in per_class.items()},
            "verdict": ("reliable — high optimal+verified coverage"
                        if total and optimal / total >= 0.9
                        else "mixed — some runs unverified"),
        }

    def class_balance(self) -> dict:
        """Are all six classes exercised, or is effort concentrated?"""
        runs = self._swarm_runs()
        by_class = Counter(r["problem_class"] for r in runs)
        total = sum(by_class.values()) or 1
        expected = 6
        covered = len(by_class)
        # balanced if no class has > 2x the average share
        avg = total / expected
        imbalanced = [c for c, n in by_class.items() if n > 2 * avg]
        return {
            "runs_per_class": dict(by_class),
            "classes_covered": covered,
            "expected_classes": expected,
            "max_class_share": round(max(by_class.values()) / total, 3) if by_class else 0.0,
            "imbalanced_classes": imbalanced,
            "verdict": ("balanced across classes" if not imbalanced
                        else f"imbalanced — concentrated in {imbalanced}"),
        }

    def engine_concentration(self) -> dict:
        """Which engine modules carry the load."""
        policy = self._load_jsonl(self.policy_path)
        by_engine = Counter(p.get("engine_mod", "?") for p in policy)
        total = sum(by_engine.values()) or 1
        top_engine, top_n = by_engine.most_common(1)[0] if by_engine else ("?", 0)
        return {
            "engine_load": dict(by_engine),
            "top_engine": top_engine,
            "top_engine_share": round(top_n / total, 3),
            "distinct_engines": len(by_engine),
            "verdict": ("diverse engine portfolio" if len(by_engine) >= 4
                        else "narrow engine portfolio"),
        }

    def lexicon_health(self) -> dict:
        """The self-evolving brain's signal health."""
        lines = self._load_jsonl(self.lexicon_path)
        history = [r for r in lines if r.get("kind") == "history"]
        learned = [r for r in lines if r.get("kind") == "learned"]
        classes_with_signals = Counter(r.get("cls", "?") for r in learned)
        evidence = [r.get("evidence", 0) for r in learned if isinstance(r.get("evidence"), int)]
        avg_evidence = round(sum(evidence) / len(evidence), 2) if evidence else 0.0
        weak = sum(1 for e in evidence if e < 2)
        return {
            "history_records": len(history),
            "learned_signals": len(learned),
            "signals_per_class": dict(classes_with_signals),
            "classes_with_signals": len(classes_with_signals),
            "avg_evidence": avg_evidence,
            "weak_signals": weak,
            "verdict": ("healthy — broad, evidenced signals"
                        if len(classes_with_signals) >= 3 and weak == 0
                        else "thin or weakly-evidenced signals"),
        }

    def counterfactual_capture(self) -> dict:
        """Transfer resilience: what degrades if a class's history is
        removed. Measures how much ledger + lexicon depends on each
        class (higher = more resilient to losing other classes)."""
        runs = self._swarm_runs()
        lines = self._load_jsonl(self.lexicon_path)
        by_class_runs = Counter(r["problem_class"] for r in runs)
        by_class_signals = Counter(r.get("cls", "?") for r in lines
                                   if r.get("kind") == "learned")
        total_runs = sum(by_class_runs.values()) or 1
        total_signals = sum(by_class_signals.values()) or 1
        per_class = {}
        for c in set(by_class_runs) | set(by_class_signals):
            run_share = by_class_runs.get(c, 0) / total_runs
            sig_share = by_class_signals.get(c, 0) / total_signals
            per_class[c] = {
                "run_share": round(run_share, 3),
                "signal_share": round(sig_share, 3),
                "capture_value": round(run_share * 0.6 + sig_share * 0.4, 3),
            }
        # resilience: the min capture value across classes (a class with
        # very low share is the weakest link if others are lost)
        min_cv = min((v["capture_value"] for v in per_class.values()), default=0.0)
        return {
            "per_class": per_class,
            "weakest_link_capture": round(min_cv, 3),
            "verdict": ("resilient — no class is a critical sole dependency"
                        if min_cv > 0.1
                        else "fragile — a class is a sole dependency"),
        }

    # ---- orchestrate + persist ---------------------------------
    def run(self) -> dict:
        report = {
            "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "routing_concentration": self.routing_concentration(),
            "verification_coverage": self.verification_coverage(),
            "class_balance": self.class_balance(),
            "engine_concentration": self.engine_concentration(),
            "lexicon_health": self.lexicon_health(),
            "counterfactual_capture": self.counterfactual_capture(),
        }
        report["overall_risk"] = self._overall(report)
        report["persisted"] = self._persist(report)
        return report

    def _overall(self, report: dict) -> dict:
        risks = []
        if report["routing_concentration"]["single_point_of_failure"]:
            risks.append("routing single-point-of-failure")
        if report["verification_coverage"]["optimal_rate"] < 0.9:
            risks.append("sub-90% optimal coverage")
        if report["class_balance"]["imbalanced_classes"]:
            risks.append("class imbalance")
        if report["engine_concentration"]["distinct_engines"] < 4:
            risks.append("narrow engine portfolio")
        if report["lexicon_health"]["weak_signals"] > 0:
            risks.append("weak lexicon signals")
        if report["counterfactual_capture"]["weakest_link_capture"] <= 0.1:
            risks.append("fragile class dependency")
        level = "HIGH" if len(risks) >= 3 else ("MEDIUM" if risks else "LOW")
        return {"level": level, "risks": risks,
                "summary": (f"{level} risk — {len(risks)} flagged"
                            if risks else "LOW risk — no flags")}

    def _persist(self, report: dict) -> bool:
        try:
            with open(self.results_path, "a") as f:
                f.write(json.dumps(report) + "\n")
            return True
        except OSError:
            return False


def run_audit(ledger_path: str = "skill_usage_ledger.jsonl",
              policy_path: str = "swarm_routing_policy.jsonl",
              lexicon_path: str = "evolving_lexicon.jsonl",
              results_path: str = "audit_results.jsonl") -> dict:
    """Public API: run the swarm risk & reliability audit."""
    return RiskAudit(ledger_path=ledger_path, policy_path=policy_path,
                     lexicon_path=lexicon_path, results_path=results_path).run()


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description="CAPRI swarm risk audit (Layer 20)")
    ap.add_argument("--ledger", default="skill_usage_ledger.jsonl")
    ap.add_argument("--policy", default="swarm_routing_policy.jsonl")
    ap.add_argument("--lexicon", default="evolving_lexicon.jsonl")
    ap.add_argument("--results", default="audit_results.jsonl")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    report = run_audit(args.ledger, args.policy, args.lexicon, args.results)
    if args.json:
        print(json.dumps(report, indent=2, default=str))
    else:
        print("=" * 72)
        print("CAPRI SWARM RISK & RELIABILITY AUDIT — Layer 20")
        print("=" * 72)
        rc = report["routing_concentration"]
        print(f"routing: {rc['top_class']} {rc['top_class_share']} "
              f"-> {rc['verdict']}")
        vc = report["verification_coverage"]
        print(f"verification: {vc['optimal']}/{vc['runs']} optimal "
              f"({vc['optimal_rate']}) -> {vc['verdict']}")
        cb = report["class_balance"]
        print(f"class balance: {cb['classes_covered']}/{cb['expected_classes']} "
              f"classes -> {cb['verdict']}")
        ec = report["engine_concentration"]
        print(f"engines: {ec['distinct_engines']} distinct, top "
              f"{ec['top_engine']} {ec['top_engine_share']} -> {ec['verdict']}")
        lh = report["lexicon_health"]
        print(f"lexicon: {lh['learned_signals']} signals, "
              f"{lh['classes_with_signals']} classes, "
              f"{lh['weak_signals']} weak -> {lh['verdict']}")
        cc = report["counterfactual_capture"]
        print(f"resilience: weakest-link capture {cc['weakest_link_capture']} "
              f"-> {cc['verdict']}")
        print(f"\nOVERALL: {report['overall_risk']['level']} — "
              f"{report['overall_risk']['summary']}")
        if report["overall_risk"]["risks"]:
            print("flagged risks: " + ", ".join(report["overall_risk"]["risks"]))
        print(f"\naudit persisted: {report['persisted']} -> {args.results}")
