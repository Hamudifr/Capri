"""Anvil conformance core (S812).

Deterministic, stdlib-only **self-check** that enforces the Anvil standard
across every pattern module in ``capri_runtime/``. This is the
self-improvement layer: it turns the manual gates applied during each
batch (the collision grep, the distillation-count check, the
``{key, reason}`` shape check, the affirm/guard check, the description
cap) into a permanent, tested conformance check that measures and polices
the whole corpus.

Checks performed over every ``*_patterns.py`` module:

* **distillation bar** — every module carries at least
  ``ANVIL_MIN_DISTILLATIONS`` (12) executable ``_decision`` distillations;
* **distillation shape** — every ``_decision`` returns a dict literal
  carrying a ``reason`` key (AST-verified, no execution needed);
* **anti-pattern shape** — every anti-pattern definition carries both an
  ``affirm`` and a ``guard`` (or, for the legacy ``_check_*`` form, a
  detection predicate);
* **required surface** — every module exposes ``PATTERN_AREAS``,
  ``IDIOMS``, ``ANTI_PATTERNS``, ``classify_pattern_area``,
  ``select_idiom``, ``detect_anti_pattern``, a review dataclass and
  ``format_review``;
* **name uniqueness** — every ``_decision`` name is unique across the
  whole pattern tree (the collision gate, automated);
* **registry cap** — every capability-registry description is within
  ``_MAX_DESCRIPTION``.

Modules are loaded by file path (``importlib.util.spec_from_file_location``)
so the checker never triggers the package ``__init__`` (and its ``nacl``
dependency) and runs with the stdlib alone.

Deterministic, offline, stdlib-only.
"""
from __future__ import annotations

import ast
import importlib.util
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Tuple

__all__ = [
    "ANVIL_MIN_DISTILLATIONS", "REQUIRED_SURFACE",
    "ModuleReport", "ConformanceReport",
    "discover_pattern_modules", "load_module", "count_decisions",
    "check_distillation_shape", "check_anti_shape", "check_surface",
    "check_unique_names", "check_registry_descriptions",
    "run_conformance", "format_report",
]

ANVIL_MIN_DISTILLATIONS = 12

REQUIRED_SURFACE: Tuple[str, ...] = (
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "format_review",
)


@dataclass(frozen=True)
class ModuleReport:
    name: str
    distillation_count: int
    violations: Tuple[str, ...] = ()

    @property
    def ok(self) -> bool:
        return not self.violations and self.distillation_count >= ANVIL_MIN_DISTILLATIONS


@dataclass(frozen=True)
class ConformanceReport:
    modules: Tuple[ModuleReport, ...]
    unique_name_violations: Tuple[str, ...] = ()
    registry_violations: Tuple[str, ...] = ()

    @property
    def total_modules(self) -> int:
        return len(self.modules)

    @property
    def conformant_modules(self) -> int:
        return sum(1 for m in self.modules if m.ok)

    @property
    def ok(self) -> bool:
        return (
            not self.unique_name_violations
            and not self.registry_violations
            and all(m.ok for m in self.modules)
        )


def discover_pattern_modules(root: Path | str) -> List[str]:
    """Return the sorted stems of every ``*_patterns.py`` under ``root``."""
    root = Path(root)
    return sorted(p.stem for p in root.glob("*_patterns.py"))


def load_module(path: Path | str):
    """Load a single ``.py`` module by file path without the package __init__."""
    path = Path(path)
    spec = importlib.util.spec_from_file_location(path.stem, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[path.stem] = module
    spec.loader.exec_module(module)
    return module


def count_decisions(module) -> int:
    """Count executable ``_decision`` distillation functions on a module."""
    tree = ast.parse(Path(module.__file__).read_text())
    return sum(
        1 for node in ast.walk(tree)
        if isinstance(node, ast.FunctionDef) and node.name.endswith("_decision")
    )


def _decision_names(tree: ast.AST) -> List[str]:
    return [
        node.name for node in ast.walk(tree)
        if isinstance(node, ast.FunctionDef) and node.name.endswith("_decision")
    ]


def check_distillation_shape(module) -> List[str]:
    """Return shape violations: every ``_decision`` must return a dict with ``reason``."""
    tree = ast.parse(Path(module.__file__).read_text())
    violations: List[str] = []
    for node in ast.walk(tree):
        if not (isinstance(node, ast.FunctionDef) and node.name.endswith("_decision")):
            continue
        returns = [n for n in ast.walk(node) if isinstance(n, ast.Return)]
        if not returns:
            violations.append(f"{node.name}: no return statement")
            continue
        ret = returns[-1]
        if not isinstance(ret.value, ast.Dict):
            violations.append(f"{node.name}: return is not a dict literal")
            continue
        keys = [k.value for k in ret.value.keys if isinstance(k, ast.Constant)]
        if "reason" not in keys:
            violations.append(f"{node.name}: returned dict has no 'reason' key")
    return violations


def check_anti_shape(module) -> List[str]:
    """Return anti-pattern shape violations.

    The Anvil form (``_ANTI_DEFS``) requires each entry to carry both an
    ``affirm`` and a ``guard``. The legacy form (``_ANTI_CHECKS``) requires
    each entry to carry a detection predicate. A module with neither is
    flagged.
    """
    violations: List[str] = []
    anti_defs = getattr(module, "_ANTI_DEFS", None)
    if anti_defs is not None:
        for name, defs in anti_defs.items():
            if "affirm" not in defs or "guard" not in defs:
                violations.append(f"anti-pattern {name}: missing affirm or guard")
        return violations
    anti_checks = getattr(module, "_ANTI_CHECKS", None)
    if anti_checks is not None:
        for name, check in anti_checks.items():
            if not callable(check):
                violations.append(f"anti-pattern {name}: detection predicate not callable")
        return violations
    if not hasattr(module, "ANTI_PATTERNS"):
        violations.append("module: no ANTI_PATTERNS / _ANTI_DEFS / _ANTI_CHECKS")
    return violations


def check_surface(module) -> List[str]:
    """Return missing-surface violations for the required Anvil surface."""
    violations: List[str] = []
    for attr in REQUIRED_SURFACE:
        if not hasattr(module, attr):
            violations.append(f"module: missing required surface {attr}")
    # a review dataclass (name ends with 'Review') must exist
    review = [
        name for name in vars(module)
        if name.endswith("Review") and isinstance(vars(module)[name], type)
    ]
    if not review:
        violations.append("module: no review dataclass")
    return violations


def check_unique_names(modules: Dict[str, object]) -> List[str]:
    """Return duplicate ``_decision`` names across the whole pattern tree."""
    seen: Dict[str, str] = {}
    violations: List[str] = []
    for name, module in modules.items():
        tree = ast.parse(Path(module.__file__).read_text())
        for fn in _decision_names(tree):
            if fn in seen:
                violations.append(f"{fn}: defined in both {seen[fn]} and {name}")
            else:
                seen[fn] = name
    return violations


def check_registry_descriptions(registry_path: Path | str) -> List[str]:
    """Return registry description-cap violations."""
    registry_path = Path(registry_path)
    module = load_module(registry_path)
    max_desc = module._MAX_DESCRIPTION
    try:
        registry = module.default_registry()
    except Exception as exc:  # noqa: BLE001 - report, never crash the checker
        return [f"registry: could not load ({exc})"]
    violations: List[str] = []
    for cap in registry.all():
        if len(cap.description) > max_desc:
            violations.append(
                f"capability {cap.name}: description {len(cap.description)} > {max_desc}"
            )
    return violations


def run_conformance(root: Path | str, registry_path: Path | str | None = None) -> ConformanceReport:
    """Run the full Anvil conformance check over the pattern corpus."""
    root = Path(root)
    stems = discover_pattern_modules(root)
    modules: Dict[str, object] = {}
    reports: List[ModuleReport] = []
    for stem in stems:
        path = root / f"{stem}.py"
        try:
            module = load_module(path)
        except Exception as exc:  # noqa: BLE001 - record, never crash
            reports.append(ModuleReport(stem, 0, (f"module: failed to load ({exc})",)))
            continue
        modules[stem] = module
        tree = ast.parse(path.read_text())
        count = len(_decision_names(tree))
        violations = []
        if count < ANVIL_MIN_DISTILLATIONS:
            violations.append(
                f"distillation bar: {count} < {ANVIL_MIN_DISTILLATIONS}"
            )
        violations.extend(check_distillation_shape(module))
        violations.extend(check_anti_shape(module))
        violations.extend(check_surface(module))
        reports.append(ModuleReport(stem, count, tuple(violations)))
    unique = tuple(check_unique_names(modules))
    registry_violations: Tuple[str, ...] = ()
    if registry_path is not None:
        registry_violations = tuple(check_registry_descriptions(registry_path))
    return ConformanceReport(
        modules=tuple(reports),
        unique_name_violations=unique,
        registry_violations=registry_violations,
    )


def format_report(report: ConformanceReport) -> str:
    """Render a conformance report as text."""
    lines = [
        f"Anvil conformance: {report.conformant_modules}/{report.total_modules} modules at bar",
    ]
    if report.unique_name_violations:
        lines.append("name collisions:")
        lines.extend(f"  - {v}" for v in report.unique_name_violations)
    else:
        lines.append("name collisions: none")
    if report.registry_violations:
        lines.append("registry violations:")
        lines.extend(f"  - {v}" for v in report.registry_violations)
    else:
        lines.append("registry violations: none")
    below = [m for m in report.modules if not m.ok]
    if below:
        lines.append(f"below-bar modules: {len(below)}")
        for m in below[:10]:
            lines.append(f"  - {m.name}: {m.distillation_count} distillations")
        if len(below) > 10:
            lines.append(f"  ... and {len(below) - 10} more")
    else:
        lines.append("below-bar modules: none")
    return "\n".join(lines)
