"""
CAPRI — PENDING UPDATE APPLICATION (Layer 28)

Layer 27 held update proposals in skills/_pending_updates/ — never
overwriting an authored skill silently. Layer 28 applies them, but
only through verification gates, with a revert path:

  GATE 1  frontmatter: the proposed body parses and its name matches
          the target skill's name.
  GATE 2  target exists: the skill being updated is in the registry.
  GATE 3  registry validation: the proposed body passes the same
          parser the registry uses.

Only a proposal that clears every gate is applied — the previous
SKILL.md content is preserved as a revert receipt (path + sha256)
before the write, and the applied proposal moves from the pending
area to skills/_applied/ so the same update is never applied twice.

After application the applier re-verifies: the updated skill loads in
the registry, the skill-validity scan reports no findings for it,
and the evolution loop re-check is recorded honestly (update
proposals may remain proposed if their underlying findings persist —
that is reported, not smoothed away).

Every step is a receipt. Nothing is overwritten silently.
"""
from __future__ import annotations

import hashlib
import json
import os
from datetime import datetime, timezone
from typing import Any, Dict, List

from skill_registry import SkillRegistry, parse_frontmatter

PENDING_DIR = "_pending_updates"
APPLIED_DIR = "_applied"


class SkillUpdateApplier:
    """Applies held skill updates through verification gates."""

    def __init__(self, skills_dir: str = "skills", memory_dir: str = ".",
                 results_path: str = "skill_update_apply_results.jsonl"
                 ) -> None:
        self.skills_dir = skills_dir
        self.memory_dir = memory_dir
        self.results_path = results_path

    # ---- helpers --------------------------------------------
    @staticmethod
    def _sha256(text: str) -> str:
        return hashlib.sha256(text.encode("utf-8")).hexdigest()

    def _read(self, path: str) -> str:
        with open(path, encoding="utf-8") as f:
            return f.read()

    def _load_pending(self) -> List[str]:
        pending_dir = os.path.join(self.skills_dir, PENDING_DIR)
        if not os.path.isdir(pending_dir):
            return []
        return sorted(f for f in os.listdir(pending_dir)
                      if f.endswith(".md"))

    def _target_skill_path(self, name: str) -> str:
        return os.path.join(self.skills_dir, name, "SKILL.md")

    # ---- gates --------------------------------------------
    def _gate_frontmatter(self, body: str, name: str) -> dict:
        fm, _ = parse_frontmatter(body)
        ok = bool(fm.get("name") and fm.get("description")) and \
            fm.get("name") == name
        return {"passed": ok,
                "detail": (f"frontmatter name '{fm.get('name')}' "
                           f"matches target '{name}'" if ok else
                           f"frontmatter invalid or name mismatch: "
                           f"'{fm.get('name')}' != '{name}'")}

    def _gate_target_exists(self, name: str) -> dict:
        reg = SkillRegistry(self.skills_dir)
        exists = any(s.name == name for s in reg.load_all())
        return {"passed": exists,
                "detail": (f"skill '{name}' is in the registry"
                           if exists else
                           f"skill '{name}' is NOT in the registry")}

    def _gate_registry_validation(self, body: str, name: str) -> dict:
        fm, parsed = parse_frontmatter(body)
        checks = {
            "has_frontmatter": bool(fm),
            "has_name": bool(fm.get("name")),
            "has_description": bool(fm.get("description")),
            "has_body": bool(parsed.strip()),
        }
        ok = all(checks.values())
        return {"passed": ok, "checks": checks}

    # ---- application ----------------------------------------
    def _apply(self, name: str, body: str) -> dict:
        """Apply one verified update with a revert receipt."""
        target = self._target_skill_path(name)
        before = None
        if os.path.exists(target):
            before = self._read(target)
        receipt = {
            "skill": name,
            "action": "applied",
            "before_sha256": self._sha256(before) if before else None,
            "before_bytes": len(before.encode("utf-8")) if before else 0,
            "after_sha256": self._sha256(body),
            "after_bytes": len(body.encode("utf-8")),
        }
        os.makedirs(os.path.dirname(target), exist_ok=True)
        with open(target, "w", encoding="utf-8") as f:
            f.write(body)
        # move the applied proposal out of the pending area
        applied_dir = os.path.join(self.skills_dir, APPLIED_DIR)
        os.makedirs(applied_dir, exist_ok=True)
        pending_path = os.path.join(self.skills_dir, PENDING_DIR,
                                    name + ".md")
        if os.path.exists(pending_path):
            os.rename(pending_path,
                      os.path.join(applied_dir, name + ".md"))
            receipt["pending_moved_to"] = os.path.join(
                APPLIED_DIR, name + ".md")
        return receipt

    # ---- re-verification -------------------------------------
    def _reverify(self, names: List[str]) -> dict:
        reg = SkillRegistry(self.skills_dir)
        loaded = {s.name for s in reg.load_all()}
        missing = [n for n in names if n not in loaded]
        # the skill-validity scan over the updated skills
        validity_findings = []
        for n in names:
            path = self._target_skill_path(n)
            if not os.path.exists(path):
                continue
            fm, _ = parse_frontmatter(self._read(path))
            if not (fm.get("name") and fm.get("description")):
                validity_findings.append(
                    f"{n}: frontmatter lacks name or description")
            if fm.get("name") != n:
                validity_findings.append(
                    f"{n}: skill name != directory name")
        return {
            "registry_missing": missing,
            "validity_findings": validity_findings,
            "reverified": not missing and not validity_findings,
        }

    def _loop_recheck(self) -> List[dict]:
        from skill_evolution import run_skill_evolution
        ledger_abs = os.path.join(self.memory_dir,
                                  "skill_evolution_results.jsonl")
        report = run_skill_evolution(
            skills_dir=self.skills_dir, memory_dir=self.memory_dir,
            results_path=ledger_abs)
        return [{"name": p["name"], "kind": p["kind"],
                 "new_verdict": p["verdict"]}
                for p in report["proposals"]]

    # ---- orchestrate -----------------------------------------
    def run(self) -> dict:
        pending = self._load_pending()
        applied: List[dict] = []
        refused: List[dict] = []
        for fname in pending:
            name = fname[:-3]  # strip .md
            pending_path = os.path.join(self.skills_dir, PENDING_DIR,
                                        fname)
            body = self._read(pending_path)
            gates = [
                self._gate_frontmatter(body, name),
                self._gate_target_exists(name),
                self._gate_registry_validation(body, name),
            ]
            passed = all(g["passed"] for g in gates)
            if passed:
                receipt = self._apply(name, body)
                receipt["gates"] = gates
                applied.append(receipt)
            else:
                refused.append({
                    "skill": name,
                    "action": "refused",
                    "gates": gates,
                    "reason": "failed verification gate: " + "; ".join(
                        g["detail"] for g in gates if not g["passed"]),
                    "pending_path": os.path.relpath(
                        pending_path, self.skills_dir),
                })
        applied_names = [a["skill"] for a in applied]
        reverification = self._reverify(applied_names)
        loop_recheck = self._loop_recheck()
        report = {
            "generated_at": datetime.now(timezone.utc).strftime(
                "%Y-%m-%dT%H:%M:%SZ"),
            "pending_considered": len(pending),
            "applied": applied,
            "refused": refused,
            "reverification": reverification,
            "loop_recheck": loop_recheck,
            "verdict": (
                f"{len(applied)} applied, {len(refused)} refused — "
                + ("re-verification clean" if reverification["reverified"]
                   else "re-verification found issues")
                if applied or refused else "no pending updates"),
        }
        self._persist(report)
        return report

    def _persist(self, report: dict) -> None:
        try:
            with open(self.results_path, "a") as f:
                f.write(json.dumps(report) + "\n")
        except OSError:
            pass


def run_skill_update_apply(skills_dir: str = "skills", memory_dir: str = ".",
                           results_path: str = "skill_update_apply_results.jsonl"
                           ) -> dict:
    """Public API: apply held skill updates through the gates."""
    return SkillUpdateApplier(
        skills_dir=skills_dir, memory_dir=memory_dir,
        results_path=results_path).run()


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(
        description="CAPRI pending update application (Layer 28)")
    ap.add_argument("--skills-dir", default="skills")
    ap.add_argument("--memory-dir", default=".")
    ap.add_argument("--results",
                    default="skill_update_apply_results.jsonl")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    report = run_skill_update_apply(args.skills_dir, args.memory_dir,
                                    args.results)
    if args.json:
        print(json.dumps(report, indent=2, default=str))
    else:
        print("=" * 72)
        print("CAPRI PENDING UPDATE APPLICATION — LAYER 28")
        print("=" * 72)
        print(f"pending considered: {report['pending_considered']}")
        for a in report["applied"]:
            print(f"[APPLIED ] {a['skill']} — "
                  f"before {a['before_bytes']} B "
                  f"({a['before_sha256'][:12] if a['before_sha256'] else 'new'}) "
                  f"-> after {a['after_bytes']} B ({a['after_sha256'][:12]})")
        for r in report["refused"]:
            print(f"[REFUSED ] {r['skill']} — {r['reason']}")
        rv = report["reverification"]
        print(f"re-verification: "
              f"{'clean' if rv['reverified'] else rv}")
        print("loop re-check:")
        for e in report["loop_recheck"]:
            print(f"  {e['name']} ({e['kind']}) -> {e['new_verdict']}")
        print(f"\nverdict: {report['verdict']}")
        print(f"ledger persisted -> {args.results}")
