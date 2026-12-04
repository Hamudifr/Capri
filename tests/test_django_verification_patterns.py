"""Tests for capri_runtime.django_verification_patterns (S447)."""

import dataclasses

import pytest

from capri_runtime.django_verification_patterns import (
    AREA_CONFIG, AREA_DIFF, AREA_ENV, AREA_LINT, AREA_MIGRATIONS, AREA_SECURITY,
    AREA_TESTS, ANTI_PATTERNS, PATTERN_AREAS, DjangoVerificationReview,
    classify_pattern_area, detect_anti_pattern, format_review,
    review_django_verification_code, select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 7
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("environment check python version", AREA_ENV),
    ("mypy and ruff lint", AREA_LINT),
    ("migration creation and apply", AREA_MIGRATIONS),
    ("pytest coverage", AREA_TESTS),
    ("security scans pip-audit", AREA_SECURITY),
    ("config review settings", AREA_CONFIG),
    ("diff review staged", AREA_DIFF),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_env():
    assert classify_pattern_area("unrelated") == AREA_ENV


@pytest.mark.parametrize("area", [
    AREA_ENV, AREA_LINT, AREA_MIGRATIONS, AREA_TESTS, AREA_SECURITY, AREA_CONFIG, AREA_DIFF,
])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_detect_debug_in_production_config():
    code = "# production settings\nDEBUG = True\n"
    assert "debug_in_production_config" in detect_anti_pattern(code)


def test_detect_unapplied_migrations():
    code = "manage.py showmigrations\n# unapplied migrations pending\n"
    assert "unapplied_migrations" in detect_anti_pattern(code)


def test_detect_missing_coverage_gate():
    code = "pytest --cov=myapp\ncoverage run\n"
    assert "missing_coverage_gate" in detect_anti_pattern(code)


def test_detect_vulnerable_dependencies():
    code = "pip-audit\n# vulnerable cve found\n"
    assert "vulnerable_dependencies" in detect_anti_pattern(code)


def test_detect_hardcoded_secrets_in_diff():
    code = "git diff\nsecret = 'abcdef123456'\n"
    assert "hardcoded_secrets_in_diff" in detect_anti_pattern(code)


def test_detect_debug_statements_left():
    code = "diff staged\nimport pdb\npdb.set_trace()\n"
    assert "debug_statements_left" in detect_anti_pattern(code)


def test_detect_clean():
    code = "manage.py check\n# clean\n"
    assert detect_anti_pattern(code) == []


def test_review_and_format():
    review = review_django_verification_code("DEBUG = True")
    assert isinstance(review, DjangoVerificationReview)
    assert review.idiom == select_idiom(review.area)
    out = format_review(review)
    assert "# Django Verification Review" in out


def test_review_dataclass_is_frozen():
    review = review_django_verification_code("x = 1")
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = "other"


def test_anti_pattern_names_are_keys():
    for name in detect_anti_pattern("x = 1"):
        assert name in ANTI_PATTERNS


def test_django_verification_patterns_environment_check_decision():
    import capri_runtime.django_verification_patterns as m
    r1 = m.django_verification_patterns_environment_check_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.django_verification_patterns_environment_check_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_django_verification_patterns_lint_format_decision():
    import capri_runtime.django_verification_patterns as m
    r1 = m.django_verification_patterns_lint_format_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.django_verification_patterns_lint_format_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_django_verification_patterns_migrations_decision():
    import capri_runtime.django_verification_patterns as m
    r1 = m.django_verification_patterns_migrations_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.django_verification_patterns_migrations_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_django_verification_patterns_tests_coverage_decision():
    import capri_runtime.django_verification_patterns as m
    r1 = m.django_verification_patterns_tests_coverage_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.django_verification_patterns_tests_coverage_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_django_verification_patterns_security_scan_decision():
    import capri_runtime.django_verification_patterns as m
    r1 = m.django_verification_patterns_security_scan_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.django_verification_patterns_security_scan_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_django_verification_patterns_config_review_decision():
    import capri_runtime.django_verification_patterns as m
    r1 = m.django_verification_patterns_config_review_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.django_verification_patterns_config_review_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_django_verification_patterns_diff_review_decision():
    import capri_runtime.django_verification_patterns as m
    r1 = m.django_verification_patterns_diff_review_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.django_verification_patterns_diff_review_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_django_verification_patterns_anti_debug_in_production_config_decision():
    import capri_runtime.django_verification_patterns as m
    r1 = m.django_verification_patterns_anti_debug_in_production_config_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.django_verification_patterns_anti_debug_in_production_config_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_django_verification_patterns_anti_unapplied_migrations_decision():
    import capri_runtime.django_verification_patterns as m
    r1 = m.django_verification_patterns_anti_unapplied_migrations_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.django_verification_patterns_anti_unapplied_migrations_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_django_verification_patterns_anti_missing_coverage_gate_decision():
    import capri_runtime.django_verification_patterns as m
    r1 = m.django_verification_patterns_anti_missing_coverage_gate_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.django_verification_patterns_anti_missing_coverage_gate_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_django_verification_patterns_anti_vulnerable_dependencies_decision():
    import capri_runtime.django_verification_patterns as m
    r1 = m.django_verification_patterns_anti_vulnerable_dependencies_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.django_verification_patterns_anti_vulnerable_dependencies_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_django_verification_patterns_anti_hardcoded_secrets_in_diff_decision():
    import capri_runtime.django_verification_patterns as m
    r1 = m.django_verification_patterns_anti_hardcoded_secrets_in_diff_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.django_verification_patterns_anti_hardcoded_secrets_in_diff_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_django_verification_patterns_anti_debug_statements_left_decision():
    import capri_runtime.django_verification_patterns as m
    r1 = m.django_verification_patterns_anti_debug_statements_left_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.django_verification_patterns_anti_debug_statements_left_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_django_verification_patterns_anti_missing_type_hints_decision():
    import capri_runtime.django_verification_patterns as m
    r1 = m.django_verification_patterns_anti_missing_type_hints_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.django_verification_patterns_anti_missing_type_hints_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
