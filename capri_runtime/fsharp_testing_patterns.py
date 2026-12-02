"""F# testing patterns core (S428).

Deterministic, stdlib-only model of ECC's `fsharp-testing` skill: F#
testing patterns with xUnit, FsUnit, Unquote, FsCheck property-based
testing, integration tests, and test organization. The adoptable
deterministic core is the **classification, idiom selection,
anti-pattern detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> testing area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (testing implementation details, mutable shared state,
  Thread.Sleep in async tests, asserting on sprintf output, ignoring
  CancellationToken, skipped property-based tests);
* ``FSharpTestingReview`` / ``review_fsharp_testing_code(code)`` -> a
  deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_UNIT", "AREA_ASSERTIONS", "AREA_PROPERTY", "AREA_MOCKING",
    "AREA_INTEGRATION", "AREA_ORGANIZATION", "PATTERN_AREAS", "IDIOMS",
    "ANTI_PATTERNS", "classify_pattern_area", "select_idiom",
    "detect_anti_pattern", "FSharpTestingReview", "review_fsharp_testing_code",
    "format_review",
]

AREA_UNIT = "unit_tests"
AREA_ASSERTIONS = "assertions"
AREA_PROPERTY = "property_based_testing"
AREA_MOCKING = "mocking"
AREA_INTEGRATION = "integration_tests"
AREA_ORGANIZATION = "test_organization"

PATTERN_AREAS: Dict[str, str] = {
    AREA_UNIT: "xUnit/FsUnit basic test structure",
    AREA_ASSERTIONS: "Unquote assertions with F# quotations",
    AREA_PROPERTY: "FsCheck property-based testing",
    AREA_MOCKING: "function stubs and NSubstitute for dependencies",
    AREA_INTEGRATION: "WebApplicationFactory/Testcontainers integration tests",
    AREA_ORGANIZATION: "unit/integration/property test layout",
}

IDIOMS: Dict[str, str] = {
    AREA_UNIT: "Write xUnit [<Fact>] tests with FsUnit assertions",
    AREA_ASSERTIONS: "Use Unquote test <@ expr @> for clear failure messages",
    AREA_PROPERTY: "Use FsCheck [<Property>] for functions with clear invariants",
    AREA_MOCKING: "Prefer function stubs; use NSubstitute for .NET interfaces",
    AREA_INTEGRATION: "Use WebApplicationFactory/Testcontainers for real infrastructure",
    AREA_ORGANIZATION: "Split unit, integration, and property tests into folders",
}


def _testing_implementation_details(code: str) -> bool:
    return bool(re.search(r"(?i)(private|internal)\s+(let|val|member)", code)) and bool(
        re.search(r"(?i)\[<Fact>\]|\[<Property>\]|test\s*<@", code)
    )


def _mutable_shared_state(code: str) -> bool:
    return bool(re.search(r"(?i)\bmutable\s+\w+", code)) and bool(
        re.search(r"(?i)\[<Fact>\]|\[<Property>\]", code)
    )


def _thread_sleep_async(code: str) -> bool:
    return bool(re.search(r"(?i)\bThread\.Sleep\s*\(", code)) and bool(
        re.search(r"(?i)task|async|do!|let!", code)
    )


def _asserting_sprintf(code: str) -> bool:
    return bool(re.search(r"(?i)sprintf", code)) and bool(
        re.search(r"(?i)should\s+equal|test\s*<@|assert", code)
    )


def _ignoring_cancellation(code: str) -> bool:
    return bool(re.search(r"(?i)\bTask\.Run\s*\(", code)) and bool(
        re.search(r"(?i)task|async|do!", code)
    ) and not bool(re.search(r"(?i)CancellationToken", code))


def _skipped_property_tests(code: str) -> bool:
    return bool(re.search(r"(?i)invariant|property", code)) and bool(
        re.search(r"(?i)//\s*(skip|todo|fixme)", code)
    )


ANTI_PATTERNS: Dict[str, str] = {
    "testing_implementation_details": "testing implementation details instead of behavior",
    "mutable_shared_state": "mutable shared test state across tests",
    "thread_sleep_in_async": "Thread.Sleep in async tests",
    "asserting_sprintf_output": "asserting on sprintf output instead of typed values",
    "ignoring_cancellation": "ignoring CancellationToken in async tests",
    "skipped_property_tests": "skipping property-based tests for functions with invariants",
}
_ANTI_CHECKS = {
    "testing_implementation_details": _testing_implementation_details,
    "mutable_shared_state": _mutable_shared_state,
    "thread_sleep_in_async": _thread_sleep_async,
    "asserting_sprintf_output": _asserting_sprintf,
    "ignoring_cancellation": _ignoring_cancellation,
    "skipped_property_tests": _skipped_property_tests,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower()
    signals = {
        AREA_UNIT: ("unit test", "xunit", "fsunit", "basic test"),
        AREA_ASSERTIONS: ("unquote", "assertion", "quotation", "test <@"),
        AREA_PROPERTY: ("property-based", "fscheck", "property", "arbitrary", "generator"),
        AREA_MOCKING: ("mock", "nsubstitute", "stub", "substitute", "dependency"),
        AREA_INTEGRATION: ("integration test", "webapplicationfactory", "testcontainers"),
        AREA_ORGANIZATION: ("test organization", "test layout", "test folder"),
    }
    for area in (AREA_UNIT, AREA_ASSERTIONS, AREA_PROPERTY, AREA_MOCKING, AREA_INTEGRATION, AREA_ORGANIZATION):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_UNIT


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_UNIT])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


@dataclass(frozen=True)
class FSharpTestingReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_fsharp_testing_code(code: str) -> FSharpTestingReview:
    area = classify_pattern_area(code)
    return FSharpTestingReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: FSharpTestingReview) -> str:
    lines = ["# F# Testing Pattern Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
