"""C++ testing patterns core (S426).

Deterministic, stdlib-only model of ECC's `cpp-testing` skill: agent-focused
C++17/20 testing workflow using GoogleTest/GoogleMock with CMake/CTest.
The adoptable deterministic core is the **classification, idiom
selection, anti-pattern detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> the testing
  area a concern belongs to;
* ``IDIOMS`` / ``select_idiom(area)`` -> the recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (real time/network deps, sleeps for sync, fixed temp
  paths, over-mocking value objects, brittle log matching,
  non-deterministic seeds);
* ``CppTestingReview`` / ``review_cpp_testing_code(code)`` -> a
  deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_TDD", "AREA_FIXTURES", "AREA_MOCKS", "AREA_CTEST", "AREA_COVERAGE",
    "AREA_SANITIZERS", "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "CppTestingReview", "review_cpp_testing_code", "format_review",
]

AREA_TDD = "tdd_workflow"
AREA_FIXTURES = "fixtures"
AREA_MOCKS = "mocks_vs_fakes"
AREA_CTEST = "ctest_discovery"
AREA_COVERAGE = "coverage"
AREA_SANITIZERS = "sanitizers"

PATTERN_AREAS: Dict[str, str] = {
    AREA_TDD: "RED-GREEN-REFACTOR TDD loop",
    AREA_FIXTURES: "gtest fixtures with SetUp/TearDown",
    AREA_MOCKS: "gmock mocks for interactions vs fakes for state",
    AREA_CTEST: "CMake/CTest discovery with gtest_discover_tests",
    AREA_COVERAGE: "target-level coverage (gcov/llvm-cov)",
    AREA_SANITIZERS: "ASan/UBSan/TSan for memory and race diagnostics",
}

IDIOMS: Dict[str, str] = {
    AREA_TDD: "Follow RED-GREEN-REFACTOR: failing test first, minimal fix, then cleanup",
    AREA_FIXTURES: "Use gtest fixtures with SetUp for shared state and TearDown for cleanup",
    AREA_MOCKS: "Mock for interactions, use fakes for stateful behavior",
    AREA_CTEST: "Use gtest_discover_tests() for stable CTest discovery",
    AREA_COVERAGE: "Prefer target-level coverage flags over global settings",
    AREA_SANITIZERS: "Enable ASan/UBSan/TSan in CI for memory and race detection",
}


def _real_time_or_network(code: str) -> bool:
    return bool(re.search(r"(?i)\b(gettimeofday|clock\s*\(\s*\)|chrono::system_clock|socket\s*\(|connect\s*\(|http)", code)) and bool(
        re.search(r"(?i)unit|test", code)
    )


def _sleeps_for_sync(code: str) -> bool:
    return bool(re.search(r"(?i)\b(sleep|sleep_for|sleep_until)\s*\(", code))


def _fixed_temp_paths(code: str) -> bool:
    return bool(re.search(r"(?i)/tmp/|temp\s*=\s*[\"']/|fixed.*temp", code)) and bool(
        re.search(r"(?i)temp|dir", code)
    )


def _over_mocking_value_objects(code: str) -> bool:
    return bool(re.search(r"(?i)MOCK_METHOD", code)) and bool(
        re.search(r"(?i)\b(struct|class)\s+\w+\s*\{[^}]*(int|string|bool|double)\s+\w+\s*;", code)
    )


def _brittle_string_matching(code: str) -> bool:
    return bool(re.search(r"(?i)(EXPECT_EQ|ASSERT_EQ|==)\s*[^\n]*[\"']", code)) and bool(
        re.search(r"(?i)log|message|output", code)
    )


def _non_deterministic_seeds(code: str) -> bool:
    if not re.search(r"(?i)\b(rand|srand|random_device|mt19937)\b", code):
        return False
    if not re.search(r"(?i)seed", code):
        return False
    return not bool(re.search(r"(?i)fixed|deterministic|seed\s*=\s*\d", code))


ANTI_PATTERNS: Dict[str, str] = {
    "real_time_or_network_dependency": "depending on real time or network in unit tests",
    "sleeps_for_sync": "using sleeps for synchronization instead of condition variables",
    "fixed_temp_paths": "using fixed temp paths instead of unique per-test directories",
    "over_mocking_value_objects": "over-mocking simple value objects",
    "brittle_string_matching": "brittle string matching for non-critical logs",
    "non_deterministic_seeds": "non-deterministic seeds for randomized inputs",
}
_ANTI_CHECKS = {
    "real_time_or_network_dependency": _real_time_or_network,
    "sleeps_for_sync": _sleeps_for_sync,
    "fixed_temp_paths": _fixed_temp_paths,
    "over_mocking_value_objects": _over_mocking_value_objects,
    "brittle_string_matching": _brittle_string_matching,
    "non_deterministic_seeds": _non_deterministic_seeds,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower()
    signals = {
        AREA_TDD: ("tdd", "red-green-refactor", "red phase", "green phase"),
        AREA_FIXTURES: ("fixture", "setUp", "teardown", "test fixture"),
        AREA_MOCKS: ("mock", "gmock", "mock_method", "fake", "interaction"),
        AREA_CTEST: ("ctest", "cmake", "gtest_discover", "test discovery"),
        AREA_COVERAGE: ("coverage", "gcov", "llvm-cov", "lcov"),
        AREA_SANITIZERS: ("sanitizer", "asan", "ubsan", "tsan", "addresssanitizer"),
    }
    for area in (AREA_TDD, AREA_FIXTURES, AREA_MOCKS, AREA_CTEST, AREA_COVERAGE, AREA_SANITIZERS):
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
class CppTestingReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_cpp_testing_code(code: str) -> CppTestingReview:
    return CppTestingReview(
        area=classify_pattern_area(code),
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(classify_pattern_area(code)),
    )


def format_review(review: CppTestingReview) -> str:
    lines = ["# C++ Testing Pattern Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
