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
import re
from datetime import datetime, timezone
from typing import Any, Dict, List

from skill_registry import SkillRegistry, parse_frontmatter

PENDING_DIR = "_pending_updates"
_SKILL_NAME = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
_MAX_SKILL_NAME = 64


def _valid_skill_name(name: Any) -> bool:
    return (
        type(name) is str
        and 1 <= len(name) <= _MAX_SKILL_NAME
        and _SKILL_NAME.fullmatch(name) is not None
    )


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
    def _rejected(self, name: Any, reason: str) -> dict:
        return {
            "action": "rejected",
            "skill": name if type(name) is str else None,
            "reason": reason,
            "verdict": "rejected",
        }

    def _adopt_new(self, proposal: dict) -> dict:
        name = proposal.get("name")
        body = proposal.get("skill_md", "")
        if not _valid_skill_name(name):
            return self._rejected(name, "invalid skill name; expected a lowercase hyphenated slug")
        if type(body) is not str:
            return self._rejected(name, "skill body must be text")
        fm, parsed_body = parse_frontmatter(body)
        if (
            fm.get("name") != name
            or not fm.get("description")
            or not parsed_body.strip()
        ):
            return self._rejected(name, "skill frontmatter/body failed validation before write")

        root = os.path.realpath(self.skills_dir)
        if not os.path.isdir(root):
            return self._rejected(name, "skills root is not an existing directory")
        if any(skill.name == name for skill in SkillRegistry(root).load_all()):
            return self._rejected(name, "skill name already exists in the registry")
        skill_dir = os.path.join(root, name)
        try:
            # Exclusive directory creation prevents a stale proposal from
            # replacing an existing skill or following a pre-created symlink.
            os.mkdir(skill_dir)
        except FileExistsError:
            return self._rejected(name, "target skill directory already exists")
        except OSError:
            return self._rejected(name, "target skill directory could not be created safely")

        path = os.path.join(skill_dir, "SKILL.md")
        try:
            if os.path.islink(skill_dir) or os.path.commonpath(
                [root, os.path.realpath(skill_dir)]
            ) != root:
                raise OSError("skill directory escaped skills root")
            with open(path, "x", encoding="utf-8") as stream:
                stream.write(body)
        except (OSError, ValueError):
            try:
                os.rmdir(skill_dir)
            except OSError:
                pass
            return self._rejected(name, "exclusive skill creation failed safely")

        reg = SkillRegistry(root)
        loaded = any(skill.name == name for skill in reg.load_all())
        return {
            "action": "adopted",
            "skill": name,
            "path": os.path.relpath(path, root),
            "bytes": len(body.encode("utf-8")),
            "sha256": self._sha256(body),
            "frontmatter_valid": True,
            "registry_loaded": loaded,
            "verdict": "adopted" if loaded else "adopted_unverified",
        }

    def _hold_update(self, proposal: dict) -> dict:
        """Create a pending proposal without replacing any existing proposal."""
        name = proposal.get("name")
        body = proposal.get("skill_md", "")
        if not _valid_skill_name(name):
            return self._rejected(name, "invalid skill name; expected a lowercase hyphenated slug")
        if type(body) is not str:
            return self._rejected(name, "pending skill body must be text")
        fm, parsed_body = parse_frontmatter(body)
        if (
            fm.get("name") != name
            or not fm.get("description")
            or not parsed_body.strip()
        ):
            return self._rejected(name, "pending skill frontmatter/body failed validation before write")

        root = os.path.realpath(self.skills_dir)
        if not os.path.isdir(root):
            return self._rejected(name, "skills root is not an existing directory")
        pending_dir = os.path.join(root, PENDING_DIR)
        try:
            os.makedirs(pending_dir, exist_ok=True)
            if os.path.islink(pending_dir) or os.path.commonpath(
                [root, os.path.realpath(pending_dir)]
            ) != root:
                return self._rejected(name, "pending directory escapes skills root")
        except (OSError, ValueError):
            return self._rejected(name, "pending directory could not be prepared safely")

        path = os.path.join(pending_dir, name + ".md")
        expected = body.encode("utf-8")
        try:
            with open(path, "xb") as stream:
                stream.write(expected)
            status = "created"
        except FileExistsError:
            if os.path.islink(path):
                return self._rejected(name, "existing pending proposal is a symlink")
            try:
                with open(path, "rb") as stream:
                    existing = stream.read()
            except OSError:
                return self._rejected(name, "existing pending proposal could not be read safely")
            if existing != expected:
                return self._rejected(name, "conflicting pending proposal already exists; existing bytes preserved")
            status = "already_present_identical"
        except OSError:
            return self._rejected(name, "exclusive pending proposal creation failed")

        return {
            "action": "held",
            "skill": name,
            "path": os.path.relpath(path, root),
            "bytes": len(expected),
            "sha256": self._sha256(body),
            "status": status,
            "reason": "update proposal stored without replacing existing pending content",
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
            if not isinstance(p, dict):
                adoptions.append(self._rejected(None, "proposal record must be an object"))
                continue
            if p.get("verdict") != "proposed":
                continue
            if p.get("kind") == "new":
                adoptions.append(self._adopt_new(p))
            elif p.get("kind") == "update":
                adoptions.append(self._hold_update(p))
            else:
                adoptions.append(self._rejected(p.get("name"), "unsupported proposal kind"))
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
            "rejected": [a for a in adoptions if a["action"] == "rejected"],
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
        # A rejection/adoption receipt is part of the safety boundary. Never
        # report a completed run if its audit record could not be made durable.
        payload = (json.dumps(report, sort_keys=True) + "\n").encode("utf-8")
        flags = os.O_WRONLY | os.O_CREAT | os.O_APPEND
        flags |= getattr(os, "O_BINARY", 0)
        descriptor = os.open(self.results_path, flags, 0o600)
        try:
            offset = 0
            while offset < len(payload):
                written = os.write(descriptor, payload[offset:])
                if written <= 0:
                    raise OSError("adoption receipt write made no progress")
                offset += written
            os.fsync(descriptor)
        finally:
            os.close(descriptor)
        if os.name == "posix":
            directory = os.path.dirname(os.path.abspath(self.results_path)) or "."
            directory_fd = os.open(directory, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
            try:
                os.fsync(directory_fd)
            finally:
                os.close(directory_fd)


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
