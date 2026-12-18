"""Tests for capri_runtime.quarkus_verification_patterns (S451)."""

import dataclasses

import pytest

from capri_runtime.quarkus_verification_patterns import (
    AREA_BUILD, AREA_CONFIG, AREA_COVERAGE, AREA_HEALTH, AREA_NATIVE,
    AREA_SECURITY, AREA_STATIC, ANTI_PATTERNS, PATTERN_AREAS,
    QuarkusVerificationReview, classify_pattern_area, detect_anti_pattern,
    format_review, review_quarkus_verification_code, select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 7
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("graalvm native image build", AREA_NATIVE),
    ("quarkus build check", AREA_BUILD),
    ("checkstyle pmd spotbugs", AREA_STATIC),
    ("jacoco coverage", AREA_COVERAGE),
    ("owasp dependency security", AREA_SECURITY),
    ("health check liveness", AREA_HEALTH),
    ("deploy config logging profile", AREA_CONFIG),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_build():
    assert classify_pattern_area("unrelated") == AREA_BUILD


@pytest.mark.parametrize("area", [
    AREA_BUILD, AREA_STATIC, AREA_COVERAGE, AREA_SECURITY, AREA_NATIVE, AREA_HEALTH, AREA_CONFIG,
])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_detect_debug_in_native():
    code = "native build\nquarkus.debug = true\n"
    assert "debug_in_native" in detect_anti_pattern(code)


def test_detect_missing_static_analysis():
    code = "checkstyle\npmd\nspotbugs\n"
    assert "missing_static_analysis" in detect_anti_pattern(code)


def test_detect_coverage_below_target():
    code = "coverage check\nthreshold\n"
    assert "coverage_below_target" in detect_anti_pattern(code)


def test_detect_vulnerable_dependencies():
    code = "OWASP dependency-check\n// vulnerable cve found\n"
    assert "vulnerable_dependencies" in detect_anti_pattern(code)


def test_detect_unverified_health_checks():
    code = "verify health\n/q/health\n"
    assert "unverified_health_checks" in detect_anti_pattern(code)


def test_detect_native_build_failure():
    code = "native:build\n// build failed\n"
    assert "native_build_failure" in detect_anti_pattern(code)


def test_detect_clean():
    code = "mvn verify\ncheckstyle:check\n"
    assert detect_anti_pattern(code) == []


def test_review_and_format():
    review = review_quarkus_verification_code("native build\nquarkus.debug = true")
    assert isinstance(review, QuarkusVerificationReview)
    assert review.idiom == select_idiom(review.area)
    out = format_review(review)
    assert "# Quarkus Verification Review" in out


def test_review_dataclass_is_frozen():
    review = review_quarkus_verification_code("x = 1")
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = "other"


def test_anti_pattern_names_are_keys():
    for name in detect_anti_pattern("x = 1"):
        assert name in ANTI_PATTERNS


def test_quarkus_verification_patterns_build_check_decision():
    import capri_runtime.quarkus_verification_patterns as m
    r1 = m.quarkus_verification_patterns_build_check_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.quarkus_verification_patterns_build_check_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_quarkus_verification_patterns_static_analysis_decision():
    import capri_runtime.quarkus_verification_patterns as m
    r1 = m.quarkus_verification_patterns_static_analysis_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.quarkus_verification_patterns_static_analysis_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_quarkus_verification_patterns_coverage_decision():
    import capri_runtime.quarkus_verification_patterns as m
    r1 = m.quarkus_verification_patterns_coverage_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.quarkus_verification_patterns_coverage_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_quarkus_verification_patterns_dependency_security_decision():
    import capri_runtime.quarkus_verification_patterns as m
    r1 = m.quarkus_verification_patterns_dependency_security_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.quarkus_verification_patterns_dependency_security_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_quarkus_verification_patterns_native_image_decision():
    import capri_runtime.quarkus_verification_patterns as m
    r1 = m.quarkus_verification_patterns_native_image_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.quarkus_verification_patterns_native_image_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_quarkus_verification_patterns_health_checks_decision():
    import capri_runtime.quarkus_verification_patterns as m
    r1 = m.quarkus_verification_patterns_health_checks_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.quarkus_verification_patterns_health_checks_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_quarkus_verification_patterns_deploy_config_decision():
    import capri_runtime.quarkus_verification_patterns as m
    r1 = m.quarkus_verification_patterns_deploy_config_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.quarkus_verification_patterns_deploy_config_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_quarkus_verification_patterns_anti_debug_in_native_decision():
    import capri_runtime.quarkus_verification_patterns as m
    r1 = m.quarkus_verification_patterns_anti_debug_in_native_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.quarkus_verification_patterns_anti_debug_in_native_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_quarkus_verification_patterns_anti_missing_static_analysis_decision():
    import capri_runtime.quarkus_verification_patterns as m
    r1 = m.quarkus_verification_patterns_anti_missing_static_analysis_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.quarkus_verification_patterns_anti_missing_static_analysis_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_quarkus_verification_patterns_anti_coverage_below_target_decision():
    import capri_runtime.quarkus_verification_patterns as m
    r1 = m.quarkus_verification_patterns_anti_coverage_below_target_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.quarkus_verification_patterns_anti_coverage_below_target_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_quarkus_verification_patterns_anti_vulnerable_dependencies_decision():
    import capri_runtime.quarkus_verification_patterns as m
    r1 = m.quarkus_verification_patterns_anti_vulnerable_dependencies_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.quarkus_verification_patterns_anti_vulnerable_dependencies_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_quarkus_verification_patterns_anti_unverified_health_checks_decision():
    import capri_runtime.quarkus_verification_patterns as m
    r1 = m.quarkus_verification_patterns_anti_unverified_health_checks_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.quarkus_verification_patterns_anti_unverified_health_checks_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_quarkus_verification_patterns_anti_missing_prod_config_decision():
    import capri_runtime.quarkus_verification_patterns as m
    r1 = m.quarkus_verification_patterns_anti_missing_prod_config_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.quarkus_verification_patterns_anti_missing_prod_config_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_quarkus_verification_patterns_anti_native_build_failure_decision():
    import capri_runtime.quarkus_verification_patterns as m
    r1 = m.quarkus_verification_patterns_anti_native_build_failure_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.quarkus_verification_patterns_anti_native_build_failure_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
