"""Deterministic module-coverage audit for the Capri runtime.

Motivated by learning LL-08: "no same-named test file" is **not** a reliable
coverage signal. Coverage is established by integration/behavior test files
that import and exercise a module without naming it in the filename. This tool
mechanically maps each runtime module to the test files that reference it (or
its public symbols) so a false "untested" list cannot recur.

The audit is heuristic by design and clearly labeled: it reports which test
files reference a module, not whether every behavior is asserted. It is
deterministic (sorted output) and stdlib-only (``ast`` + ``re``), so it is safe
to run in CI and offline.
"""

from __future__ import annotations

import ast
import os
import re
from dataclasses import dataclass

__all__ = [
    "ModuleCoverage",
    "CoverageReport",
    "audit_coverage",
    "render_report",
]

# A module is considered covered if a test file references its dotted import
# path or any of its public symbols. Whole-word symbol matching avoids
# substring false positives.

# Symbols too generic to be a coverage signal on their own (LL-09). Matching
# these by name alone would flag a module as covered by every file that merely
# happens to use a common name like ``main``. They are excluded from symbol
# matching; a module exposing only generic symbols is covered by its dotted
# import path instead.
_GENERIC_SYMBOLS = frozenset(
    {
        "main",
        "run",
        "load",
        "get",
        "set",
        "add",
        "new",
        "create",
        "build",
        "make",
        "init",
        "setup",
        "start",
        "stop",
        "close",
        "open",
        "call",
        "apply",
        "use",
        "base",
        "root",
    }
)


def _distinctive_symbols(symbols: tuple[str, ...]) -> tuple[str, ...]:
    """Public symbols that are strong coverage evidence (not generic)."""
    return tuple(s for s in symbols if s not in _GENERIC_SYMBOLS)


@dataclass(frozen=True, slots=True)
class ModuleCoverage:
    """Coverage status for one runtime module."""

    module: str
    path: str
    public_symbols: tuple[str, ...]
    covered_by: tuple[str, ...]  # test file names (relative), sorted

    @property
    def covered(self) -> bool:
        return bool(self.covered_by)


@dataclass(frozen=True, slots=True)
class CoverageReport:
    """Aggregate coverage over the audited packages."""

    modules: tuple[ModuleCoverage, ...]

    @property
    def total(self) -> int:
        return len(self.modules)

    @property
    def covered_count(self) -> int:
        return sum(1 for m in self.modules if m.covered)

    @property
    def uncovered(self) -> tuple[ModuleCoverage, ...]:
        return tuple(m for m in self.modules if not m.covered)


def _public_symbols(source: str) -> tuple[str, ...]:
    """Return the module's public symbols, from ``__all__`` or top-level defs."""
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return ()

    names: list[str] = []
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id == "__all__":
                    try:
                        value = ast.literal_eval(node.value)
                    except (ValueError, SyntaxError):
                        continue
                    if isinstance(value, (list, tuple)):
                        return tuple(str(v) for v in value)
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            names.append(node.name)
    return tuple(sorted(names))


def _module_dotted(packages_dir: str, file_path: str) -> str:
    """Dotted module path for a file inside ``packages_dir``.

    Includes the top-level package name so the result matches real import
    paths (e.g. ``capri_runtime.metrics`` for ``capri_runtime/metrics.py``).
    """
    rel = os.path.relpath(file_path, packages_dir)
    parts = [os.path.basename(os.path.normpath(packages_dir))]
    parts.extend(os.path.splitext(rel)[0].replace(os.sep, ".").split("."))
    return ".".join(parts)


def _scan_tests(tests_dir: str) -> list[tuple[str, str]]:
    """Return ``(test_file_name, file_content)`` for every test module."""
    found: list[tuple[str, str]] = []
    if not os.path.isdir(tests_dir):
        return found
    for name in sorted(os.listdir(tests_dir)):
        if not (name.startswith("test_") and name.endswith(".py")):
            continue
        path = os.path.join(tests_dir, name)
        if not os.path.isfile(path):
            continue
        with open(path, "r", encoding="utf-8", errors="replace") as fh:
            found.append((name, fh.read()))
    return found


def _references(module: str, symbols: tuple[str, ...], text: str) -> bool:
    """True if test text references the module or any distinctive public symbol."""
    if re.search(rf"\b{re.escape(module)}\b", text):
        return True
    for symbol in _distinctive_symbols(symbols):
        if re.search(rf"\b{re.escape(symbol)}\b", text):
            return True
    return False


def audit_coverage(
    packages_dir: str,
    tests_dir: str,
    *,
    patterns: tuple[str, ...] = ("*.py",),
) -> CoverageReport:
    """Audit which test files cover each module under ``packages_dir``.

    ``packages_dir`` is scanned recursively for Python modules (skipping
    ``__init__.py`` and ``__pycache__``). Each module is matched against every
    test file by dotted import path or public symbol name.
    """
    test_files = _scan_tests(tests_dir)
    modules: list[ModuleCoverage] = []

    for root, dirs, files in os.walk(packages_dir):
        dirs[:] = sorted(d for d in dirs if d != "__pycache__")
        for name in sorted(files):
            if not name.endswith(".py") or name == "__init__.py":
                continue
            path = os.path.join(root, name)
            module = _module_dotted(packages_dir, path)
            with open(path, "r", encoding="utf-8", errors="replace") as fh:
                source = fh.read()
            symbols = _public_symbols(source)
            covered_by = tuple(
                test_name for test_name, text in test_files
                if _references(module, symbols, text)
            )
            modules.append(
                ModuleCoverage(
                    module=module,
                    path=path,
                    public_symbols=symbols,
                    covered_by=covered_by,
                )
            )

    modules.sort(key=lambda m: m.module)
    return CoverageReport(modules=tuple(modules))


def render_report(report: CoverageReport) -> str:
    """Render a human-readable coverage report."""
    lines = [
        f"Capri coverage audit: {report.covered_count}/{report.total} modules "
        f"referenced by tests",
        "",
    ]
    for m in report.modules:
        status = "covered" if m.covered else "UNCOVERED"
        if m.covered:
            detail = f"{len(m.covered_by)} test file(s): " + ", ".join(m.covered_by)
        else:
            detail = "no test references this module or its symbols"
        lines.append(f"[{status}] {m.module}")
        lines.append(f"    symbols: {', '.join(m.public_symbols) or '(none)'}")
        lines.append(f"    {detail}")
    if report.uncovered:
        lines.append("")
        lines.append(
            "Uncovered modules (candidates for direct tests): "
            + ", ".join(m.module for m in report.uncovered)
        )
    return "\n".join(lines)
