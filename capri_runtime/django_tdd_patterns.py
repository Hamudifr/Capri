"""Django TDD patterns core (S446).

Deterministic, stdlib-only model of ECC's `django-tdd` skill: test-driven
development for Django with pytest-django, factory_boy, DRF API testing,
and coverage. The adoptable deterministic core is the **classification,
idiom selection, anti-pattern detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> TDD area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (tests written after implementation, missing db fixture,
  factory state leak, slow tests unmarked, real email backend, no
  coverage gate);
* ``DjangoTddReview`` / ``review_django_tdd_code(code)`` -> a
  deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_TDD", "AREA_SETUP", "AREA_FACTORIES", "AREA_MODEL_TESTS",
    "AREA_API_TESTS", "AREA_COVERAGE", "PATTERN_AREAS", "IDIOMS",
    "ANTI_PATTERNS", "classify_pattern_area", "select_idiom",
    "detect_anti_pattern", "DjangoTddReview", "review_django_tdd_code",
    "format_review",
"django_tdd_patterns_tdd_workflow_decision", "django_tdd_patterns_test_setup_decision", "django_tdd_patterns_factories_decision", "django_tdd_patterns_model_tests_decision", "django_tdd_patterns_api_tests_decision", "django_tdd_patterns_coverage_decision", "django_tdd_patterns_anti_test_after_implementation_decision", "django_tdd_patterns_anti_missing_db_fixture_decision", "django_tdd_patterns_anti_factory_leak_state_decision", "django_tdd_patterns_anti_slow_tests_unmarked_decision", "django_tdd_patterns_anti_real_email_backend_decision", "django_tdd_patterns_anti_coverage_not_enforced_decision", ]

AREA_TDD = "tdd_workflow"
AREA_SETUP = "test_setup"
AREA_FACTORIES = "factories"
AREA_MODEL_TESTS = "model_tests"
AREA_API_TESTS = "api_tests"
AREA_COVERAGE = "coverage"

PATTERN_AREAS: Dict[str, str] = {
    AREA_TDD: "RED-GREEN-REFACTOR test-first cycle",
    AREA_SETUP: "pytest-django config, test settings, and fixtures",
    AREA_FACTORIES: "factory_boy model factories",
    AREA_MODEL_TESTS: "model and manager tests",
    AREA_API_TESTS: "DRF API and view tests",
    AREA_COVERAGE: "coverage measurement and thresholds",
}

IDIOMS: Dict[str, str] = {
    AREA_TDD: "Write a failing test first, implement to green, then refactor",
    AREA_SETUP: "Configure pytest-django with test settings, in-memory DB, and fixtures",
    AREA_FACTORIES: "Build reusable model factories with sequences and subfactories",
    AREA_MODEL_TESTS: "Test model creation, validation, and managers with the db fixture",
    AREA_API_TESTS: "Test DRF endpoints with APIClient and force_authenticate",
    AREA_COVERAGE: "Measure coverage with pytest-cov and enforce a threshold",
}


def _test_after_implementation(code: str) -> bool:
    return bool(re.search(r"(?i)(def\s+test_|class\s+Test)", code)) and bool(
        re.search(r"(?i)(def\s+\w+|class\s+\w+)\s*\(.*\)\s*:", code)
    ) and not bool(re.search(r"(?i)(assertRaises|pytest\.raises|assert\s|expect\s*\()", code))


def _missing_db_fixture(code: str) -> bool:
    return bool(re.search(r"(?i)(def\s+test_|User\.objects\.|Product\.objects\.)", code)) and bool(
        re.search(r"(?i)(User\.objects|Model\.objects|\.create\s*\(|\.get\s*\()", code)
    ) and not bool(re.search(r"(?i)(@pytest\.mark\.django_db|\bb=fixture\b|\bdb\b)", code))


def _factory_leak_state(code: str) -> bool:
    return bool(re.search(r"(?i)(create_batch|Factory\.create_batch|factory\.create_batch)", code)) and bool(
        re.search(r"(?i)(global|module|session)", code)
    )


def _slow_tests_unmarked(code: str) -> bool:
    return bool(re.search(r"(?i)(time\.sleep|sleep\s*\(\s*\d+)", code)) and bool(
        re.search(r"(?i)def\s+test_", code)
    ) and not bool(re.search(r"(?i)(@pytest\.mark\.slow|mark\.slow)", code))


def _real_email_backend(code: str) -> bool:
    return bool(re.search(r"(?i)EMAIL_BACKEND\s*=\s*['\"].*(smtp|sendgrid|mailgun)", code))


def _coverage_not_enforced(code: str) -> bool:
    return bool(re.search(r"(?i)(--cov|pytest\.ini|\[pytest\])", code)) and bool(
        re.search(r"(?i)(coverage|cov)", code)
    ) and not bool(re.search(r"(?i)(--cov-fail-under|fail_under|coverage.*fail)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "test_after_implementation": "tests written without a failing-first assertion",
    "missing_db_fixture": "DB-touching tests without the db fixture",
    "factory_leak_state": "factory batches leaking shared state",
    "slow_tests_unmarked": "slow tests not marked with @pytest.mark.slow",
    "real_email_backend": "real email backend configured for tests",
    "coverage_not_enforced": "coverage configured without a fail-under gate",
}
_ANTI_CHECKS = {
    "test_after_implementation": _test_after_implementation,
    "missing_db_fixture": _missing_db_fixture,
    "factory_leak_state": _factory_leak_state,
    "slow_tests_unmarked": _slow_tests_unmarked,
    "real_email_backend": _real_email_backend,
    "coverage_not_enforced": _coverage_not_enforced,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower()
    signals = {
        AREA_TDD: ("tdd", "red-green-refactor", "test first", "test-first"),
        AREA_SETUP: ("pytest-django", "test setup", "conftest", "test settings", "fixture"),
        AREA_FACTORIES: ("factory_boy", "factory", "factories", "subfactory"),
        AREA_MODEL_TESTS: ("model test", "model testing", "manager test"),
        AREA_API_TESTS: ("api test", "drf", "apiclient", "view test", "endpoint test"),
        AREA_COVERAGE: ("coverage", "cov", "pytest-cov", "coverage threshold"),
    }
    for area in (AREA_TDD, AREA_SETUP, AREA_FACTORIES, AREA_MODEL_TESTS, AREA_API_TESTS, AREA_COVERAGE):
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


def django_tdd_patterns_tdd_workflow_decision(ok: bool) -> dict:
    """Decide the tdd_workflow decision.

    Grounded in the django_tdd_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"tdd_workflow": bool, "reason": str}``.
    """
    if ok:
        return {"tdd_workflow": True, "reason": "Write a failing test first, implement to green, then refactor"}
    return {"tdd_workflow": False, "reason": "the tdd_workflow idiom is not satisfied"}
def django_tdd_patterns_test_setup_decision(ok: bool) -> dict:
    """Decide the test_setup decision.

    Grounded in the django_tdd_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"test_setup": bool, "reason": str}``.
    """
    if ok:
        return {"test_setup": True, "reason": "Configure pytest-django with test settings, in-memory DB, and fixtures"}
    return {"test_setup": False, "reason": "the test_setup idiom is not satisfied"}
def django_tdd_patterns_factories_decision(ok: bool) -> dict:
    """Decide the factories decision.

    Grounded in the django_tdd_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"factories": bool, "reason": str}``.
    """
    if ok:
        return {"factories": True, "reason": "Build reusable model factories with sequences and subfactories"}
    return {"factories": False, "reason": "the factories idiom is not satisfied"}
def django_tdd_patterns_model_tests_decision(ok: bool) -> dict:
    """Decide the model_tests decision.

    Grounded in the django_tdd_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"model_tests": bool, "reason": str}``.
    """
    if ok:
        return {"model_tests": True, "reason": "Test model creation, validation, and managers with the db fixture"}
    return {"model_tests": False, "reason": "the model_tests idiom is not satisfied"}
def django_tdd_patterns_api_tests_decision(ok: bool) -> dict:
    """Decide the api_tests decision.

    Grounded in the django_tdd_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"api_tests": bool, "reason": str}``.
    """
    if ok:
        return {"api_tests": True, "reason": "Test DRF endpoints with APIClient and force_authenticate"}
    return {"api_tests": False, "reason": "the api_tests idiom is not satisfied"}
def django_tdd_patterns_coverage_decision(ok: bool) -> dict:
    """Decide the coverage decision.

    Grounded in the django_tdd_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"coverage": bool, "reason": str}``.
    """
    if ok:
        return {"coverage": True, "reason": "Measure coverage with pytest-cov and enforce a threshold"}
    return {"coverage": False, "reason": "the coverage idiom is not satisfied"}
def django_tdd_patterns_anti_test_after_implementation_decision(clean: bool) -> dict:
    """Decide the django_tdd_patterns anti-test_after_implementation decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: tests written without a failing-first assertion"}
    return {"clean": False, "reason": "anti-pattern present: tests written without a failing-first assertion"}
def django_tdd_patterns_anti_missing_db_fixture_decision(clean: bool) -> dict:
    """Decide the django_tdd_patterns anti-missing_db_fixture decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: DB-touching tests without the db fixture"}
    return {"clean": False, "reason": "anti-pattern present: DB-touching tests without the db fixture"}
def django_tdd_patterns_anti_factory_leak_state_decision(clean: bool) -> dict:
    """Decide the django_tdd_patterns anti-factory_leak_state decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: factory batches leaking shared state"}
    return {"clean": False, "reason": "anti-pattern present: factory batches leaking shared state"}
def django_tdd_patterns_anti_slow_tests_unmarked_decision(clean: bool) -> dict:
    """Decide the django_tdd_patterns anti-slow_tests_unmarked decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: slow tests not marked with @pytest.mark.slow"}
    return {"clean": False, "reason": "anti-pattern present: slow tests not marked with @pytest.mark.slow"}
def django_tdd_patterns_anti_real_email_backend_decision(clean: bool) -> dict:
    """Decide the django_tdd_patterns anti-real_email_backend decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: real email backend configured for tests"}
    return {"clean": False, "reason": "anti-pattern present: real email backend configured for tests"}
def django_tdd_patterns_anti_coverage_not_enforced_decision(clean: bool) -> dict:
    """Decide the django_tdd_patterns anti-coverage_not_enforced decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: coverage configured without a fail-under gate"}
    return {"clean": False, "reason": "anti-pattern present: coverage configured without a fail-under gate"}


@dataclass(frozen=True)
class DjangoTddReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_django_tdd_code(code: str) -> DjangoTddReview:
    area = classify_pattern_area(code)
    return DjangoTddReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: DjangoTddReview) -> str:
    lines = ["# Django TDD Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
