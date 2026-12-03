"""Module Regression patterns core (S706).

Deterministic, stdlib-only model of ECC's `module-regression` skill: Tracking cross-module dependencies and regressions through a ledger, dependency scanning, and executable acceptance commands The adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented anti-patterns
  (ledger_for_small_repos, manual_deps, model_review_only, static_ledger, no_blast_radius, no_evidence);
* ``ModuleRegressionReview`` / ``review_module_regression_code(code)`` -> a deterministic review;
  ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
"AREA_LEDGER", "AREA_SCAN", "AREA_ACCEPTANCE", "AREA_SCOPE", "AREA_EVIDENCE", "AREA_EVOLUTION",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "ModuleRegressionReview", "review_module_regression_code", "format_review",
]

AREA_LEDGER = "regression_ledger"
AREA_SCAN = "dependency_scanning"
AREA_ACCEPTANCE = "acceptance_commands"
AREA_SCOPE = "scope_analysis"
AREA_EVIDENCE = "evidence_tracking"
AREA_EVOLUTION = "ledger_evolution"

PATTERN_AREAS: Dict[str, str] = {
    AREA_LEDGER: 'Regression ledger: tracking module dependencies and regression scope',
    AREA_SCAN: 'Dependency scanning: automated dependency graph construction',
    AREA_ACCEPTANCE: 'Acceptance commands: executable acceptance-command exit codes',
    AREA_SCOPE: 'Scope analysis: blast-radius and cross-module impact analysis',
    AREA_EVIDENCE: 'Evidence tracking: regression evidence and verification records',
    AREA_EVOLUTION: 'Ledger evolution: updating the ledger as dependencies change',
}

IDIOMS: Dict[str, str] = {
    AREA_LEDGER: 'Maintain a regression ledger for module dependencies',
    AREA_SCAN: 'Scan dependencies automatically rather than manually',
    AREA_ACCEPTANCE: 'Use executable acceptance commands for verification',
    AREA_SCOPE: 'Analyze blast radius and cross-module impact',
    AREA_EVIDENCE: 'Track regression evidence and verification records',
    AREA_EVOLUTION: 'Update the ledger as dependencies evolve',
}

ANTI_PATTERNS: Dict[str, str] = {
    'ledger_for_small_repos': 'Ledger for repos with no cross-module dependencies',
    'manual_deps': 'Guessing dependencies manually',
    'model_review_only': 'Replacing exit codes with model review',
    'static_ledger': 'Treating one scan as permanent truth',
    'no_blast_radius': 'Missing blast-radius analysis',
    'no_evidence': 'Missing regression evidence',
}

def _check_ledger_for_small_repos(code: str) -> bool:
    if not re.search(r"regression\ ledger\ created\ for\ a\ small\ repository\ with\ no\ cross-module\ dependencies", code, re.IGNORECASE):
        return False
    return not re.search(r"\bledger\ created\ only\ when\ cross-module\ dependencies\ exist\b", code, re.IGNORECASE)

def _check_manual_deps(code: str) -> bool:
    if not re.search(r"dependencies\ guessed\ manually\ instead\ of\ scanned", code, re.IGNORECASE):
        return False
    return not re.search(r"\bdependencies\ scanned\ automatically\ rather\ than\ guessed\b", code, re.IGNORECASE)

def _check_model_review_only(code: str) -> bool:
    if not re.search(r"executable\ acceptance-command\ exit\ codes\ replaced\ with\ model\ review", code, re.IGNORECASE):
        return False
    return not re.search(r"\bexecutable\ acceptance\ commands\ used\ for\ verification\b", code, re.IGNORECASE)

def _check_static_ledger(code: str) -> bool:
    if not re.search(r"a\ single\ dependency\ scan\ treated\ as\ permanent\ truth", code, re.IGNORECASE):
        return False
    return not re.search(r"\bledger\ updated\ as\ dependencies\ change\ over\ time\b", code, re.IGNORECASE)

def _check_no_blast_radius(code: str) -> bool:
    if not re.search(r"changes\ deployed\ without\ blast-radius\ analysis", code, re.IGNORECASE):
        return False
    return not re.search(r"\bblast-radius\ and\ cross-module\ impact\ analyzed\ before\ changes\b", code, re.IGNORECASE)

def _check_no_evidence(code: str) -> bool:
    if not re.search(r"regressions\ tracked\ without\ evidence\ or\ verification\ records", code, re.IGNORECASE):
        return False
    return not re.search(r"\bregressions\ tracked\ with\ evidence\ and\ verification\ records\b", code, re.IGNORECASE)


_ANTI_CHECKS = {
    'ledger_for_small_repos': _check_ledger_for_small_repos,
    'manual_deps': _check_manual_deps,
    'model_review_only': _check_model_review_only,
    'static_ledger': _check_static_ledger,
    'no_blast_radius': _check_no_blast_radius,
    'no_evidence': _check_no_evidence
}

_CLASSIFY_SIGNALS = {
    AREA_LEDGER: ['regression ledger', 'module dependencies', 'regression scope'],
    AREA_SCAN: ['dependency scanning', 'dependency graph', 'automated scanning'],
    AREA_ACCEPTANCE: ['acceptance commands', 'exit codes', 'executable verification'],
    AREA_SCOPE: ['scope analysis', 'blast radius', 'cross-module impact'],
    AREA_EVIDENCE: ['evidence tracking', 'verification records', 'regression evidence'],
    AREA_EVOLUTION: ['ledger evolution', 'updating the ledger', 'dependencies change'],
}


def classify_pattern_area(concern: str) -> str:
    """Return the canonical area for a concern string."""
    c = concern.strip().lower()
    for area in (AREA_LEDGER, AREA_SCAN, AREA_ACCEPTANCE, AREA_SCOPE, AREA_EVIDENCE, AREA_EVOLUTION):
        for sig in _CLASSIFY_SIGNALS[area]:
            if sig in c:
                return area
    return AREA_LEDGER


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_LEDGER])


def detect_anti_pattern(code: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            hits.append(name)
    return sorted(hits)


@dataclass(frozen=True)
class ModuleRegressionReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_module_regression_code(code: str) -> ModuleRegressionReview:
    area = classify_pattern_area(code)
    return ModuleRegressionReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: ModuleRegressionReview) -> str:
    lines = ["# Module Regression Review", ""]
    lines.append(f"area: {review.area}")
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    else:
        lines.append("anti-patterns: none")
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
