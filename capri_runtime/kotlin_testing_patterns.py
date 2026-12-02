"""Kotlin testing patterns core (S420).

Deterministic, stdlib-only model of ECC's `kotlin-testing` skill: Kotlin
testing patterns with Kotest, MockK, coroutine testing, property-based
testing, and Kover coverage, following TDD methodology. The skill ships
Kotlin examples; the adoptable deterministic core is the
**classification, idiom selection, anti-pattern detection, and review**
machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> the pattern
  area a concern or code snippet belongs to;
* ``IDIOMS`` / ``select_idiom(area)`` -> the recommended technique for an
  area;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> detect documented
  anti-patterns (mixing testing frameworks, mocking data classes,
  Thread.sleep in coroutine tests, skipping the RED phase, testing
  private functions, ignoring flaky tests);
* ``KotlinTestingReview`` / ``review_kotlin_testing_code(code)`` -> a
  deterministic review combining area classification, detected
  anti-patterns, and idiom recommendations;
* ``format_review(review)`` -> render the review report.

The Kotest/MockK runtime is external; classification and detection are
fully deterministic and testable.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_TDD", "AREA_SPECS", "AREA_MOCKK", "AREA_COROUTINE_TEST",
    "AREA_PROPERTY", "AREA_DATA_DRIVEN", "AREA_COVERAGE", "AREA_KTOR_TEST",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "KotlinTestingReview", "review_kotlin_testing_code", "format_review",
]

AREA_TDD = "tdd_workflow"
AREA_SPECS = "kotest_specs"
AREA_MOCKK = "mockk"
AREA_COROUTINE_TEST = "coroutine_testing"
AREA_PROPERTY = "property_based_testing"
AREA_DATA_DRIVEN = "data_driven_testing"
AREA_COVERAGE = "coverage_kover"
AREA_KTOR_TEST = "ktor_testing"

PATTERN_AREAS: Dict[str, str] = {
    AREA_TDD: "RED-GREEN-REFACTOR cycle, TDD workflow",
    AREA_SPECS: "Kotest spec styles: StringSpec, FunSpec, BehaviorSpec, DescribeSpec",
    AREA_MOCKK: "MockK mocking, coEvery/coVerify, argument capture, spy",
    AREA_COROUTINE_TEST: "runTest, TestDispatcher, Flow testing, advanceTimeBy",
    AREA_PROPERTY: "property-based testing, forAll, checkAll, Arb generators",
    AREA_DATA_DRIVEN: "withData, data-driven test tables",
    AREA_COVERAGE: "Kover coverage configuration and thresholds",
    AREA_KTOR_TEST: "Ktor testApplication integration testing",
}

IDIOMS: Dict[str, str] = {
    AREA_TDD: "Follow the RED-GREEN-REFACTOR cycle, writing a failing test first",
    AREA_SPECS: "Choose a Kotest spec style matching the test scope and use it consistently",
    AREA_MOCKK: "Isolate the unit under test with MockK, using coEvery/coVerify for suspend functions",
    AREA_COROUTINE_TEST: "Test coroutines with runTest and TestDispatcher, advancing time instead of sleeping",
    AREA_PROPERTY: "Use property-based testing with forAll/checkAll and Arb generators for pure functions",
    AREA_DATA_DRIVEN: "Drive tests with withData tables for repeated inputs and expected outputs",
    AREA_COVERAGE: "Configure Kover with coverage thresholds and verify with koverVerify",
    AREA_KTOR_TEST: "Test Ktor routes with testApplication and an HTTP client",
}


def _mixing_frameworks(code: str) -> bool:
    # Using both MockK and Mockito (or JUnit + Mockito) = mixing frameworks.
    return bool(re.search(r"\bmockk\b", code, re.IGNORECASE)) and bool(
        re.search(r"\bmockito\b", code, re.IGNORECASE)
    )


def _mocking_data_classes(code: str) -> bool:
    # Mock a type that is itself declared as a data class (use real instances).
    declared = {m.group(1) for m in re.finditer(r"\bdata\s+class\s+(\w+)", code)}
    if not declared:
        return False
    for m in re.finditer(r"\bmockk\s*<\s*([A-Za-z_]\w*)\s*>", code, re.IGNORECASE):
        if m.group(1) in declared:
            return True
    return False


def _thread_sleep_in_coroutine_tests(code: str) -> bool:
    return bool(re.search(r"Thread\.sleep\s*\(", code)) and bool(
        re.search(r"runTest|TestDispatcher|coroutine|suspend", code, re.IGNORECASE)
    )


def _skipping_red_phase(code: str) -> bool:
    return bool(re.search(r"TODO\s*\(\s*[\"']not implemented", code, re.IGNORECASE)) and bool(
        re.search(r"test\s*\(|shouldThrow|shouldBe", code)
    ) and not bool(re.search(r"RED|failing test|verify.*FAIL", code, re.IGNORECASE))


def _testing_private_functions(code: str) -> bool:
    # A private member declared alongside test calls.
    return bool(re.search(r"private\s+(fun|val|var)\s+\w+\s*[({=]", code)) and bool(
        re.search(r"test\s*\(|shouldBe|shouldThrow", code)
    )


def _ignoring_flaky_tests(code: str) -> bool:
    return bool(re.search(r"@Ignore|ignore\s*\(\s*\)|@Disabled", code)) and bool(
        re.search(r"test\s*\(|shouldBe|shouldThrow", code)
    )


ANTI_PATTERNS: Dict[str, str] = {
    "mixing_frameworks": "mixing testing frameworks instead of committing to Kotest",
    "mocking_data_classes": "mocking data classes instead of using real instances",
    "thread_sleep_in_coroutine_tests": "using Thread.sleep() in coroutine tests instead of advanceTimeBy",
    "skipping_red_phase": "skipping the RED phase of TDD",
    "testing_private_functions": "testing private functions directly",
    "ignoring_flaky_tests": "ignoring flaky tests instead of fixing them",
}
_ANTI_CHECKS = {
    "mixing_frameworks": _mixing_frameworks,
    "mocking_data_classes": _mocking_data_classes,
    "thread_sleep_in_coroutine_tests": _thread_sleep_in_coroutine_tests,
    "skipping_red_phase": _skipping_red_phase,
    "testing_private_functions": _testing_private_functions,
    "ignoring_flaky_tests": _ignoring_flaky_tests,
}


def classify_pattern_area(concern: str) -> str:
    """Classify a concern or code snippet into a Kotlin testing area.

    Matches keyword signals; defaults to kotest_specs for unrecognized
    input.
    """
    c = concern.strip().lower()
    signals = {
        AREA_TDD: ("tdd", "red-green-refactor", "red phase", "green phase", "tdd workflow"),
        AREA_SPECS: ("kotest spec", "stringspec", "funspec", "behaviorspec", "describespec", "spec style"),
        AREA_MOCKK: ("mockk", "mocking", "coevery", "coverify", "argument capture", "spyk"),
        AREA_COROUTINE_TEST: ("coroutine testing", "runtest", "testdispatcher", "flow testing", "advancetimeby"),
        AREA_PROPERTY: ("property-based", "property testing", "forall", "checkall", "arb generator"),
        AREA_DATA_DRIVEN: ("data-driven", "withdata", "data driven", "test table"),
        AREA_COVERAGE: ("coverage", "kover", "koververify", "coverage threshold", "koverhtmlreport"),
        AREA_KTOR_TEST: ("ktor testing", "testapplication", "ktor test", "integration test"),
    }
    for area in (AREA_TDD, AREA_SPECS, AREA_MOCKK, AREA_COROUTINE_TEST,
                 AREA_PROPERTY, AREA_DATA_DRIVEN, AREA_COVERAGE, AREA_KTOR_TEST):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_SPECS


def select_idiom(area: str) -> str:
    """Return the recommended technique for a pattern area."""
    return IDIOMS.get(area, IDIOMS[AREA_SPECS])


def detect_anti_pattern(code: str) -> List[str]:
    """Detect documented Kotlin testing anti-patterns in code text."""
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


@dataclass(frozen=True)
class KotlinTestingReview:
    """A deterministic Kotlin testing code review."""

    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_kotlin_testing_code(code: str) -> KotlinTestingReview:
    """Review Kotlin testing code: classify the area, detect
    anti-patterns, recommend a technique."""
    area = classify_pattern_area(code)
    return KotlinTestingReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: KotlinTestingReview) -> str:
    """Render the Kotlin testing code review report."""
    lines = ["# Kotlin Testing Pattern Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    if review.anti_patterns:
        lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}")
    else:
        lines.append("- anti-patterns: none")
    return "\n".join(lines) + "\n"
