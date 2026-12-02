"""Spring Boot TDD patterns core (S452).

Deterministic, stdlib-only model of ECC's `springboot-tdd` skill:
test-driven development for Spring Boot with JUnit 5, Mockito, MockMvc,
Testcontainers, and JaCoCo. The adoptable deterministic core is the
**classification, idiom selection, anti-pattern detection, and review**
machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> TDD area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (tests written after implementation, partial mocks, H2
  instead of Testcontainers, no coverage gate, implementation-detail
  assertions, slow sequential tests);
* ``SpringBootTddReview`` / ``review_springboot_tdd_code(code)`` -> a
  deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_TDD", "AREA_UNIT", "AREA_WEB", "AREA_PERSISTENCE", "AREA_TESTCONTAINERS",
    "AREA_COVERAGE", "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "SpringBootTddReview", "review_springboot_tdd_code", "format_review",
]

AREA_TDD = "tdd_workflow"
AREA_UNIT = "unit_tests"
AREA_WEB = "web_layer_tests"
AREA_PERSISTENCE = "persistence_tests"
AREA_TESTCONTAINERS = "testcontainers"
AREA_COVERAGE = "coverage"

PATTERN_AREAS: Dict[str, str] = {
    AREA_TDD: "RED-GREEN-REFACTOR test-first cycle",
    AREA_UNIT: "JUnit 5 + Mockito unit tests with AAA",
    AREA_WEB: "MockMvc web-layer tests",
    AREA_PERSISTENCE: "@DataJpaTest persistence tests",
    AREA_TESTCONTAINERS: "Testcontainers for real databases",
    AREA_COVERAGE: "JaCoCo coverage measurement and thresholds",
}

IDIOMS: Dict[str, str] = {
    AREA_TDD: "Write a failing test first, implement to green, then refactor",
    AREA_UNIT: "Use AAA pattern with AssertJ and explicit stubbing",
    AREA_WEB: "Test the web layer with @WebMvcTest and MockMvc",
    AREA_PERSISTENCE: "Test persistence with @DataJpaTest",
    AREA_TESTCONTAINERS: "Use reusable Testcontainers to mirror production",
    AREA_COVERAGE: "Enforce 80%+ coverage with JaCoCo",
}


def _test_after_implementation(code: str) -> bool:
    return bool(re.search(r"(?i)(@Test|void\s+\w+\s*\()", code)) and bool(
        re.search(r"(?i)class\s+\w+Test", code)
    ) and not bool(re.search(r"(?i)(assert|verify|expect|when\s*\()", code))


def _partial_mocks(code: str) -> bool:
    return bool(re.search(r"(?i)(spy\s*\(|@Spy|Mockito\.spy)", code))


def _h2_instead_of_testcontainers(code: str) -> bool:
    return bool(re.search(r"(?i)(@DataJpaTest|persistence test)", code)) and bool(
        re.search(r"(?i)(h2|h2database)", code)
    ) and not bool(re.search(r"(?i)(testcontainers|@Container|PostgreSQLContainer)", code))


def _coverage_not_enforced(code: str) -> bool:
    return bool(re.search(r"(?i)(jacoco|coverage)", code)) and bool(
        re.search(r"(?i)(jacoco:report|jacocoTestReport|coverage)", code)
    ) and not bool(re.search(r"(?i)(jacoco:check|fail-under|fail_under|0\.8|80%)", code))


def _implementation_detail_assertions(code: str) -> bool:
    return bool(re.search(r"(?i)(getCallCount|mock\.invocations|invocation\.count|verify.*times\s*\(\s*\d+\s*\))", code)) and bool(
        re.search(r"(?i)(@Test|void\s+\w+)", code)
    )


def _slow_sequential_tests(code: str) -> bool:
    return bool(re.search(r"(?i)(@Test\s*\n\s*void\s+\w+.*\n.*await|Thread\.sleep)", code, re.DOTALL)) and bool(
        re.search(r"(?i)(sequential|await|sleep)", code)
    ) and not bool(re.search(r"(?i)(parallel|@Execution|allOf|CompletableFuture)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "test_after_implementation": "tests written without a failing-first assertion",
    "partial_mocks": "partial mocks/spies instead of explicit stubs",
    "h2_instead_of_testcontainers": "H2 used where Testcontainers is needed",
    "coverage_not_enforced": "coverage configured without a fail-under gate",
    "implementation_detail_assertions": "assertions on implementation details",
    "slow_sequential_tests": "slow sequential tests without parallelism",
}
_ANTI_CHECKS = {
    "test_after_implementation": _test_after_implementation,
    "partial_mocks": _partial_mocks,
    "h2_instead_of_testcontainers": _h2_instead_of_testcontainers,
    "coverage_not_enforced": _coverage_not_enforced,
    "implementation_detail_assertions": _implementation_detail_assertions,
    "slow_sequential_tests": _slow_sequential_tests,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower()
    signals = {
        AREA_TDD: ("tdd", "red-green-refactor", "test first", "test-first"),
        AREA_UNIT: ("unit test", "junit", "mockito", "aaa", "arrange-act-assert"),
        AREA_WEB: ("web layer", "mockmvc", "webmvctest", "controller test"),
        AREA_PERSISTENCE: ("persistence test", "datajpatest", "repository test"),
        AREA_TESTCONTAINERS: ("testcontainers", "@container", "postgresql container"),
        AREA_COVERAGE: ("coverage", "jacoco", "coverage threshold"),
    }
    for area in (AREA_TDD, AREA_UNIT, AREA_WEB, AREA_PERSISTENCE, AREA_TESTCONTAINERS, AREA_COVERAGE):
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
class SpringBootTddReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_springboot_tdd_code(code: str) -> SpringBootTddReview:
    area = classify_pattern_area(code)
    return SpringBootTddReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: SpringBootTddReview) -> str:
    lines = ["# Spring Boot TDD Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
