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
"cpp_testing_patterns_tdd_workflow_decision", "cpp_testing_patterns_fixtures_decision", "cpp_testing_patterns_mocks_vs_fakes_decision", "cpp_testing_patterns_ctest_discovery_decision", "cpp_testing_patterns_coverage_decision", "cpp_testing_patterns_sanitizers_decision", "cpp_testing_patterns_anti_real_time_or_network_dependency_decision", "cpp_testing_patterns_anti_sleeps_for_sync_decision", "cpp_testing_patterns_anti_fixed_temp_paths_decision", "cpp_testing_patterns_anti_over_mocking_value_objects_decision", "cpp_testing_patterns_anti_brittle_string_matching_decision", "cpp_testing_patterns_anti_non_deterministic_seeds_decision", ]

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


def cpp_testing_patterns_tdd_workflow_decision(ok: bool) -> dict:
    """Decide the tdd_workflow decision.

    Grounded in the cpp_testing_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"tdd_workflow": bool, "reason": str}``.
    """
    if ok:
        return {"tdd_workflow": True, "reason": "Follow RED-GREEN-REFACTOR: failing test first, minimal fix, then cleanup"}
    return {"tdd_workflow": False, "reason": "the tdd_workflow idiom is not satisfied"}
def cpp_testing_patterns_fixtures_decision(ok: bool) -> dict:
    """Decide the fixtures decision.

    Grounded in the cpp_testing_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"fixtures": bool, "reason": str}``.
    """
    if ok:
        return {"fixtures": True, "reason": "Use gtest fixtures with SetUp for shared state and TearDown for cleanup"}
    return {"fixtures": False, "reason": "the fixtures idiom is not satisfied"}
def cpp_testing_patterns_mocks_vs_fakes_decision(ok: bool) -> dict:
    """Decide the mocks_vs_fakes decision.

    Grounded in the cpp_testing_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"mocks_vs_fakes": bool, "reason": str}``.
    """
    if ok:
        return {"mocks_vs_fakes": True, "reason": "Mock for interactions, use fakes for stateful behavior"}
    return {"mocks_vs_fakes": False, "reason": "the mocks_vs_fakes idiom is not satisfied"}
def cpp_testing_patterns_ctest_discovery_decision(ok: bool) -> dict:
    """Decide the ctest_discovery decision.

    Grounded in the cpp_testing_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"ctest_discovery": bool, "reason": str}``.
    """
    if ok:
        return {"ctest_discovery": True, "reason": "Use gtest_discover_tests() for stable CTest discovery"}
    return {"ctest_discovery": False, "reason": "the ctest_discovery idiom is not satisfied"}
def cpp_testing_patterns_coverage_decision(ok: bool) -> dict:
    """Decide the coverage decision.

    Grounded in the cpp_testing_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"coverage": bool, "reason": str}``.
    """
    if ok:
        return {"coverage": True, "reason": "Prefer target-level coverage flags over global settings"}
    return {"coverage": False, "reason": "the coverage idiom is not satisfied"}
def cpp_testing_patterns_sanitizers_decision(ok: bool) -> dict:
    """Decide the sanitizers decision.

    Grounded in the cpp_testing_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"sanitizers": bool, "reason": str}``.
    """
    if ok:
        return {"sanitizers": True, "reason": "Enable ASan/UBSan/TSan in CI for memory and race detection"}
    return {"sanitizers": False, "reason": "the sanitizers idiom is not satisfied"}
def cpp_testing_patterns_anti_real_time_or_network_dependency_decision(clean: bool) -> dict:
    """Decide the cpp_testing_patterns anti-real_time_or_network_dependency decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: depending on real time or network in unit tests"}
    return {"clean": False, "reason": "anti-pattern present: depending on real time or network in unit tests"}
def cpp_testing_patterns_anti_sleeps_for_sync_decision(clean: bool) -> dict:
    """Decide the cpp_testing_patterns anti-sleeps_for_sync decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: using sleeps for synchronization instead of condition variables"}
    return {"clean": False, "reason": "anti-pattern present: using sleeps for synchronization instead of condition variables"}
def cpp_testing_patterns_anti_fixed_temp_paths_decision(clean: bool) -> dict:
    """Decide the cpp_testing_patterns anti-fixed_temp_paths decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: using fixed temp paths instead of unique per-test directories"}
    return {"clean": False, "reason": "anti-pattern present: using fixed temp paths instead of unique per-test directories"}
def cpp_testing_patterns_anti_over_mocking_value_objects_decision(clean: bool) -> dict:
    """Decide the cpp_testing_patterns anti-over_mocking_value_objects decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: over-mocking simple value objects"}
    return {"clean": False, "reason": "anti-pattern present: over-mocking simple value objects"}
def cpp_testing_patterns_anti_brittle_string_matching_decision(clean: bool) -> dict:
    """Decide the cpp_testing_patterns anti-brittle_string_matching decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: brittle string matching for non-critical logs"}
    return {"clean": False, "reason": "anti-pattern present: brittle string matching for non-critical logs"}
def cpp_testing_patterns_anti_non_deterministic_seeds_decision(clean: bool) -> dict:
    """Decide the cpp_testing_patterns anti-non_deterministic_seeds decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: non-deterministic seeds for randomized inputs"}
    return {"clean": False, "reason": "anti-pattern present: non-deterministic seeds for randomized inputs"}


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
