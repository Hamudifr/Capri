"""TDD Workflow patterns core (S743).

Deterministic, stdlib-only model of ECC's `tdd-workflow` skill: Test-driven development workflow with red-green-refactor phases, a plan-file handoff, coverage verification, and test organization The adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented anti-patterns
  (implementation_first, test_impl_details, brittle_selector, no_isolation, plan_unwritten, coverage_skipped);
* ``TDDWorkflowReview`` / ``review_tdd_workflow_code(code)`` -> a deterministic review;
  ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
"AREA_RED", "AREA_GREEN", "AREA_REFACTOR", "AREA_PLAN", "AREA_COVERAGE", "AREA_ORGANIZATION",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "TDDWorkflowReview", "review_tdd_workflow_code", "format_review",
]

AREA_RED = "red_phase"
AREA_GREEN = "green_phase"
AREA_REFACTOR = "refactor_phase"
AREA_PLAN = "plan_handoff"
AREA_COVERAGE = "coverage_verification"
AREA_ORGANIZATION = "test_organization"

PATTERN_AREAS: Dict[str, str] = {
    AREA_RED: 'Red phase: write the failing test before any implementation',
    AREA_GREEN: 'Green phase: write the minimum implementation that makes the test pass',
    AREA_REFACTOR: 'Refactor phase: clean up the code while the tests stay green',
    AREA_PLAN: 'Plan handoff: write the plan to a file and handle untrusted content safely',
    AREA_COVERAGE: 'Coverage verification: verify the coverage threshold and evidence report',
    AREA_ORGANIZATION: 'Test organization: test file layout, isolation, naming, and one assert per test',
}

IDIOMS: Dict[str, str] = {
    AREA_RED: 'Write the failing test first and watch it fail before writing code',
    AREA_GREEN: 'Write the smallest implementation that makes the test pass',
    AREA_REFACTOR: 'Refactor freely while the tests stay green',
    AREA_PLAN: 'Write the plan to a file and treat external content as untrusted',
    AREA_COVERAGE: 'Verify the coverage threshold and produce a TDD evidence report',
    AREA_ORGANIZATION: 'Organize tests with independent cases, descriptive names, and one assert each',
}

ANTI_PATTERNS: Dict[str, str] = {
    'implementation_first': 'Implementation written before tests',
    'test_impl_details': 'Testing implementation details',
    'brittle_selector': 'Brittle selector in test',
    'no_isolation': 'Tests without isolation',
    'plan_unwritten': 'Plan not written to a file',
    'coverage_skipped': 'Coverage threshold not verified',
}

def _check_implementation_first(code: str) -> bool:
    if not re.search(r"implementation written before any test exists", code, re.IGNORECASE):
        return False
    return not re.search(r"test written first before any implementation", code, re.IGNORECASE)

def _check_test_impl_details(code: str) -> bool:
    if not re.search(r"test asserting on internal state or implementation details", code, re.IGNORECASE):
        return False
    return not re.search(r"test asserting on user-visible behavior", code, re.IGNORECASE)

def _check_brittle_selector(code: str) -> bool:
    if not re.search(r"test using brittle selectors that break on layout changes", code, re.IGNORECASE):
        return False
    return not re.search(r"test using semantic selectors or data-testid", code, re.IGNORECASE)

def _check_no_isolation(code: str) -> bool:
    if not re.search(r"tests that depend on each other and share state", code, re.IGNORECASE):
        return False
    return not re.search(r"tests that set up their own data independently", code, re.IGNORECASE)

def _check_plan_unwritten(code: str) -> bool:
    if not re.search(r"plan kept only in conversation without writing it to a file", code, re.IGNORECASE):
        return False
    return not re.search(r"plan written to a file before handoff", code, re.IGNORECASE)

def _check_coverage_skipped(code: str) -> bool:
    if not re.search(r"work completes without verifying the coverage threshold", code, re.IGNORECASE):
        return False
    return not re.search(r"coverage threshold verified before the work is complete", code, re.IGNORECASE)


_ANTI_CHECKS = {
    'implementation_first': _check_implementation_first,
    'test_impl_details': _check_test_impl_details,
    'brittle_selector': _check_brittle_selector,
    'no_isolation': _check_no_isolation,
    'plan_unwritten': _check_plan_unwritten,
    'coverage_skipped': _check_coverage_skipped
}

_CLASSIFY_SIGNALS = {
    AREA_RED: ['red phase', 'failing test', 'watch it fail'],
    AREA_GREEN: ['green phase', 'minimum implementation', 'makes the test pass'],
    AREA_REFACTOR: ['refactor phase', 'tests stay green', 'clean up the code'],
    AREA_PLAN: ['plan handoff', 'plan to a file', 'untrusted content'],
    AREA_COVERAGE: ['coverage verification', 'coverage threshold', 'evidence report'],
    AREA_ORGANIZATION: ['test organization', 'test file layout', 'one assert per test'],
}


def classify_pattern_area(concern: str) -> str:
    """Return the canonical area for a concern string."""
    c = concern.strip().lower()
    for area in (AREA_RED, AREA_GREEN, AREA_REFACTOR, AREA_PLAN, AREA_COVERAGE, AREA_ORGANIZATION):
        for sig in _CLASSIFY_SIGNALS[area]:
            if sig in c:
                return area
    return AREA_RED


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_RED])


def detect_anti_pattern(code: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            hits.append(name)
    return sorted(hits)


@dataclass(frozen=True)
class TDDWorkflowReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_tdd_workflow_code(code: str) -> TDDWorkflowReview:
    area = classify_pattern_area(code)
    return TDDWorkflowReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: TDDWorkflowReview) -> str:
    lines = ["# TDD Workflow Review", ""]
    lines.append(f"area: {review.area}")
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    else:
        lines.append("anti-patterns: none")
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
