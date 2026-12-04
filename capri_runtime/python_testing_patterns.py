"""Python testing patterns core (S430).

Deterministic, stdlib-only model of ECC's `python-testing` skill: Python
testing strategies using pytest, TDD methodology, fixtures, mocking,
parametrization, and coverage. The adoptable deterministic core is the
**classification, idiom selection, anti-pattern detection, and review**
machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> testing area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (testing implementation details, shared mutable state,
  sleeps for sync, real time/network deps, over-mocking, brittle
  assertions);
* ``PythonTestingReview`` / ``review_python_testing_code(code)`` -> a
  deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_TDD", "AREA_FIXTURES", "AREA_PARAMETRIZATION", "AREA_MOCKING",
    "AREA_MARKERS", "AREA_COVERAGE", "PATTERN_AREAS", "IDIOMS",
    "ANTI_PATTERNS", "classify_pattern_area", "select_idiom",
    "detect_anti_pattern", "PythonTestingReview", "review_python_testing_code",
    "format_review",
"python_testing_patterns_tdd_workflow_decision", "python_testing_patterns_fixtures_decision", "python_testing_patterns_parametrization_decision", "python_testing_patterns_mocking_decision", "python_testing_patterns_markers_decision", "python_testing_patterns_coverage_decision", "python_testing_patterns_anti_testing_implementation_details_decision", "python_testing_patterns_anti_shared_mutable_state_decision", "python_testing_patterns_anti_sleeps_for_sync_decision", "python_testing_patterns_anti_real_time_or_network_dependency_decision", "python_testing_patterns_anti_over_mocking_decision", "python_testing_patterns_anti_brittle_assertions_decision", ]

AREA_TDD = "tdd_workflow"
AREA_FIXTURES = "fixtures"
AREA_PARAMETRIZATION = "parametrization"
AREA_MOCKING = "mocking"
AREA_MARKERS = "markers"
AREA_COVERAGE = "coverage"

PATTERN_AREAS: Dict[str, str] = {
    AREA_TDD: "RED-GREEN-REFACTOR TDD loop",
    AREA_FIXTURES: "pytest fixtures with setup/teardown and scopes",
    AREA_PARAMETRIZATION: "pytest.mark.parametrize for multiple inputs",
    AREA_MOCKING: "unittest.mock patch/Mock for dependencies",
    AREA_MARKERS: "pytest markers for test selection",
    AREA_COVERAGE: "pytest-cov coverage requirements",
}

IDIOMS: Dict[str, str] = {
    AREA_TDD: "Follow RED-GREEN-REFACTOR: failing test first, minimal fix, then refactor",
    AREA_FIXTURES: "Use pytest fixtures with yield for setup/teardown and explicit scopes",
    AREA_PARAMETRIZATION: "Use pytest.mark.parametrize with readable ids",
    AREA_MOCKING: "Patch dependencies with unittest.mock and assert on calls",
    AREA_MARKERS: "Mark slow/integration/unit tests for selection",
    AREA_COVERAGE: "Target 80%+ coverage; 100% on critical paths with pytest-cov",
}


def _testing_implementation_details(code: str) -> bool:
    return bool(re.search(r"(?i)def\s+test_\w+\s*\([^)]*\)\s*:\s*\n\s*assert\s+_?\w+\._", code))


def _shared_mutable_state(code: str) -> bool:
    return bool(re.search(r"(?i)\b(global|module_level|shared)\s+\w+\s*=", code)) and bool(
        re.search(r"(?i)def\s+test_", code)
    )


def _sleeps_for_sync(code: str) -> bool:
    return bool(re.search(r"(?i)\btime\.sleep\s*\(", code))


def _real_time_or_network(code: str) -> bool:
    return bool(re.search(r"(?i)\b(requests\.get|urlopen|datetime\.now|time\.time\s*\(\s*\))", code)) and bool(
        re.search(r"(?i)def\s+test_", code)
    )


def _over_mocking(code: str) -> bool:
    return bool(re.search(r"(?i)\bMock\s*\(|patch\s*\(", code)) and bool(
        re.search(r"(?i)\b(int|str|float|bool|list|dict)\b", code)
    ) and bool(re.search(r"(?i)def\s+test_", code))


def _brittle_assertions(code: str) -> bool:
    return bool(re.search(r"(?i)assert\s+\w+\s*==\s*[\"']", code)) and bool(
        re.search(r"(?i)(message|log|output|error|str\(.*\))", code)
    )


ANTI_PATTERNS: Dict[str, str] = {
    "testing_implementation_details": "testing implementation details instead of behavior",
    "shared_mutable_state": "shared mutable test state across tests",
    "sleeps_for_sync": "using time.sleep for synchronization",
    "real_time_or_network_dependency": "depending on real time or network in unit tests",
    "over_mocking": "over-mocking simple value objects",
    "brittle_assertions": "brittle assertions on message/log strings",
}
_ANTI_CHECKS = {
    "testing_implementation_details": _testing_implementation_details,
    "shared_mutable_state": _shared_mutable_state,
    "sleeps_for_sync": _sleeps_for_sync,
    "real_time_or_network_dependency": _real_time_or_network,
    "over_mocking": _over_mocking,
    "brittle_assertions": _brittle_assertions,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower()
    signals = {
        AREA_TDD: ("tdd", "red-green-refactor", "red phase", "green phase"),
        AREA_FIXTURES: ("fixture", "conftest", "setup/teardown", "fixture scope"),
        AREA_PARAMETRIZATION: ("parametrization", "parametrize", "parametrized"),
        AREA_MOCKING: ("mock", "patch", "unittest.mock", "mocking"),
        AREA_MARKERS: ("marker", "pytest.mark", "mark slow", "test selection"),
        AREA_COVERAGE: ("coverage", "pytest-cov", "cov", "coverage requirement"),
    }
    for area in (AREA_TDD, AREA_FIXTURES, AREA_PARAMETRIZATION, AREA_MOCKING, AREA_MARKERS, AREA_COVERAGE):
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


def python_testing_patterns_tdd_workflow_decision(ok: bool) -> dict:
    """Decide the tdd_workflow decision.

    Grounded in the python_testing_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"tdd_workflow": bool, "reason": str}``.
    """
    if ok:
        return {"tdd_workflow": True, "reason": "Follow RED-GREEN-REFACTOR: failing test first, minimal fix, then refactor"}
    return {"tdd_workflow": False, "reason": "the tdd_workflow idiom is not satisfied"}
def python_testing_patterns_fixtures_decision(ok: bool) -> dict:
    """Decide the fixtures decision.

    Grounded in the python_testing_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"fixtures": bool, "reason": str}``.
    """
    if ok:
        return {"fixtures": True, "reason": "Use pytest fixtures with yield for setup/teardown and explicit scopes"}
    return {"fixtures": False, "reason": "the fixtures idiom is not satisfied"}
def python_testing_patterns_parametrization_decision(ok: bool) -> dict:
    """Decide the parametrization decision.

    Grounded in the python_testing_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"parametrization": bool, "reason": str}``.
    """
    if ok:
        return {"parametrization": True, "reason": "Use pytest.mark.parametrize with readable ids"}
    return {"parametrization": False, "reason": "the parametrization idiom is not satisfied"}
def python_testing_patterns_mocking_decision(ok: bool) -> dict:
    """Decide the mocking decision.

    Grounded in the python_testing_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"mocking": bool, "reason": str}``.
    """
    if ok:
        return {"mocking": True, "reason": "Patch dependencies with unittest.mock and assert on calls"}
    return {"mocking": False, "reason": "the mocking idiom is not satisfied"}
def python_testing_patterns_markers_decision(ok: bool) -> dict:
    """Decide the markers decision.

    Grounded in the python_testing_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"markers": bool, "reason": str}``.
    """
    if ok:
        return {"markers": True, "reason": "Mark slow/integration/unit tests for selection"}
    return {"markers": False, "reason": "the markers idiom is not satisfied"}
def python_testing_patterns_coverage_decision(ok: bool) -> dict:
    """Decide the coverage decision.

    Grounded in the python_testing_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"coverage": bool, "reason": str}``.
    """
    if ok:
        return {"coverage": True, "reason": "Target 80%+ coverage; 100% on critical paths with pytest-cov"}
    return {"coverage": False, "reason": "the coverage idiom is not satisfied"}
def python_testing_patterns_anti_testing_implementation_details_decision(clean: bool) -> dict:
    """Decide the python_testing_patterns anti-testing_implementation_details decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: testing implementation details instead of behavior"}
    return {"clean": False, "reason": "anti-pattern present: testing implementation details instead of behavior"}
def python_testing_patterns_anti_shared_mutable_state_decision(clean: bool) -> dict:
    """Decide the python_testing_patterns anti-shared_mutable_state decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: shared mutable test state across tests"}
    return {"clean": False, "reason": "anti-pattern present: shared mutable test state across tests"}
def python_testing_patterns_anti_sleeps_for_sync_decision(clean: bool) -> dict:
    """Decide the python_testing_patterns anti-sleeps_for_sync decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: using time.sleep for synchronization"}
    return {"clean": False, "reason": "anti-pattern present: using time.sleep for synchronization"}
def python_testing_patterns_anti_real_time_or_network_dependency_decision(clean: bool) -> dict:
    """Decide the python_testing_patterns anti-real_time_or_network_dependency decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: depending on real time or network in unit tests"}
    return {"clean": False, "reason": "anti-pattern present: depending on real time or network in unit tests"}
def python_testing_patterns_anti_over_mocking_decision(clean: bool) -> dict:
    """Decide the python_testing_patterns anti-over_mocking decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: over-mocking simple value objects"}
    return {"clean": False, "reason": "anti-pattern present: over-mocking simple value objects"}
def python_testing_patterns_anti_brittle_assertions_decision(clean: bool) -> dict:
    """Decide the python_testing_patterns anti-brittle_assertions decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: brittle assertions on message/log strings"}
    return {"clean": False, "reason": "anti-pattern present: brittle assertions on message/log strings"}


@dataclass(frozen=True)
class PythonTestingReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_python_testing_code(code: str) -> PythonTestingReview:
    area = classify_pattern_area(code)
    return PythonTestingReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: PythonTestingReview) -> str:
    lines = ["# Python Testing Pattern Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
