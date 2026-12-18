"""
CAPRI — SELF-EVOLVING SKILL LOOP (Layer 26)

The swarm can now digest its memory, hunt its own bugs, and author
skills in the standard format. Layer 26 closes the loop: it reads the
swarm's REAL findings (bughunt receipts + digest reports) and derives
evidence-bound candidate skill evolution — new skills where a gap is
measured, updates where a check keeps firing — then validates every
candidate through the real skill registry parser before proposing it.

The engine PROPOSES, never silently overwrites: every candidate is a
receipt (candidate name, kind, evidence, rationale, generated
SKILL.md body, validation result, verdict). Dismissed candidates carry
their dismissal reason, not silence. The proposal ledger is the
swarm's evolution memory — the input to capri-skill-author, which
materializes an approved proposal into a real SKILL.md.

Loop, all steps real:
  1. LOAD  the persisted bughunt + digest findings
  2. DERIVE candidates from the findings (never from recall)
  3. VALIDATE each candidate's SKILL.md through the registry parser
  4. PROPOSE with receipts; dismiss duplicates / unsupported evidence
  5. PERSIST the evolution ledger
"""
from __future__ import annotations

import json
import os
import re
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from skill_registry import SkillRegistry, parse_frontmatter


class SkillEvolutionEngine:
    """Derives and validates evidence-bound skill evolution proposals."""

    def __init__(self, skills_dir: str = "skills", memory_dir: str = ".",
                 results_path: str = "skill_evolution_results.jsonl") -> None:
        self.skills_dir = skills_dir
        self.memory_dir = memory_dir
        self.results_path = results_path

    # ---- loading ----------------------------------------------
    def _load_findings(self) -> Dict[str, List[dict]]:
        findings: Dict[str, List[dict]] = {
            "bughunt": [], "digest": [],
        }
        for key, fname in (("bughunt", "bughunt_results.jsonl"),
                           ("digest", "digest_results.jsonl")):
            path = os.path.join(self.memory_dir, fname)
            if not os.path.exists(path):
                continue
            with open(path) as f:
                for line in f:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        r = json.loads(line)
                    except json.JSONDecodeError:
                        continue
                    if key == "bughunt":
                        for fnd in r.get("findings", []):
                            findings[key].append({
                                "check": fnd.get("check"),
                                "severity": fnd.get("severity"),
                                "file": fnd.get("file"),
                                "line": fnd.get("line"),
                                "evidence": fnd.get("evidence"),
                                "fix": fnd.get("fix"),
                            })
                    else:
                        findings[key].append(r)
        return findings

    # ---- derivation ------------------------------------------
    @staticmethod
    def _bughunt_candidates(findings: List[dict]) -> List[dict]:
        """Turn recurring check patterns into candidate skill updates.
        Only checks whose fix targets a SKILL-OWNED surface produce a
        skill candidate — the candidate's evidence is the finding."""
        by_check: Dict[str, List[dict]] = {}
        for f in findings:
            key = f.get("check") or "unknown"
            by_check.setdefault(key, []).append(f)
        candidates = []
        # skill-validity findings -> strengthen the skill-author skill
        if "skill_validity" in by_check:
            hits = by_check["skill_validity"]
            bad = [h for h in hits if h.get("severity") in
                   ("high", "medium")]
            if bad:
                candidates.append({
                    "name": "capri-skill-author",
                    "kind": "update",
                    "evidence": [f"{h['file']}:{h.get('line')} "
                                 f"{h.get('evidence')}" for h in bad],
                    "rationale": (
                        f"{len(bad)} skill-validity finding(s) fired in the "
                        "real bug-hunt — the authoring discipline should "
                        "encode the exact rules that keep failing "
                        "(name/directory agreement, frontmatter keys)."),
                    "evidence_kind": "bughunt",
                })
        # hygiene findings -> a hygiene guard skill
        hygiene = by_check.get("code_hygiene", [])
        if hygiene:
            sites = [f"{h['file']}:{h.get('line')}" for h in hygiene]
            candidates.append({
                "name": "capri-verify",
                "kind": "update",
                "evidence": sites,
                "rationale": (
                    f"{len(hygiene)} code-hygiene finding(s) across "
                    "the core modules — the verification discipline should "
                    "require the hygiene scan before a change ships."),
                "evidence_kind": "bughunt",
            })
        # memory integrity findings -> a memory-guard skill
        mem = by_check.get("memory_integrity", [])
        if mem:
            sites = [f"{h['file']}:{h.get('line')}" for h in mem]
            candidates.append({
                "name": "capri-digest",
                "kind": "update",
                "evidence": sites,
                "rationale": (
                    f"{len(mem)} memory-integrity finding(s) — the digest "
                    "skill should carry the memory contract it validates "
                    "against, so quiet corruption is caught at digest time."),
                "evidence_kind": "bughunt",
            })
        return candidates

    @staticmethod
    def _digest_candidates(digests: List[dict]) -> List[dict]:
        """Turn measured solve gaps into solver-focused skill proposals."""
        candidates = []
        for d in digests:
            for cls, stats in (d.get("class_activity") or {}).items():
                # Class labels originate in persisted memory. Never let them
                # become filesystem-facing skill names without strict validation.
                if (
                    type(cls) is not str
                    or not 1 <= len(cls) <= 52
                    or re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", cls) is None
                ):
                    continue
                if type(stats) is not dict:
                    continue
                runs = stats.get("runs", 0)
                optimal = stats.get("optimal", 0)
                if (
                    type(runs) is int
                    and type(optimal) is int
                    and runs >= 5
                    and 0 <= optimal <= runs
                    and optimal / runs < 0.7
                ):
                    candidates.append({
                        "name": f"capri-solve-{cls}",
                        "kind": "new",
                        "evidence": [
                            f"digest: {cls} {optimal}/{runs} optimal "
                            f"({optimal / runs:.2f})"],
                        "rationale": (
                            f"measured solve gap on '{cls}': "
                            f"{optimal}/{runs} optimal in the digest window — "
                            "a dedicated solve skill should pin the "
                            "strengthening procedure for this class."),
                        "evidence_kind": "digest",
                    })
        return candidates

    # ---- validation -------------------------------------------
    def _validate_candidate(self, name: str, description: str,
                            body: str) -> dict:
        fm, parsed_body = parse_frontmatter(body)
        safe_name = (
            type(name) is str
            and 1 <= len(name) <= 64
            and re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name) is not None
        )
        checks = {
            "safe_name": safe_name,
            "has_frontmatter": bool(fm),
            "has_name": bool(fm.get("name")),
            "has_description": bool(fm.get("description")),
            "name_matches": fm.get("name") == name,
            "has_body": bool(parsed_body.strip()),
        }
        return {"passed": all(checks.values()), "checks": checks}

    def _render_skill_md(self, candidate: dict) -> str:
        name = candidate["name"]
        desc = ("Auto-evolved skill proposed from real swarm findings — "
                "see the evolution ledger receipt for evidence.")
        body_lines = [
            "## When to use",
            "",
            f"Use this skill when the swarm works on **{name}** work "
            "derived from its own measured findings.",
            "",
            "## Evidence base",
            "",
        ]
        for ev in candidate.get("evidence", []):
            body_lines.append(f"- `{ev}`")
        body_lines += [
            "",
            "## Discipline",
            "",
            "- Run the real tool; never claim a result without its receipt.",
            "- Record every run in the ledger before it counts.",
            "",
            "## Source of this skill",
            "",
            f"- kind: `{candidate.get('kind')}`",
            f"- rationale: {candidate.get('rationale')}",
        ]
        body = "\n".join(body_lines)
        return f"---\nname: {name}\ndescription: {desc}\n---\n{body}\n"

    def _existing_skill_names(self) -> set:
        reg = SkillRegistry(self.skills_dir)
        return {s.name for s in reg.load_all()}

    # ---- orchestrate -----------------------------------------
    def run(self) -> dict:
        findings = self._load_findings()
        raw = self._bughunt_candidates(findings["bughunt"]) + \
            self._digest_candidates(findings["digest"])
        # the ledger accumulates every run; the same measured gap
        # recurs across digest reports. Deduplicate by (name, kind),
        # merging evidence, so one proposal summarizes all sources.
        merged: Dict[tuple, dict] = {}
        for cand in raw:
            key = (cand["name"], cand["kind"])
            if key not in merged:
                merged[key] = dict(cand)
            else:
                existing_c = merged[key]
                seen = set(existing_c["evidence"])
                for ev in cand["evidence"]:
                    if ev not in seen:
                        existing_c["evidence"].append(ev)
                        seen.add(ev)
        raw = list(merged.values())
        existing = self._existing_skill_names()
        proposals: List[dict] = []
        for cand in raw:
            name = cand["name"]
            description = "Auto-evolved skill from real swarm findings."
            body = self._render_skill_md(cand)
            validation = self._validate_candidate(
                name, description, body)
            # dismissal rules, all with receipts
            if cand["kind"] == "new" and name in existing:
                verdict = "dismissed"
                dismissal = (
                    f"skill '{name}' already exists in the registry — "
                    "an update, not a new skill, is the correct move")
            elif not cand.get("evidence"):
                verdict = "dismissed"
                dismissal = ("no evidence attached — not derivable from "
                             "real findings")
            elif not validation["passed"]:
                verdict = "dismissed"
                dismissal = ("candidate failed registry validation: "
                             f"{validation['checks']}")
            else:
                verdict = "proposed"
                dismissal = None
            proposals.append({
                "name": name,
                "kind": cand["kind"],
                "rationale": cand["rationale"],
                "evidence": cand["evidence"],
                "evidence_kind": cand["evidence_kind"],
                "skill_md": body,
                "validation": validation,
                "verdict": verdict,
                "dismissal": dismissal,
            })
        report = {
            "generated_at": datetime.now(timezone.utc).strftime(
                "%Y-%m-%dT%H:%M:%SZ"),
            "inputs": {
                "bughunt_findings": len(findings["bughunt"]),
                "digest_reports": len(findings["digest"]),
            },
            "candidates_derived": len(raw),
            "proposals": proposals,
            "proposed": sum(1 for p in proposals
                            if p["verdict"] == "proposed"),
            "dismissed": sum(1 for p in proposals
                             if p["verdict"] == "dismissed"),
            "verdict": (
                f"{len(proposals)} proposal(s) — "
                f"{sum(1 for p in proposals if p['verdict'] == 'proposed')}"
                " proposed, "
                f"{sum(1 for p in proposals if p['verdict'] == 'dismissed')}"
                " dismissed"),
        }
        self._persist(report)
        return report

    def _persist(self, report: dict) -> None:
        try:
            with open(self.results_path, "a") as f:
                f.write(json.dumps(report) + "\n")
        except OSError:
            pass


def run_skill_evolution(skills_dir: str = "skills", memory_dir: str = ".",
                        results_path: str = "skill_evolution_results.jsonl"
                        ) -> dict:
    """Public API: derive and validate skill evolution proposals."""
    return SkillEvolutionEngine(
        skills_dir=skills_dir, memory_dir=memory_dir,
        results_path=results_path).run()


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(
        description="CAPRI self-evolving skill loop (Layer 26)")
    ap.add_argument("--skills-dir", default="skills")
    ap.add_argument("--memory-dir", default=".")
    ap.add_argument("--results", default="skill_evolution_results.jsonl")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    report = run_skill_evolution(args.skills_dir, args.memory_dir,
                                 args.results)
    if args.json:
        print(json.dumps(report, indent=2, default=str))
    else:
        print("=" * 72)
        print("CAPRI SELF-EVOLVING SKILL LOOP — Layer 26")
        print("=" * 72)
        print(f"inputs: {report['inputs']['bughunt_findings']} bughunt "
              f"findings, {report['inputs']['digest_reports']} digest "
              "reports")
        print(f"derived {report['candidates_derived']} candidate(s)")
        for p in report["proposals"]:
            mark = "PROPOSED" if p["verdict"] == "proposed" else \
                "DISMISSED"
            print(f"[{mark:8s}] {p['name']} ({p['kind']}) — "
                  f"{p['rationale'][:80]}...")
            if p["dismissal"]:
                print(f"           reason: {p['dismissal']}")
        print(f"\nverdict: {report['verdict']}")
        print(f"ledger persisted -> {args.results}")
