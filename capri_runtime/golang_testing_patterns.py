"""Go testing patterns core (S429).

Deterministic, stdlib-only model of ECC's `golang-testing` skill: Go
testing patterns including table-driven tests, subtests, benchmarks,
fuzzing, and test coverage, following TDD. The adoptable deterministic
core is the **classification, idiom selection, anti-pattern detection,
and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> testing area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (real time/network deps, sleeps for sync, shared state,
  testing implementation details, brittle assertions, non-deterministic
  seeds);
* ``GoTestingReview`` / ``review_golang_testing_code(code)`` -> a
  deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_TDD", "AREA_TABLE_DRIVEN", "AREA_SUBTESTS", "AREA_HELPERS",
    "AREA_GOLDEN", "AREA_MOCKING", "AREA_BENCHMARKS", "PATTERN_AREAS",
    "IDIOMS", "ANTI_PATTERNS", "classify_pattern_area", "select_idiom",
    "detect_anti_pattern", "GoTestingReview", "review_golang_testing_code",
    "format_review",
"golang_testing_patterns_tdd_workflow_decision", "golang_testing_patterns_table_driven_tests_decision", "golang_testing_patterns_subtests_decision", "golang_testing_patterns_test_helpers_decision", "golang_testing_patterns_golden_files_decision", "golang_testing_patterns_mocking_decision", "golang_testing_patterns_benchmarks_fuzzing_decision", "golang_testing_patterns_anti_real_time_or_network_dependency_decision", "golang_testing_patterns_anti_sleeps_for_sync_decision", "golang_testing_patterns_anti_shared_state_decision", "golang_testing_patterns_anti_testing_implementation_details_decision", "golang_testing_patterns_anti_brittle_assertions_decision", "golang_testing_patterns_anti_non_deterministic_seeds_decision", ]

AREA_TDD = "tdd_workflow"
AREA_TABLE_DRIVEN = "table_driven_tests"
AREA_SUBTESTS = "subtests"
AREA_HELPERS = "test_helpers"
AREA_GOLDEN = "golden_files"
AREA_MOCKING = "mocking"
AREA_BENCHMARKS = "benchmarks_fuzzing"

PATTERN_AREAS: Dict[str, str] = {
    AREA_TDD: "RED-GREEN-REFACTOR TDD loop",
    AREA_TABLE_DRIVEN: "table-driven tests with t.Run",
    AREA_SUBTESTS: "subtests and parallel subtests",
    AREA_HELPERS: "test helpers with t.Helper and t.Cleanup",
    AREA_GOLDEN: "golden files in testdata",
    AREA_MOCKING: "interface-based mocking",
    AREA_BENCHMARKS: "benchmarks and fuzz tests",
}

IDIOMS: Dict[str, str] = {
    AREA_TDD: "Follow RED-GREEN-REFACTOR: failing test first, minimal fix, then refactor",
    AREA_TABLE_DRIVEN: "Use table-driven tests with t.Run for comprehensive coverage",
    AREA_SUBTESTS: "Organize related tests into subtests; use t.Parallel() where safe",
    AREA_HELPERS: "Mark helpers with t.Helper and clean up with t.Cleanup",
    AREA_GOLDEN: "Compare against golden files in testdata with a -update flag",
    AREA_MOCKING: "Define interfaces for dependencies and mock them in tests",
    AREA_BENCHMARKS: "Add Benchmark functions and Fuzz tests for input validation",
}


def _real_time_or_network(code: str) -> bool:
    return bool(re.search(r"(?i)\b(http\.Get|net\.Dial|time\.Now\s*\(\s*\)|os\.Open\s*\(\s*[\"']/)", code)) and bool(
        re.search(r"(?i)func\s+Test", code)
    )


def _sleeps_for_sync(code: str) -> bool:
    return bool(re.search(r"(?i)\btime\.Sleep\s*\(", code))


def _shared_state(code: str) -> bool:
    return bool(re.search(r"(?i)\bvar\s+(shared|global|common)\s+\w+", code)) and bool(
        re.search(r"(?i)func\s+Test", code)
    )


def _testing_implementation_details(code: str) -> bool:
    return bool(re.search(r"(?i)\bunexported\b|lowercase\s+(field|method)", code)) and bool(
        re.search(r"(?i)func\s+Test", code)
    )


def _brittle_assertions(code: str) -> bool:
    return bool(re.search(r"(?i)t\.Errorf\s*\(\s*[\"']", code)) and bool(
        re.search(r"(?i)(log|message|output|string)", code)
    )


def _non_deterministic_seeds(code: str) -> bool:
    return bool(re.search(r"(?i)\bmath/rand\b|rand\.Seed\s*\(", code)) and not bool(
        re.search(r"(?i)rand\.New\s*\(|seed\s*=\s*\d|deterministic", code)
    )


ANTI_PATTERNS: Dict[str, str] = {
    "real_time_or_network_dependency": "depending on real time or network in unit tests",
    "sleeps_for_sync": "using time.Sleep for synchronization",
    "shared_state": "shared/global test state across tests",
    "testing_implementation_details": "testing unexported implementation details",
    "brittle_assertions": "brittle assertions on log/message strings",
    "non_deterministic_seeds": "non-deterministic random seeds",
}
_ANTI_CHECKS = {
    "real_time_or_network_dependency": _real_time_or_network,
    "sleeps_for_sync": _sleeps_for_sync,
    "shared_state": _shared_state,
    "testing_implementation_details": _testing_implementation_details,
    "brittle_assertions": _brittle_assertions,
    "non_deterministic_seeds": _non_deterministic_seeds,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower()
    signals = {
        AREA_TDD: ("tdd", "red-green-refactor", "red phase", "green phase"),
        AREA_TABLE_DRIVEN: ("table-driven", "table driven", "t.run"),
        AREA_SUBTESTS: ("subtest", "sub-test", "t.parallel", "parallel subtest"),
        AREA_HELPERS: ("test helper", "t.helper", "t.cleanup", "helper function"),
        AREA_GOLDEN: ("golden file", "golden", "testdata"),
        AREA_MOCKING: ("mock", "interface", "fake", "stub"),
        AREA_BENCHMARKS: ("benchmark", "fuzz", "fuzzing", "b.run"),
    }
    for area in (AREA_TDD, AREA_TABLE_DRIVEN, AREA_SUBTESTS, AREA_HELPERS, AREA_GOLDEN, AREA_MOCKING, AREA_BENCHMARKS):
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


def golang_testing_patterns_tdd_workflow_decision(ok: bool) -> dict:
    """Decide the tdd_workflow decision.

    Grounded in the golang_testing_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"tdd_workflow": bool, "reason": str}``.
    """
    if ok:
        return {"tdd_workflow": True, "reason": "Follow RED-GREEN-REFACTOR: failing test first, minimal fix, then refactor"}
    return {"tdd_workflow": False, "reason": "the tdd_workflow idiom is not satisfied"}
def golang_testing_patterns_table_driven_tests_decision(ok: bool) -> dict:
    """Decide the table_driven_tests decision.

    Grounded in the golang_testing_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"table_driven_tests": bool, "reason": str}``.
    """
    if ok:
        return {"table_driven_tests": True, "reason": "Use table-driven tests with t.Run for comprehensive coverage"}
    return {"table_driven_tests": False, "reason": "the table_driven_tests idiom is not satisfied"}
def golang_testing_patterns_subtests_decision(ok: bool) -> dict:
    """Decide the subtests decision.

    Grounded in the golang_testing_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"subtests": bool, "reason": str}``.
    """
    if ok:
        return {"subtests": True, "reason": "Organize related tests into subtests; use t.Parallel() where safe"}
    return {"subtests": False, "reason": "the subtests idiom is not satisfied"}
def golang_testing_patterns_test_helpers_decision(ok: bool) -> dict:
    """Decide the test_helpers decision.

    Grounded in the golang_testing_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"test_helpers": bool, "reason": str}``.
    """
    if ok:
        return {"test_helpers": True, "reason": "Mark helpers with t.Helper and clean up with t.Cleanup"}
    return {"test_helpers": False, "reason": "the test_helpers idiom is not satisfied"}
def golang_testing_patterns_golden_files_decision(ok: bool) -> dict:
    """Decide the golden_files decision.

    Grounded in the golang_testing_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"golden_files": bool, "reason": str}``.
    """
    if ok:
        return {"golden_files": True, "reason": "Compare against golden files in testdata with a -update flag"}
    return {"golden_files": False, "reason": "the golden_files idiom is not satisfied"}
def golang_testing_patterns_mocking_decision(ok: bool) -> dict:
    """Decide the mocking decision.

    Grounded in the golang_testing_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"mocking": bool, "reason": str}``.
    """
    if ok:
        return {"mocking": True, "reason": "Define interfaces for dependencies and mock them in tests"}
    return {"mocking": False, "reason": "the mocking idiom is not satisfied"}
def golang_testing_patterns_benchmarks_fuzzing_decision(ok: bool) -> dict:
    """Decide the benchmarks_fuzzing decision.

    Grounded in the golang_testing_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"benchmarks_fuzzing": bool, "reason": str}``.
    """
    if ok:
        return {"benchmarks_fuzzing": True, "reason": "Add Benchmark functions and Fuzz tests for input validation"}
    return {"benchmarks_fuzzing": False, "reason": "the benchmarks_fuzzing idiom is not satisfied"}
def golang_testing_patterns_anti_real_time_or_network_dependency_decision(clean: bool) -> dict:
    """Decide the golang_testing_patterns anti-real_time_or_network_dependency decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: depending on real time or network in unit tests"}
    return {"clean": False, "reason": "anti-pattern present: depending on real time or network in unit tests"}
def golang_testing_patterns_anti_sleeps_for_sync_decision(clean: bool) -> dict:
    """Decide the golang_testing_patterns anti-sleeps_for_sync decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: using time.Sleep for synchronization"}
    return {"clean": False, "reason": "anti-pattern present: using time.Sleep for synchronization"}
def golang_testing_patterns_anti_shared_state_decision(clean: bool) -> dict:
    """Decide the golang_testing_patterns anti-shared_state decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: shared/global test state across tests"}
    return {"clean": False, "reason": "anti-pattern present: shared/global test state across tests"}
def golang_testing_patterns_anti_testing_implementation_details_decision(clean: bool) -> dict:
    """Decide the golang_testing_patterns anti-testing_implementation_details decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: testing unexported implementation details"}
    return {"clean": False, "reason": "anti-pattern present: testing unexported implementation details"}
def golang_testing_patterns_anti_brittle_assertions_decision(clean: bool) -> dict:
    """Decide the golang_testing_patterns anti-brittle_assertions decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: brittle assertions on log/message strings"}
    return {"clean": False, "reason": "anti-pattern present: brittle assertions on log/message strings"}
def golang_testing_patterns_anti_non_deterministic_seeds_decision(clean: bool) -> dict:
    """Decide the golang_testing_patterns anti-non_deterministic_seeds decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: non-deterministic random seeds"}
    return {"clean": False, "reason": "anti-pattern present: non-deterministic random seeds"}


@dataclass(frozen=True)
class GoTestingReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_golang_testing_code(code: str) -> GoTestingReview:
    area = classify_pattern_area(code)
    return GoTestingReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: GoTestingReview) -> str:
    lines = ["# Go Testing Pattern Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
