"""Perl testing patterns core (S437).

Deterministic, stdlib-only model of ECC's `perl-testing` skill: Perl
testing with Test2::V0, Test::More, the prove runner, mocking, coverage
with Devel::Cover, and TDD methodology. The adoptable deterministic core
is the **classification, idiom selection, anti-pattern detection, and
review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> testing area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (testing implementation, shared state between subtests,
  missing done_testing, over-mocking, Test::More for new projects,
  ignoring failures, brittle matching, missing -l flag);
* ``PerlTestingReview`` / ``review_perl_testing_code(code)`` -> a
  deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_TDD", "AREA_ASSERTIONS", "AREA_SUBTESTS", "AREA_MOCKING",
    "AREA_COVERAGE", "AREA_ORGANIZATION", "PATTERN_AREAS", "IDIOMS",
    "ANTI_PATTERNS", "classify_pattern_area", "select_idiom",
    "detect_anti_pattern", "PerlTestingReview", "review_perl_testing_code",
    "format_review",
"perl_testing_patterns_tdd_workflow_decision", "perl_testing_patterns_assertions_decision", "perl_testing_patterns_subtests_decision", "perl_testing_patterns_mocking_decision", "perl_testing_patterns_coverage_decision", "perl_testing_patterns_test_organization_decision", "perl_testing_patterns_anti_test_implementation_decision", "perl_testing_patterns_anti_share_state_between_subtests_decision", "perl_testing_patterns_anti_missing_done_testing_decision", "perl_testing_patterns_anti_over_mocking_decision", "perl_testing_patterns_anti_test_more_new_projects_decision", "perl_testing_patterns_anti_ignore_test_failures_decision", "perl_testing_patterns_anti_brittle_string_matching_decision", "perl_testing_patterns_anti_missing_lib_flag_decision", ]

AREA_TDD = "tdd_workflow"
AREA_ASSERTIONS = "assertions"
AREA_SUBTESTS = "subtests"
AREA_MOCKING = "mocking"
AREA_COVERAGE = "coverage"
AREA_ORGANIZATION = "test_organization"

PATTERN_AREAS: Dict[str, str] = {
    AREA_TDD: "RED-GREEN-REFACTOR test-first cycle",
    AREA_ASSERTIONS: "Test2::V0 / Test::More assertion selection",
    AREA_SUBTESTS: "subtests for isolation and grouping",
    AREA_MOCKING: "Test::MockModule boundary mocking",
    AREA_COVERAGE: "Devel::Cover coverage measurement",
    AREA_ORGANIZATION: "t/ directory layout and prove runner",
}

IDIOMS: Dict[str, str] = {
    AREA_TDD: "Write a failing test first, implement to green, then refactor",
    AREA_ASSERTIONS: "Prefer Test2::V0 builders (hash/array/bag) over brittle string matching",
    AREA_SUBTESTS: "Group related assertions in subtests with my-scoped state",
    AREA_MOCKING: "Mock external dependencies only, and let mocks auto-restore",
    AREA_COVERAGE: "Measure with Devel::Cover and enforce an 80% business-logic threshold",
    AREA_ORGANIZATION: "Organize t/ by unit/integration and run with prove -l",
}


def _test_implementation(code: str) -> bool:
    return bool(re.search(r"(?i)(is\(|ok\().*->(private|_internal|internal)", code)) or bool(
        re.search(r"(?i)test.*(internal|private)\s+(method|function|var)", code)
    )


def _share_state_between_subtests(code: str) -> bool:
    return bool(re.search(r"(?m)^\s*our\s+\$", code)) and bool(
        re.search(r"(?i)subtest", code)
    )


def _missing_done_testing(code: str) -> bool:
    return bool(re.search(r"(?i)(use\s+Test2::V0|use\s+Test::More)", code)) and bool(
        re.search(r"(?i)(is\s*\(|ok\s*\(|like\s*\(|is_deeply)", code)
    ) and not bool(re.search(r"(?i)done_testing\s*;", code))


def _over_mocking(code: str) -> bool:
    return bool(re.search(r"(?i)Test::MockModule->new\s*\(\s*['\"]\w+", code)) and bool(
        re.search(r"(?i)(subtest|test)", code)
    ) and not bool(re.search(r"(?i)(http|db|file|network|database|api)", code))


def _test_more_new_projects(code: str) -> bool:
    return bool(re.search(r"(?i)use\s+Test::More\s*;", code)) and bool(
        re.search(r"(?i)(new project|new codebase|greenfield)", code)
    )


def _ignore_test_failures(code: str) -> bool:
    return bool(re.search(r"(?i)(eval\s*\{|no\s+warnings|local\s+\$TODO)", code)) and bool(
        re.search(r"(?i)is\s*\(", code)
    ) and not bool(re.search(r"(?i)(done_testing|skip)", code))


def _brittle_string_matching(code: str) -> bool:
    return bool(re.search(r"(?i)is\s*\([^,]+,\s*['\"][^'\"]{20,}['\"]", code))


def _missing_lib_flag(code: str) -> bool:
    return bool(re.search(r"(?i)prove\s+(?!-l)[^\n]*t/", code)) and bool(
        re.search(r"(?i)use\s+lib\s+['\"]lib", code)
    )


ANTI_PATTERNS: Dict[str, str] = {
    "test_implementation": "testing implementation details instead of behavior",
    "share_state_between_subtests": "shared state between subtests via our variables",
    "missing_done_testing": "missing done_testing at the end of a test file",
    "over_mocking": "over-mocking the code under test",
    "test_more_new_projects": "using Test::More for new projects",
    "ignore_test_failures": "ignoring or swallowing test failures",
    "brittle_string_matching": "brittle long string equality assertions",
    "missing_lib_flag": "running prove without the -l flag",
}
_ANTI_CHECKS = {
    "test_implementation": _test_implementation,
    "share_state_between_subtests": _share_state_between_subtests,
    "missing_done_testing": _missing_done_testing,
    "over_mocking": _over_mocking,
    "test_more_new_projects": _test_more_new_projects,
    "ignore_test_failures": _ignore_test_failures,
    "brittle_string_matching": _brittle_string_matching,
    "missing_lib_flag": _missing_lib_flag,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower()
    signals = {
        AREA_TDD: ("tdd", "red-green-refactor", "test first", "test-first"),
        AREA_ASSERTIONS: ("assertion", "test2::v0", "test::more", "is_deeply", "hash builder"),
        AREA_SUBTESTS: ("subtest", "subtests", "test isolation"),
        AREA_MOCKING: ("mock", "mocking", "test::mockmodule", "test double"),
        AREA_COVERAGE: ("coverage", "devel::cover", "cover -test"),
        AREA_ORGANIZATION: ("prove", "test organization", "t/ directory", "test layout"),
    }
    for area in (AREA_TDD, AREA_ASSERTIONS, AREA_SUBTESTS, AREA_MOCKING, AREA_COVERAGE, AREA_ORGANIZATION):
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


def perl_testing_patterns_tdd_workflow_decision(ok: bool) -> dict:
    """Decide the tdd_workflow decision.

    Grounded in the perl_testing_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"tdd_workflow": bool, "reason": str}``.
    """
    if ok:
        return {"tdd_workflow": True, "reason": "Write a failing test first, implement to green, then refactor"}
    return {"tdd_workflow": False, "reason": "the tdd_workflow idiom is not satisfied"}
def perl_testing_patterns_assertions_decision(ok: bool) -> dict:
    """Decide the assertions decision.

    Grounded in the perl_testing_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"assertions": bool, "reason": str}``.
    """
    if ok:
        return {"assertions": True, "reason": "Prefer Test2::V0 builders (hash/array/bag) over brittle string matching"}
    return {"assertions": False, "reason": "the assertions idiom is not satisfied"}
def perl_testing_patterns_subtests_decision(ok: bool) -> dict:
    """Decide the subtests decision.

    Grounded in the perl_testing_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"subtests": bool, "reason": str}``.
    """
    if ok:
        return {"subtests": True, "reason": "Group related assertions in subtests with my-scoped state"}
    return {"subtests": False, "reason": "the subtests idiom is not satisfied"}
def perl_testing_patterns_mocking_decision(ok: bool) -> dict:
    """Decide the mocking decision.

    Grounded in the perl_testing_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"mocking": bool, "reason": str}``.
    """
    if ok:
        return {"mocking": True, "reason": "Mock external dependencies only, and let mocks auto-restore"}
    return {"mocking": False, "reason": "the mocking idiom is not satisfied"}
def perl_testing_patterns_coverage_decision(ok: bool) -> dict:
    """Decide the coverage decision.

    Grounded in the perl_testing_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"coverage": bool, "reason": str}``.
    """
    if ok:
        return {"coverage": True, "reason": "Measure with Devel::Cover and enforce an 80% business-logic threshold"}
    return {"coverage": False, "reason": "the coverage idiom is not satisfied"}
def perl_testing_patterns_test_organization_decision(ok: bool) -> dict:
    """Decide the test_organization decision.

    Grounded in the perl_testing_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"test_organization": bool, "reason": str}``.
    """
    if ok:
        return {"test_organization": True, "reason": "Organize t/ by unit/integration and run with prove -l"}
    return {"test_organization": False, "reason": "the test_organization idiom is not satisfied"}
def perl_testing_patterns_anti_test_implementation_decision(clean: bool) -> dict:
    """Decide the perl_testing_patterns anti-test_implementation decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: testing implementation details instead of behavior"}
    return {"clean": False, "reason": "anti-pattern present: testing implementation details instead of behavior"}
def perl_testing_patterns_anti_share_state_between_subtests_decision(clean: bool) -> dict:
    """Decide the perl_testing_patterns anti-share_state_between_subtests decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: shared state between subtests via our variables"}
    return {"clean": False, "reason": "anti-pattern present: shared state between subtests via our variables"}
def perl_testing_patterns_anti_missing_done_testing_decision(clean: bool) -> dict:
    """Decide the perl_testing_patterns anti-missing_done_testing decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: missing done_testing at the end of a test file"}
    return {"clean": False, "reason": "anti-pattern present: missing done_testing at the end of a test file"}
def perl_testing_patterns_anti_over_mocking_decision(clean: bool) -> dict:
    """Decide the perl_testing_patterns anti-over_mocking decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: over-mocking the code under test"}
    return {"clean": False, "reason": "anti-pattern present: over-mocking the code under test"}
def perl_testing_patterns_anti_test_more_new_projects_decision(clean: bool) -> dict:
    """Decide the perl_testing_patterns anti-test_more_new_projects decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: using Test::More for new projects"}
    return {"clean": False, "reason": "anti-pattern present: using Test::More for new projects"}
def perl_testing_patterns_anti_ignore_test_failures_decision(clean: bool) -> dict:
    """Decide the perl_testing_patterns anti-ignore_test_failures decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: ignoring or swallowing test failures"}
    return {"clean": False, "reason": "anti-pattern present: ignoring or swallowing test failures"}
def perl_testing_patterns_anti_brittle_string_matching_decision(clean: bool) -> dict:
    """Decide the perl_testing_patterns anti-brittle_string_matching decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: brittle long string equality assertions"}
    return {"clean": False, "reason": "anti-pattern present: brittle long string equality assertions"}
def perl_testing_patterns_anti_missing_lib_flag_decision(clean: bool) -> dict:
    """Decide the perl_testing_patterns anti-missing_lib_flag decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: running prove without the -l flag"}
    return {"clean": False, "reason": "anti-pattern present: running prove without the -l flag"}


@dataclass(frozen=True)
class PerlTestingReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_perl_testing_code(code: str) -> PerlTestingReview:
    area = classify_pattern_area(code)
    return PerlTestingReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: PerlTestingReview) -> str:
    lines = ["# Perl Testing Pattern Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
