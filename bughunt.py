"""
CAPRI — SELF-BUG-HUNT (Layer 25)

Adapted from Claude-BugHunter's hunt discipline, the superpowers
verification methodology, and ARTEX's "keeps its receipts" principle:
the swarm hunts for REAL bugs in its own code and contracts before
anything is trusted. Every finding is a receipt — check, file, line,
evidence, severity, suggested fix — never a vague claim.

Checks, all run for real:
  - ENGINE CONTRACTS: every ENGINE_MAP entry imports, the solver
    exists, and its signature accepts the class's DEFAULT_PARAMS.
  - MEMORY INTEGRITY: ledger / policy / lexicon / results files parse
    and carry their required keys.
  - SKILL VALIDITY: every skills/*/SKILL.md has valid frontmatter and
    a name matching its directory.
  - CODE HYGIENE: AST scan of Capri's own modules for silent exception
    swallowing and mutable default arguments.
  - IMPORTABILITY: every core module imports cleanly.

A clean hunt is evidence about this run, not proof of perfection.
"""
from __future__ import annotations

import ast
import importlib
import inspect
import json
import os
from datetime import datetime, timezone
from typing import Any, Dict, List

from skill_registry import SkillRegistry, parse_frontmatter
# Host-injected: arena router coupling removed in this slice.
# Trusted host code passes engine_map/default_params explicitly; empty
# defaults mean no engine contracts are claimed or checked.
ENGINE_MAP: dict = {}
DEFAULT_PARAMS: dict = {}

# Only modules landed on main; host may inject a wider list.
CORE_MODULES = ["skill_registry", "digest", "swarm_self_improve", "bughunt"]


class BugHunt:
    """Real self-verification over Capri's code and contracts."""

    def __init__(self, root: str = ".",
                 results_path: str = "bughunt_results.jsonl",
                 skills_dir: str = "skills",
                 engine_map: dict | None = None,
                 default_params: dict | None = None,
                 core_modules: list | None = None,
                 memory_files: tuple = ()) -> None:
        self.root = root
        self.results_path = results_path
        self.skills_dir = skills_dir
        self.engine_map = ENGINE_MAP if engine_map is None else engine_map
        self.default_params = (DEFAULT_PARAMS if default_params is None
                               else default_params)
        self.core_modules = (CORE_MODULES if core_modules is None
                             else core_modules)
        # (filename, kind) pairs the host opts into checking.
        self.memory_files = memory_files

    # ---- receipts -------------------------------------------
    @staticmethod
    def _day(ts: str):
        if not ts:
            return None
        try:
            dt = datetime.fromisoformat(ts.replace("Z", "+00:00"))
            return dt.astimezone(timezone.utc).strftime("%Y-%m-%d")
        except (ValueError, TypeError):
            return None

    def _receipt(self, check: str, severity: str, file: str,
                 line: int, evidence: str, fix: str) -> dict:
        return {"check": check, "severity": severity, "file": file,
                "line": line, "evidence": evidence, "fix": fix}

    # ---- engine contracts -----------------------------------
    def _check_engine_contracts(self) -> List[dict]:
        findings = []
        for cls, (mod_name, fn_name) in self.engine_map.items():
            try:
                mod = importlib.import_module(mod_name)
            except Exception as exc:
                findings.append(self._receipt(
                    "engine_contract", "high", mod_name + ".py", 0,
                    f"module '{mod_name}' failed to import: {exc}",
                    "fix the import or the module"))
                continue
            if not hasattr(mod, fn_name):
                findings.append(self._receipt(
                    "engine_contract", "high", mod_name + ".py", 0,
                    f"'{mod_name}' has no function '{fn_name}'",
                    f"add or rename the solver to '{fn_name}'"))
                continue
            solver = getattr(mod, fn_name)
            try:
                params = set(inspect.signature(solver).parameters)
            except (TypeError, ValueError):
                findings.append(self._receipt(
                    "engine_contract", "medium", mod_name + ".py", 0,
                    f"'{fn_name}' signature could not be inspected",
                    "define the solver with explicit parameters"))
                continue
            missing = [k for k in self.default_params.get(cls, {})
                       if k not in params]
            if missing:
                findings.append(self._receipt(
                    "engine_contract", "high", mod_name + ".py", 0,
                    f"'{fn_name}' cannot accept params {missing} for "
                    f"class '{cls}' (signature: {sorted(params)})",
                    "extend the solver signature or fix DEFAULT_PARAMS"))
        return findings

    # ---- memory integrity ----------------------------------
    def _check_memory_integrity(self) -> List[dict]:
        findings = []
        checks = [(fname, kind, lambda r: isinstance(r, dict))
                  for fname, kind in self.memory_files]
        for fname, kind, ok in checks:
            path = os.path.join(self.root, fname)
            if not os.path.exists(path):
                findings.append(self._receipt(
                    "memory_integrity", "medium", fname, 0,
                    f"memory file '{fname}' is missing",
                    "regenerate or restore the memory file"))
                continue
            n = 0
            with open(path) as f:
                for i, line in enumerate(f, 1):
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        r = json.loads(line)
                    except json.JSONDecodeError as exc:
                        findings.append(self._receipt(
                            "memory_integrity", "high", fname, i,
                            f"unparseable line: {exc}",
                            "fix the corrupt line"))
                        continue
                    if not ok(r):
                        findings.append(self._receipt(
                            "memory_integrity", "medium", fname, i,
                            f"record is not an object: {str(r)[:60]}",
                            "write records as JSON objects"))
                        continue
                    n += 1
                    if kind == "ledger" and r.get("problem_class") \
                            and not isinstance(r.get("solve"), dict):
                        findings.append(self._receipt(
                            "memory_integrity", "medium", fname, i,
                            f"swarm run lacks a solve object: "
                            f"{r.get('problem_class')}",
                            "records need solve: {...} for runs"))
                    if kind == "policy" and r.get("problem_class") \
                            and not r.get("engine_mod"):
                        findings.append(self._receipt(
                            "memory_integrity", "medium", fname, i,
                            f"policy entry lacks engine_mod: "
                            f"{r.get('problem_class')}",
                            "policy entries need engine_mod"))
                    if kind == "lexicon" and r.get("kind") == "learned" \
                            and not r.get("cls"):
                        findings.append(self._receipt(
                            "memory_integrity", "medium", fname, i,
                            "learned signal lacks cls",
                            "learned signals need a cls field"))
                    # future-dated records (clock drift / wrong ts)
                    ts = r.get("ts") or r.get("learned_at") \
                        or r.get("generated_at")
                    fd = self._day(ts)
                    if fd:
                        future = self._parse_day(fd)
                        now = datetime.now(timezone.utc).date()
                        if future and future > now:
                            delta = (future - now).days
                            if delta > 1:
                                findings.append(self._receipt(
                                    "memory_integrity", "medium", fname, i,
                                    f"record dated {fd} is {delta} days in "
                                    "the future",
                                    "fix the record timestamp or clock"))
            _ = n
        return findings

    @staticmethod
    def _parse_day(day: str):
        try:
            return datetime.strptime(day, "%Y-%m-%d").date()
        except ValueError:
            return None

    # ---- skill validity ------------------------------------
    def _check_skills(self) -> List[dict]:
        findings = []
        reg = SkillRegistry(self.skills_dir)
        for s in reg.load_all():
            dir_name = os.path.basename(os.path.dirname(s.path))
            if s.name != dir_name:
                findings.append(self._receipt(
                    "skill_validity", "medium", s.path, 1,
                    f"skill name '{s.name}' != directory '{dir_name}'",
                    "rename the skill or its directory to match"))
        # malformed SKILL.md files (not loaded by the registry)
        if os.path.isdir(self.skills_dir):
            for entry in sorted(os.listdir(self.skills_dir)):
                full = os.path.join(self.skills_dir, entry)
                skill_md = os.path.join(full, "SKILL.md")
                if os.path.isdir(full) and os.path.isfile(skill_md):
                    with open(skill_md, encoding="utf-8") as f:
                        text = f.read()
                    fm, _ = parse_frontmatter(text)
                    if not fm.get("name") or not fm.get("description"):
                        findings.append(self._receipt(
                            "skill_validity", "high", skill_md, 1,
                            "SKILL.md frontmatter lacks name or "
                            "description",
                            "add name and description to frontmatter"))
        return findings

    # ---- code hygiene (AST) --------------------------------
    def _check_hygiene(self) -> List[dict]:
        findings = []
        targets = [m + ".py" for m in self.core_modules
                   if os.path.exists(os.path.join(self.root, m + ".py"))]
        for fname in targets:
            path = os.path.join(self.root, fname)
            try:
                with open(path) as fh:
                    tree = ast.parse(fh.read(), filename=path)
            except SyntaxError as exc:
                findings.append(self._receipt(
                    "code_hygiene", "high", fname, exc.lineno or 0,
                    f"syntax error: {exc.msg}", "fix the syntax"))
                continue
            for node in ast.walk(tree):
                # silent exception swallowing: except ...: pass
                if isinstance(node, ast.ExceptHandler):
                    body = node.body
                    if len(body) == 1 and isinstance(body[0], ast.Pass):
                        findings.append(self._receipt(
                            "code_hygiene", "low", fname, node.lineno,
                            "silent exception swallowing (except: pass)",
                            "log or handle the exception explicitly"))
                # mutable default arguments
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    for d in node.args.defaults:
                        if isinstance(d, (ast.List, ast.Dict, ast.Set)):
                            findings.append(self._receipt(
                                "code_hygiene", "medium", fname,
                                node.lineno,
                                f"mutable default argument in "
                                f"'{node.name}'",
                                "use None and build inside the function"))
        return findings

    # ---- importability --------------------------------------
    def _check_imports(self) -> List[dict]:
        findings = []
        for mod in self.core_modules:
            try:
                importlib.import_module(mod)
            except Exception as exc:
                findings.append(self._receipt(
                    "importability", "high", mod + ".py", 0,
                    f"import failed: {type(exc).__name__}: {exc}",
                    "fix the module so it imports cleanly"))
        return findings

    # ---- orchestrate -----------------------------------------
    def run(self) -> dict:
        findings: List[dict] = []
        findings += self._check_engine_contracts()
        findings += self._check_memory_integrity()
        findings += self._check_skills()
        findings += self._check_hygiene()
        findings += self._check_imports()
        high = sum(1 for f in findings if f["severity"] == "high")
        report = {
            "generated_at": datetime.now(timezone.utc).strftime(
                "%Y-%m-%dT%H:%M:%SZ"),
            "checks_run": ["engine_contracts", "memory_integrity",
                           "skill_validity", "code_hygiene",
                           "importability"],
            "findings": findings,
            "finding_count": len(findings),
            "high_severity": high,
            "verdict": ("clean — no findings" if not findings else
                        f"{len(findings)} findings ({high} high)"),
        }
        report["persisted"] = self._persist(report)
        return report

    def _persist(self, report: dict) -> bool:
        try:
            with open(self.results_path, "a") as f:
                f.write(json.dumps(report) + "\n")
            return True
        except OSError:
            return False


def run_bughunt(root: str = ".",
                results_path: str = "bughunt_results.jsonl",
                skills_dir: str = "skills") -> dict:
    """Public API: self-bug-hunt over Capri's code and contracts."""
    return BugHunt(root=root, results_path=results_path,
                   skills_dir=skills_dir).run()


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(
        description="CAPRI self-bug-hunt (Layer 25)")
    ap.add_argument("--root", default=".")
    ap.add_argument("--results", default="bughunt_results.jsonl")
    ap.add_argument("--skills-dir", default="skills")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    report = run_bughunt(args.root, args.results, args.skills_dir)
    if args.json:
        print(json.dumps(report, indent=2, default=str))
    else:
        print("=" * 72)
        print("CAPRI SELF-BUG-HUNT — Layer 25")
        print("=" * 72)
        for f in report["findings"]:
            print(f"[{f['severity'].upper():6s}] {f['check']}: "
                  f"{f['file']}:{f['line']} — {f['evidence']}")
        print(f"\nverdict: {report['verdict']}")
        print(f"results persisted -> {args.results}")
