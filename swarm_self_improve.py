"""
CAPRI — SELF-IMPROVMENT ORCHESTRATOR (Layer 30)

The capstone: one real command that runs the swarm's ENTIRE
self-improvement loop end to end against its real memory and
produces a consolidated receipt of the whole system's state.

The pipeline, every stage real:

  1. REGISTRY HEALTH   — the skill registry's loads and validation
  2. DIGEST            — the swarm's memory rolled up over the window
  3. BUG-HUNT          — the swarm's own code and contracts checked
  4. SKILL EVOLUTION   — proposals derived from the real findings
  5. SKILL ADOPTION    — new skills materialized, updates held
  6. UPDATE APPLICATION— held updates applied through the gates
  7. SOLVER EVOLUTION  — solver policies validated against brute force
  8. AUDIT             — the swarm's risk & reliability level

Each stage runs against the REAL workspace state and contributes its
own receipt. A stage that fails is recorded as an error receipt and
the orchestration continues — the report is honest about every stage,
never smoothed. The consolidated verdict combines the audit level,
the stage outcomes, and the key counters into one status the swarm
can act on (or re-run).

The pipeline is re-runnable: stages are idempotent against the
accumulated memory — adopted skills stay adopted (the loop then
dismisses them), applied updates are not re-applied from scratch,
and the solver search re-validates from the current policy.
"""
from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from typing import Any, Callable, Dict, List


class SelfImprovementOrchestrator:
    """Runs the full self-improvement pipeline and reports receipts."""

    def __init__(self, skills_dir: str = "skills", memory_dir: str = ".",
                 results_path: str = "swarm_self_improve_results.jsonl",
                 solver_runs: int = 2) -> None:
        self.skills_dir = skills_dir
        self.memory_dir = memory_dir
        self.results_path = results_path
        self.solver_runs = solver_runs

    # ---- stages ---------------------------------------------
    def _stage_registry(self) -> dict:
        from skill_registry import SkillRegistry
        reg = SkillRegistry(self.skills_dir)
        skills = reg.load_all()
        invalid = reg.validate()
        return {
            "skills_loaded": len(skills),
            "skills_invalid": len(invalid),
            "capri_skills": sorted(s.name for s in skills
                                   if s.name.startswith("capri-")),
        }

    def _stage_digest(self) -> dict:
        from digest import run_digest
        r = run_digest(memory_dir=self.memory_dir, days=30)
        return {
            "events": r["activity"]["total_events"],
            "active_days": len(r["activity"]["active_days"]),
            "classes": r["class_activity"],
            "risk_trajectory": r["risk_trajectory"],
        }

    def _stage_bughunt(self) -> dict:
        from bughunt import run_bughunt
        r = run_bughunt(root=self.memory_dir,
                        results_path=os.path.join(
                            self.memory_dir, "bughunt_results.jsonl"),
                        skills_dir=self.skills_dir)
        return {
            "findings": r["finding_count"],
            "high_severity": r["high_severity"],
            "verdict": r["verdict"],
        }

    def _stage_evolution(self) -> dict:
        from skill_evolution import run_skill_evolution
        r = run_skill_evolution(skills_dir=self.skills_dir,
                                memory_dir=self.memory_dir,
                                results_path=os.path.join(
                                    self.memory_dir,
                                    "skill_evolution_results.jsonl"))
        return {
            "proposals": len(r["proposals"]),
            "proposed": r["proposed"],
            "dismissed": r["dismissed"],
            "names": [p["name"] for p in r["proposals"]],
        }

    def _stage_adoption(self) -> dict:
        from skill_adoption import run_skill_adoption
        r = run_skill_adoption(skills_dir=self.skills_dir,
                               memory_dir=self.memory_dir,
                               ledger_path="skill_evolution_results.jsonl",
                               results_path=os.path.join(
                                   self.memory_dir,
                                   "skill_adoption_results.jsonl"))
        return {
            "adopted": r["adopted"],
            "held": r["held"],
            "closed_loop": r["closed_loop"],
        }

    def _stage_apply(self) -> dict:
        from skill_update_apply import run_skill_update_apply
        r = run_skill_update_apply(
            skills_dir=self.skills_dir, memory_dir=self.memory_dir,
            results_path=os.path.join(
                self.memory_dir, "skill_update_apply_results.jsonl"))
        return {
            "applied": [a["skill"] for a in r["applied"]],
            "refused": [x["skill"] for x in r["refused"]],
            "reverified": r["reverification"]["reverified"],
        }

    def _stage_solver_evolution(self) -> dict:
        from solver_evolution import run_solver_evolution
        r = run_solver_evolution(
            memory_dir=self.memory_dir,
            results_path=os.path.join(
                self.memory_dir, "solver_evolution_results.jsonl"),
            policy_path="solver_policy.json", runs=self.solver_runs)
        return {
            "targets": list(r["targets"]),
            "applied": r["applied"],
            "baseline_retained": r["baseline_retained"],
            "reverified": all(rv["reverified"]
                              for rv in r["reverification"]),
        }

    def _stage_audit(self) -> dict:
        from audit import run_audit
        r = run_audit(
            ledger_path=os.path.join(self.memory_dir,
                                     "skill_usage_ledger.jsonl"),
            policy_path=os.path.join(self.memory_dir,
                                     "swarm_routing_policy.jsonl"),
            lexicon_path=os.path.join(self.memory_dir,
                                      "evolving_lexicon.jsonl"),
            results_path=os.path.join(self.memory_dir,
                                      "audit_results.jsonl"))
        risk = r.get("overall_risk", {})
        return {
            "level": risk.get("level"),
            "flags": risk.get("risks", []),
        }

    # ---- pipeline -------------------------------------------
    def run(self) -> dict:
        stages: List[tuple] = [
            ("registry_health", self._stage_registry),
            ("digest", self._stage_digest),
            ("bughunt", self._stage_bughunt),
            ("skill_evolution", self._stage_evolution),
            ("skill_adoption", self._stage_adoption),
            ("update_application", self._stage_apply),
            ("solver_evolution", self._stage_solver_evolution),
            ("audit", self._stage_audit),
        ]
        stage_reports: List[dict] = []
        errors: List[dict] = []
        for name, fn in stages:
            try:
                receipt = fn()
                stage_reports.append({"stage": name,
                                      "status": "ok",
                                      "receipt": receipt})
            except Exception as exc:
                entry = {"stage": name, "status": "error",
                         "error": f"{type(exc).__name__}: {exc}"}
                stage_reports.append(entry)
                errors.append(entry)
        # consolidate the verdict from the measured stages
        audit = next((s["receipt"] for s in stage_reports
                      if s["stage"] == "audit" and s["status"] == "ok"),
                     {})
        bughunt = next((s["receipt"] for s in stage_reports
                        if s["stage"] == "bughunt" and
                        s["status"] == "ok"), {})
        adoption = next((s["receipt"] for s in stage_reports
                         if s["stage"] == "skill_adoption" and
                         s["status"] == "ok"), {})
        solver = next((s["receipt"] for s in stage_reports
                       if s["stage"] == "solver_evolution" and
                       s["status"] == "ok"), {})
        level = audit.get("level") or "UNKNOWN"
        if errors:
            health = "degraded"
        elif level == "LOW":
            health = "healthy"
        elif level in ("MEDIUM", "HIGH"):
            health = "at-risk"
        else:
            health = "unknown"
        report = {
            "generated_at": datetime.now(timezone.utc).strftime(
                "%Y-%m-%dT%H:%M:%SZ"),
            "pipeline": [name for name, _ in stages],
            "stages": stage_reports,
            "stage_errors": errors,
            "consolidated": {
                "registry_skills": next(
                    (s["receipt"].get("skills_loaded")
                     for s in stage_reports
                     if s["stage"] == "registry_health"
                     and s["status"] == "ok"), 0),
                "bughunt_findings": bughunt.get("findings", 0),
                "bughunt_high": bughunt.get("high_severity", 0),
                "proposals": next(
                    (s["receipt"].get("proposals")
                     for s in stage_reports
                     if s["stage"] == "skill_evolution"
                     and s["status"] == "ok"), 0),
                "skills_adopted": adoption.get("adopted", []),
                "updates_applied": next(
                    (s["receipt"].get("applied", [])
                     for s in stage_reports
                     if s["stage"] == "update_application"
                     and s["status"] == "ok"), []),
                "solver_policies_applied": solver.get("applied", []),
                "solver_policies_retained":
                    solver.get("baseline_retained", []),
                "audit_level": level,
                "audit_flags": audit.get("flags", []),
            },
            "health": health,
            "verdict": (
                f"{health.upper()} — {len(stage_reports)} stage(s) run, "
                f"{len(errors)} error(s); audit {level} "
                f"({len(audit.get('flags', []))} flag(s)); "
                f"{bughunt.get('findings', 0)} bug-hunt finding(s), "
                f"{bughunt.get('high_severity', 0)} high"),
        }
        # The durable receipt must describe its own successful persistence.
        # If the write fails, the returned report is downgraded below.
        report["receipt_persistence"] = {"status": "written"}
        try:
            self._persist(report)
        except (OSError, TypeError, ValueError) as exc:
            # A missing receipt is a failed reliability outcome, not a
            # successful run. Preserve the stage results for the caller,
            # but downgrade health because the run cannot be audited later.
            report["receipt_persistence"] = {
                "status": "unconfirmed",
                "error_type": type(exc).__name__,
                "error": str(exc),
            }
            report["health"] = "degraded"
            report["verdict"] = (
                "DEGRADED — receipt persistence could not be confirmed; "
                + report["verdict"]
            )
        return report

    def _persist(self, report: dict) -> None:
        with open(self.results_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(report) + "\n")


def run_self_improve(skills_dir: str = "skills", memory_dir: str = ".",
                     results_path: str = "swarm_self_improve_results.jsonl",
                     solver_runs: int = 2) -> dict:
    """Public API: run the full self-improvement pipeline."""
    return SelfImprovementOrchestrator(
        skills_dir=skills_dir, memory_dir=memory_dir,
        results_path=results_path, solver_runs=solver_runs).run()


def _print_persistence_status(report: dict, results_path: str) -> None:
    """Print an honest CLI message about the consolidated receipt."""
    persistence = report.get("receipt_persistence", {})
    status = persistence.get("status", "unknown")
    if status == "written":
        print(f"ledger persisted -> {results_path}")
        return
    print(f"ledger persistence {status} -> {results_path}")
    error = persistence.get("error")
    if error:
        print(f"         persistence error: {error}")


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(
        description="CAPRI self-improvement orchestrator (Layer 30)")
    ap.add_argument("--skills-dir", default="skills")
    ap.add_argument("--memory-dir", default=".")
    ap.add_argument("--results",
                    default="swarm_self_improve_results.jsonl")
    ap.add_argument("--solver-runs", type=int, default=2)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    report = run_self_improve(args.skills_dir, args.memory_dir,
                              args.results, args.solver_runs)
    if args.json:
        print(json.dumps(report, indent=2, default=str))
    else:
        print("=" * 72)
        print("CAPRI SELF-IMPROVEMENT ORCHESTRATOR — LAYER 30")
        print("=" * 72)
        for s in report["stages"]:
            mark = "OK    " if s["status"] == "ok" else "ERROR "
            print(f"[{mark}] {s['stage']}")
            if s["status"] == "ok":
                r = s["receipt"]
                if s["stage"] == "registry_health":
                    print(f"         skills loaded: {r['skills_loaded']} "
                          f"(invalid: {r['skills_invalid']})")
                elif s["stage"] == "digest":
                    print(f"         events: {r['events']} over "
                          f"{r['active_days']} active days")
                elif s["stage"] == "bughunt":
                    print(f"         {r['findings']} finding(s), "
                          f"{r['high_severity']} high")
                elif s["stage"] == "skill_evolution":
                    print(f"         {r['proposals']} proposal(s): "
                          f"{r['proposed']} proposed, {r['dismissed']} "
                          "dismissed")
                elif s["stage"] == "skill_adoption":
                    print(f"         adopted: {r['adopted']} | held: "
                          f"{r['held']} | closed loop: "
                          f"{r['closed_loop']}")
                elif s["stage"] == "update_application":
                    print(f"         applied: {r['applied']} | refused: "
                          f"{r['refused']} | reverified: "
                          f"{r['reverified']}")
                elif s["stage"] == "solver_evolution":
                    print(f"         targets: {r['targets']} | applied: "
                          f"{r['applied']} | retained: "
                          f"{r['baseline_retained']}")
                elif s["stage"] == "audit":
                    print(f"         level: {r['level']} flags: "
                          f"{r['flags']}")
            else:
                print(f"         {s['error']}")
        c = report["consolidated"]
        print("-" * 72)
        print(f"consolidated: {c['registry_skills']} skills, "
              f"{c['proposals']} proposal(s), adopted "
              f"{c['skills_adopted']}, updates applied "
              f"{c['updates_applied']}, solver policies applied "
              f"{c['solver_policies_applied']}, audit {c['audit_level']}")
        print(f"\nhealth: {report['health'].upper()}")
        print(f"verdict: {report['verdict']}")
        _print_persistence_status(report, args.results)
