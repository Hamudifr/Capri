"""
CAPRI — SKILL ADOPTION & CLOSED-LOOP RE-VERIFICATION (Layer 27)

Layer 26 derives evidence-bound skill proposals and validates them.
Layer 27 adopts them — and proves the loop actually converged.

What the adoption engine does, all for real:
  - ADOPTS new-skill proposals: materializes the validated SKILL.md
    into skills/<name>/SKILL.md, with a receipt per file (path,
    bytes, content hash, frontmatter, registry-load confirmation).
  - HOLDS update proposals: an update to an existing skill is never
    silently overwritten — the proposed body is written to a pending
    area (skills/_pending_updates/) with a receipt, so
    capri-skill-author can apply it deliberately.
  - RE-VERIFIES: re-runs the registry validation and the skill-
    validity scan over the adopted skills, and re-runs the evolution
    loop to show the closed-loop effect: the adopted new-skill
    proposals are now DISMISSED ("already exists") — the measured
    gap is now owned by a real skill, so it is no longer proposed.

Every step is a receipt. The engine never overwrites, never invents,
and never claims convergence it did not measure.
"""
from __future__ import annotations

import hashlib
import json
import os
from datetime import datetime, timezone
from typing import Any, Dict, List

from skill_registry import SkillRegistry, parse_frontmatter

PENDING_DIR = "_pending_updates"


class SkillAdoptionEngine:
    """Adopts validated skill proposals and re-verifies the loop."""

    def __init__(self, skills_dir: str = "skills", memory_dir: str = ".",
                 ledger_path: str = "skill_evolution_results.jsonl",
                 results_path: str = "skill_adoption_results.jsonl"
                 ) -> None:
        self.skills_dir = skills_dir
        self.memory_dir = memory_dir
        self.ledger_path = ledger_path
        self.results_path = results_path

    # ---- loading ----------------------------------------------
    def _load_proposals(self) -> List[dict]:
        """The proposals from the LATEST evolution-ledger report."""
        path = os.path.join(self.memory_dir, self.ledger_path)
        if not os.path.exists(path):
            return []
        latest: dict = {}
        with open(path) as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    latest = json.loads(line)
                except json.JSONDecodeError:
                    continue
        return latest.get("proposals", [])

    def _sha256(self, text: str) -> str:
        return hashlib.sha256(text.encode("utf-8")).hexdigest()

    # ---- adoption --------------------------------------------
    def _adopt_new(self, proposal: dict) -> dict:
        name = proposal["name"]
        path = os.path.join(self.skills_dir, name, "SKILL.md")
        body = proposal.get("skill_md", "")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(body)
        # validate the written file through the real parser + registry
        fm, _ = parse_frontmatter(body)
        reg = SkillRegistry(self.skills_dir)
        loaded = any(s.name == name for s in reg.load_all())
        return {
            "action": "adopted",
            "skill": name,
            "path": os.path.relpath(path, self.skills_dir),
            "bytes": len(body.encode("utf-8")),
            "sha256": self._sha256(body),
            "frontmatter_valid": bool(fm.get("name") and
                                      fm.get("description")),
            "registry_loaded": loaded,
            "verdict": ("adopted" if (fm.get("name") == name and loaded)
                        else "adopted_unverified"),
        }

    def _hold_update(self, proposal: dict) -> dict:
        """An update to an existing skill is held, never overwritten."""
        name = proposal["name"]
        pending_dir = os.path.join(self.skills_dir, PENDING_DIR)
        os.makedirs(pending_dir, exist_ok=True)
        path = os.path.join(pending_dir, name + ".md")
        with open(path, "w", encoding="utf-8") as f:
            f.write(proposal.get("skill_md", ""))
        return {
            "action": "held",
            "skill": name,
            "path": os.path.relpath(path, self.skills_dir),
            "bytes": len(proposal.get("skill_md", "").encode("utf-8")),
            "sha256": self._sha256(proposal.get("skill_md", "")),
            "reason": ("update proposals are applied deliberately by "
                       "capri-skill-author, never overwritten silently"),
            "verdict": "held",
        }

    # ---- re-verification -------------------------------------
    def _reverify(self, adopted_names: List[str]) -> dict:
        reg = SkillRegistry(self.skills_dir)
        invalid = [e for e in reg.validate()
                   if e.get("name") in adopted_names]
        loaded = {s.name for s in reg.load_all()}
        missing = [n for n in adopted_names if n not in loaded]
        return {
            "registry_invalid": invalid,
            "registry_missing": missing,
            "reverified": not invalid and not missing,
        }

    def _loop_recheck(self) -> List[dict]:
        """Re-run the evolution loop: adopted new-skill proposals must
        now be dismissed (the gap is owned by a real skill). The
        recheck writes to the SAME ledger the engine reads — the
        absolute path, never a bare filename."""
        from skill_evolution import run_skill_evolution
        ledger_abs = os.path.join(self.memory_dir, self.ledger_path)
        report = run_skill_evolution(
            skills_dir=self.skills_dir, memory_dir=self.memory_dir,
            results_path=ledger_abs)
        out = []
        for p in report["proposals"]:
            out.append({
                "name": p["name"],
                "kind": p["kind"],
                "new_verdict": p["verdict"],
                "dismissal": p.get("dismissal"),
            })
        return out

    # ---- orchestrate -----------------------------------------
    def run(self) -> dict:
        proposals = self._load_proposals()
        adoptions: List[dict] = []
        for p in proposals:
            if p.get("verdict") != "proposed":
                continue
            if p.get("kind") == "new":
                adoptions.append(self._adopt_new(p))
            elif p.get("kind") == "update":
                adoptions.append(self._hold_update(p))
        adopted_names = [a["skill"] for a in adoptions
                         if a["action"] == "adopted"]
        reverification = self._reverify(adopted_names)
        loop_recheck = self._loop_recheck()
        # the closed-loop signal: every adopted new-skill name must
        # now be dismissed by the evolution loop
        adopted_now_dismissed = all(
            entry["new_verdict"] == "dismissed"
            for entry in loop_recheck
            if entry["name"] in adopted_names and entry["kind"] == "new")
        report = {
            "generated_at": datetime.now(timezone.utc).strftime(
                "%Y-%m-%dT%H:%M:%SZ"),
            "proposals_considered": len(proposals),
            "adoptions": adoptions,
            "adopted": adopted_names,
            "held": [a["skill"] for a in adoptions
                     if a["action"] == "held"],
            "reverification": reverification,
            "loop_recheck": loop_recheck,
            "closed_loop": bool(adopted_names) and adopted_now_dismissed,
            "verdict": (
                f"{len(adopted_names)} adopted, "
                f"{len([a for a in adoptions if a['action'] == 'held'])}"
                " held — "
                + ("closed loop: adopted skills are no longer "
                   "proposed" if adopted_now_dismissed and adopted_names
                   else "loop did not converge as expected")),
        }
        self._persist(report)
        return report

    def _persist(self, report: dict) -> None:
        try:
            with open(self.results_path, "a") as f:
                f.write(json.dumps(report) + "\n")
        except OSError:
            pass


def run_skill_adoption(skills_dir: str = "skills", memory_dir: str = ".",
                       ledger_path: str = "skill_evolution_results.jsonl",
                       results_path: str = "skill_adoption_results.jsonl"
                       ) -> dict:
    """Public API: adopt validated proposals and re-verify the loop."""
    return SkillAdoptionEngine(
        skills_dir=skills_dir, memory_dir=memory_dir,
        ledger_path=ledger_path, results_path=results_path).run()


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(
        description="CAPRI skill adoption & closed-loop re-verification "
                    "(Layer 27)")
    ap.add_argument("--skills-dir", default="skills")
    ap.add_argument("--memory-dir", default=".")
    ap.add_argument("--ledger", default="skill_evolution_results.jsonl")
    ap.add_argument("--results", default="skill_adoption_results.jsonl")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    report = run_skill_adoption(args.skills_dir, args.memory_dir,
                                args.ledger, args.results)
    if args.json:
        print(json.dumps(report, indent=2, default=str))
    else:
        print("=" * 72)
        print("CAPRI SKILL ADOPTION & CLOSED-LOOP RE-VERIFICATION — L27")
        print("=" * 72)
        print(f"proposals considered: {report['proposals_considered']}")
        for a in report["adoptions"]:
            mark = a["action"].upper()
            print(f"[{mark:8s}] {a['skill']} — {a['path']} "
                  f"({a['bytes']} B, {a['sha256'][:12]})")
            if a["action"] == "adopted":
                print(f"           registry_loaded={a['registry_loaded']} "
                      f"frontmatter_valid={a['frontmatter_valid']}")
            else:
                print(f"           reason: {a['reason']}")
        rv = report["reverification"]
        print(f"re-verification: {'clean' if rv['reverified'] else rv}")
        print("loop re-check (evolution re-run after adoption):")
        for e in report["loop_recheck"]:
            print(f"  {e['name']} ({e['kind']}) -> {e['new_verdict']}")
        print(f"\nclosed loop: {report['closed_loop']}")
        print(f"verdict: {report['verdict']}")
        print(f"ledger persisted -> {args.results}")
