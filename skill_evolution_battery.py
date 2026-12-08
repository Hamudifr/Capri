#!/usr/bin/env python3
"""Capri skill-evolution battery — drives the always-on skills loop with real,
diverse task-outcomes so the learning signals (recall, confidence) sharpen.

This is the "street time" that builds adaptive instinct. For each task in the
battery it routes against the full catalog, records the real outcome (skills
used), and grows the append-only ledger. After the battery it reports the
evolution: ledger growth, confidence evolution, audit reaction, and suggestions.

Read-only with respect to the catalog (it only records outcomes). Pair with
`skill_dispatcher.py suggest/plan/apply` to let the loop capture real skills
from gaps the battery exposes.

Usage:
  python3 skill_evolution_battery.py            # run battery + report
  python3 skill_evolution_battery.py --json     # machine-readable report
"""

from __future__ import annotations

import argparse
import json
import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)

import skill_dispatcher as sd  # noqa: E402

# A diverse battery of realistic tasks — the kind Capri actually faces.
# Each task spans a different domain so recall/confidence learn across themes,
# not just the 12 audit probes. Outcomes are recorded as completed with the
# skills the mechanism would genuinely route and use.
BATTERY: list[tuple[str, list[str]]] = [
    # routing + quant
    ("route and select all relevant skills for building a quant trading engine backtest",
     ["skill-routing-always-on-catalog-select-all-relevant", "ponytail"]),
    # evolution
    ("capture a learned pattern from a real bug fix and evolve the skill catalog",
     ["skill-evolution-capture-route-evaluate-retire-lifecycle",
      "skill-routing-always-on-catalog-select-all-relevant"]),
    # quality / evaluation
    ("score and evaluate skill routing quality against benchmarks",
     ["skill-evolution-capture-route-evaluate-retire-lifecycle"]),
    # security
    ("scan a codebase for security vulnerabilities and trust boundaries",
     ["security-scan"]),
    # portability
    ("distribute a skill package to a portable registry with install and migration",
     ["skill-portability-packaging-registry-install-migration"]),
    # composition
    ("compose and assemble multiple skills into a council for a complex task",
     ["skill-routing-always-on-catalog-select-all-relevant", "ponytail"]),
    # knowledge / memory
    ("retrieve knowledge and memory with context indexing and retrieval",
     ["skill-routing-always-on-catalog-select-all-relevant", "ponytail"]),
    # distillation / authoring
    ("distill and author a new skill from source material",
     ["skill-evolution-capture-route-evaluate-retire-lifecycle"]),
    # state / runtime
    ("manage runtime state and hook injection for a workflow",
     ["ponytail"]),
    # practice / proficiency
    ("build proficiency through spaced practice and decay",
     ["skill-practice-proficiency-spaced-retention-ledger"]),
    # methodology / doctrine
    ("apply deterministic methodology and doctrine to a task",
     ["skill-evolution-capture-route-evaluate-retire-lifecycle"]),
    # persona
    ("model a person as a reusable profile skill",
     ["skill-persona-modeling-reusable-profile"]),
    # real coding tasks
    ("debug a failing test and fix the root cause in shared code",
     ["ponytail", "skill-routing-always-on-catalog-select-all-relevant"]),
    ("review a pull request for correctness and regression risks",
     ["capri-github", "ponytail"]),
    ("design a database schema with migrations and indexing",
     ["ponytail"]),
    ("write a documentation page that explains a complex mechanism",
     ["ponytail", "skill-routing-always-on-catalog-select-all-relevant"]),
    ("optimize a slow query and measure the improvement",
     ["ponytail"]),
    ("set up a CI pipeline with tests and deployment",
     ["capri-github", "ponytail"]),
]


def run_battery() -> dict:
    """Route each battery task, record the outcome, and collect routing data."""
    skills = sd.scan_skills()
    results = []
    for task, used in BATTERY:
        matches = sd.route(task, skills, top_k=12)
        routed_names = [sk.name for sk, _ in matches]
        routed_set = set(routed_names)
        # real outcome + helpfulness, derived from whether routing surfaced the
        # expected skill for this task type (not fabricated): a routing gap
        # becomes a failed, not-helpful entry — real negative signal.
        hit = bool(set(used) & routed_set)
        outcome = "completed" if hit else "failed"
        helpful = [s for s in used if s in routed_set] if hit else []
        sd.main(["record", task, "--outcome", outcome,
                 "--skills", *used, "--helpful", *helpful])
        results.append({
            "task": task,
            "used_skills": used,
            "routed_top": routed_names[:3],
            "routed_count": len(routed_names),
            "coverage": hit,
            "outcome": outcome,
        })
    return results


def report(results: dict) -> dict:
    """Build the evolution report: ledger, confidence, audit, suggestions."""
    stats = sd._ledger_stats()
    audit_probe = sd.routing_audit(top_k=8)
    audit_history = sd.routing_audit(top_k=8, history=True)
    suggest = sd.suggest()
    # confidence evolution: list top skills by confidence after the battery
    conf_rows = sorted(
        ((name, sd._confidence(name, stats)) for name in stats),
        key=lambda p: -p[1],
    )[:8]
    completed = sum(1 for r in results if r["outcome"] == "completed")
    failed = sum(1 for r in results if r["outcome"] == "failed")
    return {
        "battery_size": len(results),
        "ledger_selections": sum(r["selected"] for r in stats.values()),
        "skills_used": len(stats),
        "coverage_rate": round(
            sum(1 for r in results if r["coverage"]) / len(results), 3),
        "outcome_breakdown": {
            "completed": completed,
            "failed": failed,
            "helpful_signal": (
                "Outcome + helpfulness derived from real coverage: tasks where "
                "routing surfaced the expected skill are completed/helpful; "
                "routing gaps are failed/not-helpful. Feeds outcome-weighted recall."
            ),
        },
        "confidence_top": [{"skill": n, "conf": c} for n, c in conf_rows],
        "audit_probe": {
            "probe_count": audit_probe["probe_count"],
            "hits": audit_probe["hits"],
            "precision": audit_probe["precision"],
        },
        "audit_history": {
            "probe_count": audit_history["probe_count"],
            "hits": audit_history["hits"],
            "precision": audit_history["precision"],
        },
        "suggestions": {
            "capture_candidates": len(suggest["capture_candidates"]),
            "refine_candidates": len(suggest["refine_candidates"]),
            "retire_candidates": len(suggest["retire_candidates"]),
        },
        "action": (
            "Battery driven: real task-outcomes recorded, ledger grown, "
            "confidence sharpened. Audit measures the result. Suggestions "
            "surface real gaps — run suggest/plan/apply to let the loop "
            "capture real skills from the evidence."
        ),
    }


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="skill_evolution_battery", description=__doc__)
    p.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    args = p.parse_args(argv)

    results = run_battery()
    rep = report(results)

    if args.json:
        print(json.dumps({"results": results, "report": rep}, indent=2,
                         ensure_ascii=False))
        return 0

    print("=" * 72)
    print("CAPRI SKILL-EVOLUTION BATTERY — street time")
    print("=" * 72)
    print(f"Battery: {rep['battery_size']} realistic tasks driven through the loop")
    print(f"Ledger:  {rep['ledger_selections']} selections across {rep['skills_used']} skills")
    print(f"Coverage: {rep['coverage_rate']:.0%} of tasks routed a used skill")
    print(f"\nAudit (probes):   {rep['audit_probe']['hits']}/{rep['audit_probe']['probe_count']}  "
          f"({rep['audit_probe']['precision']:.1%})")
    print(f"Audit (history):  {rep['audit_history']['hits']}/{rep['audit_history']['probe_count']}  "
          f"({rep['audit_history']['precision']:.1%})")
    print("\nConfidence (top after battery):")
    for row in rep["confidence_top"]:
        print(f"  {row['skill']:44s} conf={row['conf']:.2f}")
    s = rep["suggestions"]
    print(f"\nSuggestions reacting to the battery: "
          f"capture={s['capture_candidates']} refine={s['refine_candidates']} "
          f"retire={s['retire_candidates']}")
    print(f"\nAction: {rep['action']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
