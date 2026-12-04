"""Tests for capri_runtime.django_tdd_patterns (S446)."""

import dataclasses

import pytest

from capri_runtime.django_tdd_patterns import (
    AREA_API_TESTS, AREA_COVERAGE, AREA_FACTORIES, AREA_MODEL_TESTS,
    AREA_SETUP, AREA_TDD, ANTI_PATTERNS, PATTERN_AREAS,
    DjangoTddReview, classify_pattern_area, detect_anti_pattern,
    format_review, review_django_tdd_code, select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


def test_all_areas_covered_in_pattern_areas():
    for area in (AREA_TDD, AREA_SETUP, AREA_FACTORIES, AREA_MODEL_TESTS, AREA_API_TESTS, AREA_COVERAGE):
        assert area in PATTERN_AREAS


@pytest.mark.parametrize("concern,expected", [
    ("tdd red-green-refactor workflow", AREA_TDD),
    ("pytest-django test setup", AREA_SETUP),
    ("factory_boy model factories", AREA_FACTORIES),
    ("model and manager tests", AREA_MODEL_TESTS),
    ("DRF API endpoint tests", AREA_API_TESTS),
    ("coverage threshold", AREA_COVERAGE),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_tdd():
    assert classify_pattern_area("something unrelated") == AREA_TDD


def test_classify_is_case_insensitive():
    assert classify_pattern_area("FACTORY_BOY MODEL FACTORIES") == AREA_FACTORIES


@pytest.mark.parametrize("area", [AREA_TDD, AREA_SETUP, AREA_FACTORIES, AREA_MODEL_TESTS, AREA_API_TESTS, AREA_COVERAGE])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_default():
    assert select_idiom("nonexistent") == select_idiom(AREA_TDD)


def test_detect_anti_pattern_clean():
    code = (
        "@pytest.mark.django_db\n"
        "def test_create(db):\n"
        "    assert User.objects.count() == 1\n"
    )
    assert detect_anti_pattern(code) == []


def test_detect_test_after_implementation():
    code = "def test_create():\n    user = User(name='x')\n    return user\n"
    assert "test_after_implementation" in detect_anti_pattern(code)


def test_detect_missing_db_fixture():
    code = "def test_count():\n    Products.objects.create(name='a')\n    assert True\n"
    assert "missing_db_fixture" in detect_anti_pattern(code)


def test_detect_real_email_backend():
    code = "EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'\n"
    assert "real_email_backend" in detect_anti_pattern(code)


def test_detect_coverage_not_enforced():
    code = "[pytest]\naddopts = --cov=myapp --cov-report=term\n"
    assert "coverage_not_enforced" in detect_anti_pattern(code)


def test_detect_slow_tests_unmarked():
    code = "def test_slow():\n    import time; time.sleep(5)\n    assert True\n"
    assert "slow_tests_unmarked" in detect_anti_pattern(code)


def test_anti_pattern_names_are_keys():
    for name in detect_anti_pattern("x = 1"):
        assert name in ANTI_PATTERNS


def test_review_django_tdd_code():
    code = "def test_x():\n    User.objects.create(name='a')\n"
    review = review_django_tdd_code(code)
    assert isinstance(review, DjangoTddReview)
    assert review.area == AREA_TDD
    assert isinstance(review.anti_patterns, tuple)
    assert review.idiom == select_idiom(review.area)


def test_review_dataclass_is_frozen():
    review = review_django_tdd_code("x = 1")
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = "other"


def test_format_review_renders():
    review = review_django_tdd_code("x = 1")
    out = format_review(review)
    assert "# Django TDD Review" in out
    assert review.area in out
    assert "anti-patterns" in out


def test_django_tdd_patterns_tdd_workflow_decision():
    import capri_runtime.django_tdd_patterns as m
    r1 = m.django_tdd_patterns_tdd_workflow_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.django_tdd_patterns_tdd_workflow_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_django_tdd_patterns_test_setup_decision():
    import capri_runtime.django_tdd_patterns as m
    r1 = m.django_tdd_patterns_test_setup_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.django_tdd_patterns_test_setup_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_django_tdd_patterns_factories_decision():
    import capri_runtime.django_tdd_patterns as m
    r1 = m.django_tdd_patterns_factories_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.django_tdd_patterns_factories_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_django_tdd_patterns_model_tests_decision():
    import capri_runtime.django_tdd_patterns as m
    r1 = m.django_tdd_patterns_model_tests_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.django_tdd_patterns_model_tests_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_django_tdd_patterns_api_tests_decision():
    import capri_runtime.django_tdd_patterns as m
    r1 = m.django_tdd_patterns_api_tests_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.django_tdd_patterns_api_tests_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_django_tdd_patterns_coverage_decision():
    import capri_runtime.django_tdd_patterns as m
    r1 = m.django_tdd_patterns_coverage_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.django_tdd_patterns_coverage_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_django_tdd_patterns_anti_test_after_implementation_decision():
    import capri_runtime.django_tdd_patterns as m
    r1 = m.django_tdd_patterns_anti_test_after_implementation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.django_tdd_patterns_anti_test_after_implementation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_django_tdd_patterns_anti_missing_db_fixture_decision():
    import capri_runtime.django_tdd_patterns as m
    r1 = m.django_tdd_patterns_anti_missing_db_fixture_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.django_tdd_patterns_anti_missing_db_fixture_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_django_tdd_patterns_anti_factory_leak_state_decision():
    import capri_runtime.django_tdd_patterns as m
    r1 = m.django_tdd_patterns_anti_factory_leak_state_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.django_tdd_patterns_anti_factory_leak_state_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_django_tdd_patterns_anti_slow_tests_unmarked_decision():
    import capri_runtime.django_tdd_patterns as m
    r1 = m.django_tdd_patterns_anti_slow_tests_unmarked_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.django_tdd_patterns_anti_slow_tests_unmarked_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_django_tdd_patterns_anti_real_email_backend_decision():
    import capri_runtime.django_tdd_patterns as m
    r1 = m.django_tdd_patterns_anti_real_email_backend_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.django_tdd_patterns_anti_real_email_backend_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_django_tdd_patterns_anti_coverage_not_enforced_decision():
    import capri_runtime.django_tdd_patterns as m
    r1 = m.django_tdd_patterns_anti_coverage_not_enforced_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.django_tdd_patterns_anti_coverage_not_enforced_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
