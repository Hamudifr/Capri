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
]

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
