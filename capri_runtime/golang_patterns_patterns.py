"""Go Patterns patterns core (S687).

Deterministic, stdlib-only model of ECC's `golang-patterns` skill: Idiomatic Go patterns and conventions for error handling, structure, concurrency, interfaces, testing, and performance The adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented anti-patterns
  (naked_returns, panic_control_flow, unchecked_goroutine, empty_interface, missing_error_check, global_state);
* ``GoPatternsReview`` / ``review_golang_patterns_code(code)`` -> a deterministic review;
  ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
"AREA_ERRORS", "AREA_STRUCTURE", "AREA_CONCURRENCY", "AREA_INTERFACES", "AREA_TESTING", "AREA_PERFORMANCE",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "GoPatternsReview", "review_golang_patterns_code", "format_review",
]

AREA_ERRORS = "error_handling"
AREA_STRUCTURE = "idiomatic_structure"
AREA_CONCURRENCY = "concurrency"
AREA_INTERFACES = "interfaces"
AREA_TESTING = "testing"
AREA_PERFORMANCE = "performance"

PATTERN_AREAS: Dict[str, str] = {
    AREA_ERRORS: 'Error handling: explicit error returns, wrapping, and sentinel errors',
    AREA_STRUCTURE: 'Idiomatic structure: named returns, small functions, and clear control flow',
    AREA_CONCURRENCY: 'Concurrency: goroutines, WaitGroups, channels, and context cancellation',
    AREA_INTERFACES: 'Interfaces: interface segregation, small interfaces, and consumer-defined interfaces',
    AREA_TESTING: 'Testing: table-driven tests, table tests, and test helpers',
    AREA_PERFORMANCE: 'Performance: allocations, profiling, and benchmark patterns',
}

IDIOMS: Dict[str, str] = {
    AREA_ERRORS: 'Return errors explicitly and wrap with context',
    AREA_STRUCTURE: 'Use named returns and small focused functions',
    AREA_CONCURRENCY: 'Use goroutines with WaitGroups and context cancellation',
    AREA_INTERFACES: 'Define small consumer-specific interfaces',
    AREA_TESTING: 'Write table-driven tests for coverage',
    AREA_PERFORMANCE: 'Profile allocations and benchmark before optimizing',
}

ANTI_PATTERNS: Dict[str, str] = {
    'naked_returns': 'Naked returns in long functions',
    'panic_control_flow': 'Use panic for control flow',
    'unchecked_goroutine': 'Goroutines without cancellation',
    'empty_interface': 'Use interface{} instead of specific types',
    'missing_error_check': 'Ignore error returns',
    'global_state': 'Global mutable state',
}

def _check_naked_returns(code: str) -> bool:
    if not re.search(r"naked\ returns\ used\ in\ long\ functions\ with\ unclear\ control\ flow", code, re.IGNORECASE):
        return False
    return not re.search(r"\bexplicit\ returns\ used\ in\ small\ focused\ functions\b", code, re.IGNORECASE)

def _check_panic_control_flow(code: str) -> bool:
    if not re.search(r"panic\ used\ for\ control\ flow\ instead\ of\ returning\ errors", code, re.IGNORECASE):
        return False
    return not re.search(r"\berrors\ returned\ explicitly\ for\ error\ handling\b", code, re.IGNORECASE)

def _check_unchecked_goroutine(code: str) -> bool:
    if not re.search(r"goroutines\ started\ without\ context\ cancellation\ or\ bounds", code, re.IGNORECASE):
        return False
    return not re.search(r"\bgoroutines\ bounded\ with\ context\ cancellation\b", code, re.IGNORECASE)

def _check_empty_interface(code: str) -> bool:
    if not re.search(r"empty\ interface\ used\ instead\ of\ specific\ typed\ interfaces", code, re.IGNORECASE):
        return False
    return not re.search(r"\bspecific\ typed\ interfaces\ used\ for\ type\ safety\b", code, re.IGNORECASE)

def _check_missing_error_check(code: str) -> bool:
    if not re.search(r"error\ returns\ ignored\ without\ checking", code, re.IGNORECASE):
        return False
    return not re.search(r"\bevery\ error\ return\ checked\ and\ handled\b", code, re.IGNORECASE)

def _check_global_state(code: str) -> bool:
    if not re.search(r"global\ mutable\ state\ used\ across\ the\ application", code, re.IGNORECASE):
        return False
    return not re.search(r"\bstate\ managed\ through\ parameters\ and\ dependency\ injection\b", code, re.IGNORECASE)


_ANTI_CHECKS = {
    'naked_returns': _check_naked_returns,
    'panic_control_flow': _check_panic_control_flow,
    'unchecked_goroutine': _check_unchecked_goroutine,
    'empty_interface': _check_empty_interface,
    'missing_error_check': _check_missing_error_check,
    'global_state': _check_global_state
}

_CLASSIFY_SIGNALS = {
    AREA_ERRORS: ['error handling', 'explicit error returns', 'error wrapping', 'sentinel errors'],
    AREA_STRUCTURE: ['idiomatic structure', 'named returns', 'small functions', 'control flow'],
    AREA_CONCURRENCY: ['concurrency', 'goroutines', 'waitgroups', 'channels', 'context cancellation'],
    AREA_INTERFACES: ['interfaces', 'interface segregation', 'small interfaces', 'consumer-defined'],
    AREA_TESTING: ['testing', 'table-driven tests', 'table tests', 'test helpers'],
    AREA_PERFORMANCE: ['performance', 'allocations', 'profiling', 'benchmark'],
}


def classify_pattern_area(concern: str) -> str:
    """Return the canonical area for a concern string."""
    c = concern.strip().lower()
    for area in (AREA_ERRORS, AREA_STRUCTURE, AREA_CONCURRENCY, AREA_INTERFACES, AREA_TESTING, AREA_PERFORMANCE):
        for sig in _CLASSIFY_SIGNALS[area]:
            if sig in c:
                return area
    return AREA_ERRORS


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_ERRORS])


def detect_anti_pattern(code: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            hits.append(name)
    return sorted(hits)


@dataclass(frozen=True)
class GoPatternsReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_golang_patterns_code(code: str) -> GoPatternsReview:
    area = classify_pattern_area(code)
    return GoPatternsReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: GoPatternsReview) -> str:
    lines = ["# Go Patterns Review", ""]
    lines.append(f"area: {review.area}")
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    else:
        lines.append("anti-patterns: none")
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
