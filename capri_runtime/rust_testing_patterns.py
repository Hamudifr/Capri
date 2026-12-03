"""Rust Testing patterns core (S735).

Deterministic, stdlib-only model of ECC's `rust-testing` skill: Rust testing patterns including TDD workflow, unit tests, assertion macros, mocking with mockall, property-based testing, and coverage checks The adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented anti-patterns
  (impl_first, no_cfg_test, weak_assertions, no_mocking, example_only_tests, no_coverage_check);
* ``RustTestingReview`` / ``review_rust_testing_code(code)`` -> a deterministic review;
  ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
"AREA_TDD", "AREA_UNIT", "AREA_ASSERT", "AREA_MOCK", "AREA_PROP", "AREA_COV",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "RustTestingReview", "review_rust_testing_code", "format_review",
]

AREA_TDD = "tdd_workflow"
AREA_UNIT = "unit_tests"
AREA_ASSERT = "assertion_macros"
AREA_MOCK = "mocking_isolation"
AREA_PROP = "property_tests"
AREA_COV = "coverage_checks"

PATTERN_AREAS: Dict[str, str] = {
    AREA_TDD: 'TDD workflow: red-green-refactor with failing tests first',
    AREA_UNIT: 'Unit tests: module-level test organization with cfg(test)',
    AREA_ASSERT: 'Assertion macros: assert_eq, assert, and panic-based assertions',
    AREA_MOCK: 'Mocking isolation: mockall for trait mocks and unit isolation',
    AREA_PROP: 'Property tests: proptest for input validation over examples',
    AREA_COV: 'Coverage checks: cargo-llvm-cov with an 80 percent target',
}

IDIOMS: Dict[str, str] = {
    AREA_TDD: 'Write the failing test first and implement minimally to green',
    AREA_UNIT: 'Organize unit tests in cfg test modules next to the code',
    AREA_ASSERT: 'Use assert_eq and assert macros for clear failure messages',
    AREA_MOCK: 'Isolate the unit under test with mockall trait mocks',
    AREA_PROP: 'Add proptest property tests for input validation',
    AREA_COV: 'Check coverage with cargo-llvm-cov and target eighty percent',
}

ANTI_PATTERNS: Dict[str, str] = {
    'impl_first': 'Implementation before tests',
    'no_cfg_test': 'Tests outside cfg(test)',
    'weak_assertions': 'Weak or missing assertions',
    'no_mocking': 'Unit tests without isolation',
    'example_only_tests': 'Example-only tests without properties',
    'no_coverage_check': 'No coverage target enforced',
}

def _check_impl_first(code: str) -> bool:
    if not re.search(r"implementation\ written\ before\ any\ failing\ test", code, re.IGNORECASE):
        return False
    return not re.search(r"\bfailing\ test\ written\ before\ implementation\b", code, re.IGNORECASE)

def _check_no_cfg_test(code: str) -> bool:
    if not re.search(r"tests\ placed\ outside\ cfg\ test\ modules", code, re.IGNORECASE):
        return False
    return not re.search(r"\btests\ placed\ inside\ cfg\ test\ modules\b", code, re.IGNORECASE)

def _check_weak_assertions(code: str) -> bool:
    if not re.search(r"tests\ run\ without\ meaningful\ assertions", code, re.IGNORECASE):
        return False
    return not re.search(r"\btests\ run\ with\ meaningful\ assertions\b", code, re.IGNORECASE)

def _check_no_mocking(code: str) -> bool:
    if not re.search(r"unit\ tests\ run\ against\ real\ dependencies\ without\ mocking", code, re.IGNORECASE):
        return False
    return not re.search(r"\bunit\ tests\ run\ with\ mocked\ dependencies\ for\ isolation\b", code, re.IGNORECASE)

def _check_example_only_tests(code: str) -> bool:
    if not re.search(r"validation\ covered\ by\ example\ only\ tests\ without\ property\ tests", code, re.IGNORECASE):
        return False
    return not re.search(r"\bvalidation\ covered\ by\ property\ tests\ beyond\ examples\b", code, re.IGNORECASE)

def _check_no_coverage_check(code: str) -> bool:
    if not re.search(r"no\ coverage\ target\ enforced\ on\ the\ test\ suite", code, re.IGNORECASE):
        return False
    return not re.search(r"\bcoverage\ target\ enforced\ with\ llvm\ coverage\b", code, re.IGNORECASE)


_ANTI_CHECKS = {
    'impl_first': _check_impl_first,
    'no_cfg_test': _check_no_cfg_test,
    'weak_assertions': _check_weak_assertions,
    'no_mocking': _check_no_mocking,
    'example_only_tests': _check_example_only_tests,
    'no_coverage_check': _check_no_coverage_check
}

_CLASSIFY_SIGNALS = {
    AREA_TDD: ['tdd workflow', 'red green refactor', 'todo placeholder'],
    AREA_UNIT: ['unit tests', 'module tests', 'cfg test'],
    AREA_ASSERT: ['assertion macros', 'assert macros', 'assertion style'],
    AREA_MOCK: ['mocking isolation', 'mockall', 'mocked dependencies'],
    AREA_PROP: ['property tests', 'proptest', 'property based tests'],
    AREA_COV: ['coverage checks', 'llvm coverage', 'coverage target'],
}


def classify_pattern_area(concern: str) -> str:
    """Return the canonical area for a concern string."""
    c = concern.strip().lower()
    for area in (AREA_TDD, AREA_UNIT, AREA_ASSERT, AREA_MOCK, AREA_PROP, AREA_COV):
        for sig in _CLASSIFY_SIGNALS[area]:
            if sig in c:
                return area
    return AREA_TDD


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_TDD])


def detect_anti_pattern(code: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            hits.append(name)
    return sorted(hits)


@dataclass(frozen=True)
class RustTestingReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_rust_testing_code(code: str) -> RustTestingReview:
    area = classify_pattern_area(code)
    return RustTestingReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: RustTestingReview) -> str:
    lines = ["# Rust Testing Review", ""]
    lines.append(f"area: {review.area}")
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    else:
        lines.append("anti-patterns: none")
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
