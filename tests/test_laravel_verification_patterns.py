"""Tests for capri_runtime.laravel_verification_patterns (S449)."""

import dataclasses

import pytest

from capri_runtime.laravel_verification_patterns import (
    AREA_DEPLOY, AREA_ENV, AREA_LINT, AREA_MIGRATIONS, AREA_SECURITY,
    AREA_TESTS, ANTI_PATTERNS, PATTERN_AREAS, LaravelVerificationReview,
    classify_pattern_area, detect_anti_pattern, format_review,
    review_laravel_verification_code, select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("environment check php composer", AREA_ENV),
    ("pint phpstan static analysis", AREA_LINT),
    ("artisan test coverage", AREA_TESTS),
    ("composer audit security", AREA_SECURITY),
    ("migration rollback review", AREA_MIGRATIONS),
    ("deploy readiness cache queue", AREA_DEPLOY),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_env():
    assert classify_pattern_area("unrelated") == AREA_ENV


@pytest.mark.parametrize("area", [AREA_ENV, AREA_LINT, AREA_TESTS, AREA_SECURITY, AREA_MIGRATIONS, AREA_DEPLOY])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_detect_app_debug_enabled():
    code = "# production\nAPP_DEBUG = true\n"
    assert "app_debug_enabled" in detect_anti_pattern(code)


def test_detect_missing_static_analysis():
    code = "phpstan\nstatic analysis\n"
    assert "missing_static_analysis" in detect_anti_pattern(code)


def test_detect_vulnerable_dependencies():
    code = "composer audit\n# vulnerable cve found\n"
    assert "vulnerable_dependencies" in detect_anti_pattern(code)


def test_detect_destructive_migration():
    code = "migrate\n// drops the users table\n$table->drop('users');\n"
    assert "destructive_migration" in detect_anti_pattern(code)


def test_detect_cache_not_warmed():
    code = "production deploy\nphp artisan config:cache\n"
    assert "cache_not_warmed" in detect_anti_pattern(code)


def test_detect_queue_not_configured():
    code = "production release\nqueue worker not running\n"
    assert "queue_not_configured" in detect_anti_pattern(code)


def test_detect_clean():
    code = "php artisan test\nphpstan analyse\n"
    assert detect_anti_pattern(code) == []


def test_review_and_format():
    review = review_laravel_verification_code("APP_DEBUG = true")
    assert isinstance(review, LaravelVerificationReview)
    assert review.idiom == select_idiom(review.area)
    out = format_review(review)
    assert "# Laravel Verification Review" in out


def test_review_dataclass_is_frozen():
    review = review_laravel_verification_code("x = 1")
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = "other"


def test_anti_pattern_names_are_keys():
    for name in detect_anti_pattern("x = 1"):
        assert name in ANTI_PATTERNS


def test_laravel_verification_patterns_environment_check_decision():
    import capri_runtime.laravel_verification_patterns as m
    r1 = m.laravel_verification_patterns_environment_check_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.laravel_verification_patterns_environment_check_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_laravel_verification_patterns_lint_static_decision():
    import capri_runtime.laravel_verification_patterns as m
    r1 = m.laravel_verification_patterns_lint_static_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.laravel_verification_patterns_lint_static_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_laravel_verification_patterns_tests_coverage_decision():
    import capri_runtime.laravel_verification_patterns as m
    r1 = m.laravel_verification_patterns_tests_coverage_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.laravel_verification_patterns_tests_coverage_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_laravel_verification_patterns_security_deps_decision():
    import capri_runtime.laravel_verification_patterns as m
    r1 = m.laravel_verification_patterns_security_deps_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.laravel_verification_patterns_security_deps_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_laravel_verification_patterns_migrations_decision():
    import capri_runtime.laravel_verification_patterns as m
    r1 = m.laravel_verification_patterns_migrations_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.laravel_verification_patterns_migrations_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_laravel_verification_patterns_deploy_readiness_decision():
    import capri_runtime.laravel_verification_patterns as m
    r1 = m.laravel_verification_patterns_deploy_readiness_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.laravel_verification_patterns_deploy_readiness_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_laravel_verification_patterns_anti_app_debug_enabled_decision():
    import capri_runtime.laravel_verification_patterns as m
    r1 = m.laravel_verification_patterns_anti_app_debug_enabled_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.laravel_verification_patterns_anti_app_debug_enabled_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_laravel_verification_patterns_anti_missing_static_analysis_decision():
    import capri_runtime.laravel_verification_patterns as m
    r1 = m.laravel_verification_patterns_anti_missing_static_analysis_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.laravel_verification_patterns_anti_missing_static_analysis_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_laravel_verification_patterns_anti_vulnerable_dependencies_decision():
    import capri_runtime.laravel_verification_patterns as m
    r1 = m.laravel_verification_patterns_anti_vulnerable_dependencies_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.laravel_verification_patterns_anti_vulnerable_dependencies_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_laravel_verification_patterns_anti_destructive_migration_decision():
    import capri_runtime.laravel_verification_patterns as m
    r1 = m.laravel_verification_patterns_anti_destructive_migration_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.laravel_verification_patterns_anti_destructive_migration_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_laravel_verification_patterns_anti_cache_not_warmed_decision():
    import capri_runtime.laravel_verification_patterns as m
    r1 = m.laravel_verification_patterns_anti_cache_not_warmed_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.laravel_verification_patterns_anti_cache_not_warmed_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_laravel_verification_patterns_anti_queue_not_configured_decision():
    import capri_runtime.laravel_verification_patterns as m
    r1 = m.laravel_verification_patterns_anti_queue_not_configured_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.laravel_verification_patterns_anti_queue_not_configured_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
