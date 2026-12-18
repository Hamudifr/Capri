"""C# testing patterns core (S427).

Deterministic, stdlib-only model of ECC's `csharp-testing` skill: C# and
.NET testing patterns with xUnit, FluentAssertions, mocking, integration
tests, and test organization. The adoptable deterministic core is the
**classification, idiom selection, anti-pattern detection, and review**
machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> testing area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (testing implementation details, shared mutable state,
  Thread.Sleep in async tests, ignoring CancellationToken, over-mocking,
  brittle assertions);
* ``CSharpTestingReview`` / ``review_csharp_testing_code(code)`` -> a
  deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_AAA", "AREA_PARAMETERIZED", "AREA_MOCKING", "AREA_INTEGRATION",
    "AREA_BUILDERS", "AREA_ORGANIZATION", "PATTERN_AREAS", "IDIOMS",
    "ANTI_PATTERNS", "classify_pattern_area", "select_idiom",
    "detect_anti_pattern", "CSharpTestingReview", "review_csharp_testing_code",
    "format_review",
"csharp_testing_patterns_arrange_act_assert_decision", "csharp_testing_patterns_parameterized_tests_decision", "csharp_testing_patterns_mocking_decision", "csharp_testing_patterns_integration_tests_decision", "csharp_testing_patterns_test_data_builders_decision", "csharp_testing_patterns_test_organization_decision", "csharp_testing_patterns_anti_testing_implementation_details_decision", "csharp_testing_patterns_anti_shared_mutable_state_decision", "csharp_testing_patterns_anti_thread_sleep_in_async_decision", "csharp_testing_patterns_anti_ignoring_cancellation_decision", "csharp_testing_patterns_anti_over_mocking_decision", "csharp_testing_patterns_anti_brittle_assertions_decision", ]

AREA_AAA = "arrange_act_assert"
AREA_PARAMETERIZED = "parameterized_tests"
AREA_MOCKING = "mocking"
AREA_INTEGRATION = "integration_tests"
AREA_BUILDERS = "test_data_builders"
AREA_ORGANIZATION = "test_organization"

PATTERN_AREAS: Dict[str, str] = {
    AREA_AAA: "Arrange-Act-Assert unit test structure",
    AREA_PARAMETERIZED: "Theory/InlineData parameterized tests",
    AREA_MOCKING: "NSubstitute/Moq mocking of dependencies",
    AREA_INTEGRATION: "WebApplicationFactory/Testcontainers integration tests",
    AREA_BUILDERS: "fluent test data builders",
    AREA_ORGANIZATION: "unit/integration test project layout",
}

IDIOMS: Dict[str, str] = {
    AREA_AAA: "Structure tests as Arrange-Act-Assert with readable assertions",
    AREA_PARAMETERIZED: "Use Theory/InlineData for parameterized coverage",
    AREA_MOCKING: "Mock dependencies with NSubstitute and verify received calls",
    AREA_INTEGRATION: "Use WebApplicationFactory/Testcontainers for real infrastructure",
    AREA_BUILDERS: "Build test data with fluent builders for readability",
    AREA_ORGANIZATION: "Split unit and integration tests into separate projects",
}


def _testing_implementation_details(code: str) -> bool:
    return bool(re.search(r"(?i)(private|internal)\s+\w+\s+\w+\s*=", code)) and bool(
        re.search(r"(?i)\.Should\.|\[Fact\]|\[Theory\]", code)
    )


def _shared_mutable_state(code: str) -> bool:
    return bool(re.search(r"(?i)\bstatic\s+(readonly\s+)?(List|Dictionary|Concurrent|HashSet)", code)) and bool(
        re.search(r"(?i)\[Fact\]|\[Theory\]", code)
    )


def _thread_sleep_async(code: str) -> bool:
    return bool(re.search(r"(?i)\bThread\.Sleep\s*\(", code)) and bool(
        re.search(r"(?i)async|Task|await", code)
    )


def _ignoring_cancellation(code: str) -> bool:
    return bool(re.search(r"(?i)\bTask\.Run\s*\(", code)) and bool(
        re.search(r"(?i)async|await", code)
    ) and not bool(re.search(r"(?i)CancellationToken", code))


def _over_mocking(code: str) -> bool:
    return bool(re.search(r"(?i)Substitute\.For|Mock\.Create|Moq", code)) and bool(
        re.search(r"(?i)\b(int|string|bool|decimal|DateTime)\b", code)
    ) and bool(re.search(r"(?i)should", code))


def _brittle_assertions(code: str) -> bool:
    return bool(re.search(r"(?i)Should\s*(\(\s*\))?\s*\.\s*Be\s*\(\s*[\"']", code)) and bool(
        re.search(r"(?i)(message|log|output|error)", code)
    )


ANTI_PATTERNS: Dict[str, str] = {
    "testing_implementation_details": "testing implementation details instead of behavior",
    "shared_mutable_state": "shared mutable test state across tests",
    "thread_sleep_in_async": "Thread.Sleep in async tests",
    "ignoring_cancellation": "ignoring CancellationToken in async tests",
    "over_mocking": "over-mocking simple value objects",
    "brittle_assertions": "brittle assertions on message/log strings",
}
_ANTI_CHECKS = {
    "testing_implementation_details": _testing_implementation_details,
    "shared_mutable_state": _shared_mutable_state,
    "thread_sleep_in_async": _thread_sleep_async,
    "ignoring_cancellation": _ignoring_cancellation,
    "over_mocking": _over_mocking,
    "brittle_assertions": _brittle_assertions,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower()
    signals = {
        AREA_AAA: ("arrange", "assert", "aaa", "unit test structure", "arrange-act-assert"),
        AREA_PARAMETERIZED: ("theory", "inlinedata", "memberdata", "parameterized"),
        AREA_MOCKING: ("mock", "nsubstitute", "moq", "substitute", "mocking"),
        AREA_INTEGRATION: ("integration test", "webapplicationfactory", "testcontainers", "webhost"),
        AREA_BUILDERS: ("test data builder", "builder", "fluent builder"),
        AREA_ORGANIZATION: ("test organization", "test project", "test layout", "unit/integration"),
    }
    for area in (AREA_AAA, AREA_PARAMETERIZED, AREA_MOCKING, AREA_INTEGRATION, AREA_BUILDERS, AREA_ORGANIZATION):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_AAA


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_AAA])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


def csharp_testing_patterns_arrange_act_assert_decision(ok: bool) -> dict:
    """Decide the arrange_act_assert decision.

    Grounded in the csharp_testing_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"arrange_act_assert": bool, "reason": str}``.
    """
    if ok:
        return {"arrange_act_assert": True, "reason": "Structure tests as Arrange-Act-Assert with readable assertions"}
    return {"arrange_act_assert": False, "reason": "the arrange_act_assert idiom is not satisfied"}
def csharp_testing_patterns_parameterized_tests_decision(ok: bool) -> dict:
    """Decide the parameterized_tests decision.

    Grounded in the csharp_testing_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"parameterized_tests": bool, "reason": str}``.
    """
    if ok:
        return {"parameterized_tests": True, "reason": "Use Theory/InlineData for parameterized coverage"}
    return {"parameterized_tests": False, "reason": "the parameterized_tests idiom is not satisfied"}
def csharp_testing_patterns_mocking_decision(ok: bool) -> dict:
    """Decide the mocking decision.

    Grounded in the csharp_testing_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"mocking": bool, "reason": str}``.
    """
    if ok:
        return {"mocking": True, "reason": "Mock dependencies with NSubstitute and verify received calls"}
    return {"mocking": False, "reason": "the mocking idiom is not satisfied"}
def csharp_testing_patterns_integration_tests_decision(ok: bool) -> dict:
    """Decide the integration_tests decision.

    Grounded in the csharp_testing_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"integration_tests": bool, "reason": str}``.
    """
    if ok:
        return {"integration_tests": True, "reason": "Use WebApplicationFactory/Testcontainers for real infrastructure"}
    return {"integration_tests": False, "reason": "the integration_tests idiom is not satisfied"}
def csharp_testing_patterns_test_data_builders_decision(ok: bool) -> dict:
    """Decide the test_data_builders decision.

    Grounded in the csharp_testing_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"test_data_builders": bool, "reason": str}``.
    """
    if ok:
        return {"test_data_builders": True, "reason": "Build test data with fluent builders for readability"}
    return {"test_data_builders": False, "reason": "the test_data_builders idiom is not satisfied"}
def csharp_testing_patterns_test_organization_decision(ok: bool) -> dict:
    """Decide the test_organization decision.

    Grounded in the csharp_testing_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"test_organization": bool, "reason": str}``.
    """
    if ok:
        return {"test_organization": True, "reason": "Split unit and integration tests into separate projects"}
    return {"test_organization": False, "reason": "the test_organization idiom is not satisfied"}
def csharp_testing_patterns_anti_testing_implementation_details_decision(clean: bool) -> dict:
    """Decide the csharp_testing_patterns anti-testing_implementation_details decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: testing implementation details instead of behavior"}
    return {"clean": False, "reason": "anti-pattern present: testing implementation details instead of behavior"}
def csharp_testing_patterns_anti_shared_mutable_state_decision(clean: bool) -> dict:
    """Decide the csharp_testing_patterns anti-shared_mutable_state decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: shared mutable test state across tests"}
    return {"clean": False, "reason": "anti-pattern present: shared mutable test state across tests"}
def csharp_testing_patterns_anti_thread_sleep_in_async_decision(clean: bool) -> dict:
    """Decide the csharp_testing_patterns anti-thread_sleep_in_async decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Thread.Sleep in async tests"}
    return {"clean": False, "reason": "anti-pattern present: Thread.Sleep in async tests"}
def csharp_testing_patterns_anti_ignoring_cancellation_decision(clean: bool) -> dict:
    """Decide the csharp_testing_patterns anti-ignoring_cancellation decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: ignoring CancellationToken in async tests"}
    return {"clean": False, "reason": "anti-pattern present: ignoring CancellationToken in async tests"}
def csharp_testing_patterns_anti_over_mocking_decision(clean: bool) -> dict:
    """Decide the csharp_testing_patterns anti-over_mocking decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: over-mocking simple value objects"}
    return {"clean": False, "reason": "anti-pattern present: over-mocking simple value objects"}
def csharp_testing_patterns_anti_brittle_assertions_decision(clean: bool) -> dict:
    """Decide the csharp_testing_patterns anti-brittle_assertions decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: brittle assertions on message/log strings"}
    return {"clean": False, "reason": "anti-pattern present: brittle assertions on message/log strings"}


@dataclass(frozen=True)
class CSharpTestingReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_csharp_testing_code(code: str) -> CSharpTestingReview:
    area = classify_pattern_area(code)
    return CSharpTestingReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: CSharpTestingReview) -> str:
    lines = ["# C# Testing Pattern Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
