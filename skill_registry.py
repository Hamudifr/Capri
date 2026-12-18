"""
CAPRI — STANDARD SKILL REGISTRY (Layer 23)

Adopts the Agent Skills standard (agentskills.io) — the format every
major skills ecosystem speaks: anthropics/skills, obsidian-skills,
cursor/plugins, stitch-skills, blender-skills, superpowers,
last30days-skill, Claude-BugHunter. A skill is a DIRECTORY containing
a SKILL.md: YAML frontmatter (name, description, ...) plus a markdown
body of operating instructions.

Capri now loads, validates, lists and matches skills from a skills/
directory in that standard format — speaking the ecosystem's language
so its capabilities are portable, discoverable, and composable.

Self-contained: no third-party YAML dependency; a minimal frontmatter
parser handles the flat keys and simple nested metadata the standard
uses.
"""
from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class Skill:
    """One standard Agent Skill: a SKILL.md directory entry."""
    name: str
    description: str
    version: str = ""
    argument_hint: str = ""
    allowed_tools: List[str] = field(default_factory=list)
    license: str = ""
    homepage: str = ""
    repository: str = ""
    author: str = ""
    body: str = ""
    path: str = ""
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "name": self.name, "description": self.description,
            "version": self.version, "argument_hint": self.argument_hint,
            "allowed_tools": self.allowed_tools, "license": self.license,
            "homepage": self.homepage, "repository": self.repository,
            "author": self.author, "path": self.path,
            "body_lines": len(self.body.splitlines()),
        }


def parse_frontmatter(text: str) -> tuple:
    """Parse a SKILL.md: (frontmatter_dict, body). Minimal YAML:
    flat 'key: value' pairs, [list] values, and simple nested maps
    under a top-level key (used by the standard's metadata block)."""
    if not text.startswith("---"):
        return {}, text
    parts = text.split("---", 2)
    if len(parts) < 3:
        return {}, text
    raw, body = parts[1], parts[2]
    fm: Dict[str, Any] = {}
    current_key: Optional[str] = None
    for line in raw.splitlines():
        if not line.strip() or line.strip().startswith("#"):
            continue
        m = re.match(r"^([A-Za-z_][\w-]*):\s*(.*)$", line)
        if m:
            key, val = m.group(1), m.group(2).strip()
            current_key = key
            if val == "":
                fm[key] = {}  # nested map begins
            elif val.startswith("[") and val.endswith("]"):
                fm[key] = [v.strip().strip("'\"")
                           for v in val[1:-1].split(",") if v.strip()]
            else:
                fm[key] = val.strip("'\"")
            continue
        m = re.match(r"^[-*]\s+(.*)$", line)
        if m and current_key is not None:
            if not isinstance(fm.get(current_key), list):
                fm[current_key] = []
            fm[current_key].append(m.group(1).strip().strip("'\""))
            continue
        m = re.match(r"^\s+([A-Za-z_][\w-]*):\s*(.*)$", line)
        if m and current_key is not None and isinstance(fm.get(current_key), dict):
            fm[current_key][m.group(1)] = m.group(2).strip().strip("'\"")
    return fm, body.strip()


class SkillRegistry:
    """Loads and matches standard Agent Skills from a directory."""

    def __init__(self, skills_dir: str = "skills") -> None:
        self.skills_dir = skills_dir

    def _skill_md(self, entry: str) -> Optional[str]:
        path = os.path.join(self.skills_dir, entry, "SKILL.md")
        if os.path.isfile(path):
            with open(path, encoding="utf-8") as f:
                return f.read()
        return None

    def load_all(self) -> List[Skill]:
        skills: List[Skill] = []
        if not os.path.isdir(self.skills_dir):
            return skills
        for entry in sorted(os.listdir(self.skills_dir)):
            full = os.path.join(self.skills_dir, entry)
            if not os.path.isdir(full):
                continue
            text = self._skill_md(entry)
            if text is None:
                continue
            fm, body = parse_frontmatter(text)
            name = str(fm.get("name", "")).strip()
            description = str(fm.get("description", "")).strip()
            if not name or not description:
                continue  # invalid frontmatter -> not a loadable skill
            allowed = fm.get("allowed-tools") or fm.get("allowed_tools") or []
            if isinstance(allowed, str):
                allowed = [a.strip() for a in allowed.split(",") if a.strip()]
            skills.append(Skill(
                name=name,
                description=description,
                version=str(fm.get("version", "")),
                argument_hint=str(fm.get("argument-hint",
                                         fm.get("argument_hint", ""))),
                allowed_tools=list(allowed),
                license=str(fm.get("license", "")),
                homepage=str(fm.get("homepage", "")),
                repository=str(fm.get("repository", "")),
                author=str(fm.get("author", "")),
                body=body,
                path=os.path.join(self.skills_dir, entry, "SKILL.md"),
                metadata=fm.get("metadata", {}) if isinstance(
                    fm.get("metadata", {}), dict) else {},
            ))
        return skills

    def get(self, name: str) -> Optional[Skill]:
        for s in self.load_all():
            if s.name == name:
                return s
        return None

    def match(self, query: str, limit: int = 3) -> List[Skill]:
        """Rank skills by token overlap with the query over name and
        description — the standard's discovery mechanism."""
        q = {t.lower() for t in re.findall(r"[\w-]+", query) if t}
        scored = []
        for s in self.load_all():
            text = f"{s.name} {s.description}".lower()
            tokens = {t for t in re.findall(r"[\w-]+", text)}
            overlap = len(q & tokens)
            if overlap:
                scored.append((overlap, s))
        scored.sort(key=lambda x: (-x[0], x[1].name))
        return [s for _, s in scored[:limit]]

    def validate(self) -> List[dict]:
        """Structural validation of every skill; each problem is a
        receipt (file + reason), never a silent skip."""
        problems = []
        seen = set()
        for s in self.load_all():
            if s.name in seen:
                problems.append({"skill": s.name, "path": s.path,
                                 "problem": "duplicate skill name"})
            seen.add(s.name)
            if not s.body:
                problems.append({"skill": s.name, "path": s.path,
                                 "problem": "empty body"})
            if len(s.description) < 20:
                problems.append({"skill": s.name, "path": s.path,
                                 "problem": "description too short"})
        # directories without SKILL.md are noted, not silently ignored
        if os.path.isdir(self.skills_dir):
            for entry in sorted(os.listdir(self.skills_dir)):
                if os.path.isdir(os.path.join(self.skills_dir, entry)) \
                        and self._skill_md(entry) is None:
                    problems.append({"skill": entry,
                                     "path": os.path.join(
                                         self.skills_dir, entry),
                                     "problem": "directory without SKILL.md"})
        return problems


if __name__ == "__main__":
    import argparse
    import json
    ap = argparse.ArgumentParser(
        description="CAPRI standard skill registry (Layer 23)")
    ap.add_argument("--skills-dir", default="skills")
    ap.add_argument("command", choices=["list", "show", "match",
                                        "validate"])
    ap.add_argument("arg", nargs="?", default="")
    args = ap.parse_args()
    reg = SkillRegistry(args.skills_dir)
    if args.command == "list":
        for s in reg.load_all():
            print(f"{s.name:24s} v{s.version or '-':8s} {s.description[:80]}")
    elif args.command == "show":
        s = reg.get(args.arg)
        if s:
            print(f"# {s.name} (v{s.version or '-'})")
            print(f"description: {s.description}")
            if s.allowed_tools:
                print(f"allowed-tools: {', '.join(s.allowed_tools)}")
            print("-" * 60)
            print(s.body)
        else:
            print(f"skill not found: {args.arg}")
    elif args.command == "match":
        for s in reg.match(args.arg):
            print(f"{s.name:24s} {s.description[:80]}")
    elif args.command == "validate":
        problems = reg.validate()
        if problems:
            for p in problems:
                print(f"INVALID {p['skill']}: {p['problem']} ({p['path']})")
        else:
            print(f"all {len(reg.load_all())} skills valid")
