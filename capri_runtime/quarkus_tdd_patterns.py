"""Quarkus TDD patterns core (S450).

Deterministic, stdlib-only model of ECC's `quarkus-tdd` skill:
test-driven development for Quarkus 3.x with JUnit 5, Mockito, REST
Assured, Camel testing, and JaCoCo. The adoptable deterministic core is
the **classification, idiom selection, anti-pattern detection, and
review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> TDD area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (tests written after implementation, missing @Nested
  grouping, verify without never, coverage below threshold, blocking in
  tests, partial mocks);
* ``QuarkusTddReview`` / ``review_quarkus_tdd_code(code)`` -> a
  deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_TDD", "AREA_UNIT", "AREA_CAMEL", "AREA_INTEGRATION", "AREA_COVERAGE",
    "AREA_ASSERTIONS", "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "QuarkusTddReview", "review_quarkus_tdd_code", "format_review",
]

AREA_TDD = "tdd_workflow"
AREA_UNIT = "unit_tests"
AREA_CAMEL = "camel_route_tests"
AREA_INTEGRATION = "integration_tests"
AREA_COVERAGE = "coverage"
AREA_ASSERTIONS = "assertions"

PATTERN_AREAS: Dict[str, str] = {
    AREA_TDD: "RED-GREEN-REFACTOR test-first cycle",
    AREA_UNIT: "JUnit 5 + Mockito unit tests with @Nested grouping",
    AREA_CAMEL: "Apache Camel route and event-handler tests",
    AREA_INTEGRATION: "QuarkusTest integration tests with Testcontainers",
    AREA_COVERAGE: "JaCoCo coverage measurement and thresholds",
    AREA_ASSERTIONS: "AssertJ assertions and Mockito verify/never",
}

IDIOMS: Dict[str, str] = {
    AREA_TDD: "Write a failing test first, implement to green, then refactor",
    AREA_UNIT: "Group tests with @Nested and @DisplayName; use AAA comments",
    AREA_CAMEL: "Mock endpoints with AdviceWith and assert on MockEndpoint",
    AREA_INTEGRATION: "Use @QuarkusTest with real databases via Testcontainers",
    AREA_COVERAGE: "Enforce 80%+ coverage with JaCoCo check",
    AREA_ASSERTIONS: "Use AssertJ assertThat and verify()/never() for interactions",
}


def _test_after_implementation(code: str) -> bool:
    return bool(re.search(r"(?i)(@Test|void\s+\w+_.*\(\s*\))", code)) and bool(
        re.search(r"(?i)(class\s+\w+Test|@QuarkusTest)", code)
    ) and not bool(re.search(r"(?i)(assert|verify|expect)", code))


def _missing_nested_grouping(code: str) -> bool:
    return bool(re.search(r"(?i)(@Test\s*\n\s*void\s+\w+)", code)) and bool(
        re.search(r"(?i)class\s+\w+Test", code)
    ) and not bool(re.search(r"(?i)@Nested", code))


def _verify_without_never(code: str) -> bool:
    return bool(re.search(r"(?i)verify\s*\(", code)) and bool(
        re.search(r"(?i)(exception|error|fail|throw|reject)", code)
    ) and not bool(re.search(r"(?i)never\s*\(", code))


def _coverage_below_threshold(code: str) -> bool:
    return bool(re.search(r"(?i)(jacoco|coverage)", code)) and bool(
        re.search(r"(?i)(jacoco:check|coverage.*check|jacocoTestCoverageVerification)", code)
    ) and not bool(re.search(r"(?i)(0\.8|80%|80\s*%|0\.7|70%)", code))


def _blocking_in_test(code: str) -> bool:
    return bool(re.search(r"(?i)(Thread\.sleep|\.get\s*\(\s*\)|firstResult\s*\(\s*\))", code)) and bool(
        re.search(r"(?i)(@Test|void\s+\w+)", code)
    ) and not bool(re.search(r"(?i)(await|thenApply|block\s*\(\s*\d+)", code))


def _partial_mocks(code: str) -> bool:
    return bool(re.search(r"(?i)(spy\s*\(|@Spy|Mockito\.spy)", code)) and bool(
        re.search(r"(?i)(@InjectMocks|@Mock)", code)
    )


ANTI_PATTERNS: Dict[str, str] = {
    "test_after_implementation": "tests written without a failing-first assertion",
    "missing_nested_grouping": "tests without @Nested grouping",
    "verify_without_never": "error-path verify without a never() guard",
    "coverage_below_threshold": "coverage check without an explicit threshold",
    "blocking_in_test": "blocking calls in tests",
    "partial_mocks": "partial mocks/spies instead of explicit stubs",
}
_ANTI_CHECKS = {
    "test_after_implementation": _test_after_implementation,
    "missing_nested_grouping": _missing_nested_grouping,
    "verify_without_never": _verify_without_never,
    "coverage_below_threshold": _coverage_below_threshold,
    "blocking_in_test": _blocking_in_test,
    "partial_mocks": _partial_mocks,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower()
    signals = {
        AREA_TDD: ("tdd", "red-green-refactor", "test first", "test-first"),
        AREA_UNIT: ("unit test", "junit", "mockito", "@nested", "aaa"),
        AREA_CAMEL: ("camel", "route test", "advicewith", "mockendpoint", "event handler"),
        AREA_INTEGRATION: ("integration test", "quarkustest", "testcontainers", "@quarkustest"),
        AREA_COVERAGE: ("coverage", "jacoco", "jacoco:check", "coverage threshold"),
        AREA_ASSERTIONS: ("assertj", "assertions", "verify", "never()"),
    }
    for area in (AREA_TDD, AREA_UNIT, AREA_CAMEL, AREA_INTEGRATION, AREA_COVERAGE, AREA_ASSERTIONS):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_TDD


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_TDD])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


@dataclass(frozen=True)
class QuarkusTddReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_quarkus_tdd_code(code: str) -> QuarkusTddReview:
    area = classify_pattern_area(code)
    return QuarkusTddReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: QuarkusTddReview) -> str:
    lines = ["# Quarkus TDD Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
