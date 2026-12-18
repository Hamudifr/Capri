"""Tests for capri_runtime.springboot_verification_patterns (S453)."""

import dataclasses

import pytest

from capri_runtime.springboot_verification_patterns import (
    AREA_API_TESTS, AREA_BUILD, AREA_DIFF, AREA_HOTSPOTS, AREA_INTEGRATION,
    AREA_SECURITY, AREA_STATIC, ANTI_PATTERNS, PATTERN_AREAS,
    SpringBootVerificationReview, classify_pattern_area, detect_anti_pattern,
    format_review, review_springboot_verification_code, select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 7
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("maven build check", AREA_BUILD),
    ("spotbugs pmd checkstyle", AREA_STATIC),
    ("testcontainers integration tests", AREA_INTEGRATION),
    ("mockmvc api tests", AREA_API_TESTS),
    ("owasp dependency-check security", AREA_SECURITY),
    ("jacoco hotspots coverage", AREA_HOTSPOTS),
    ("diff review staged", AREA_DIFF),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_build():
    assert classify_pattern_area("unrelated") == AREA_BUILD


@pytest.mark.parametrize("area", [
    AREA_BUILD, AREA_STATIC, AREA_INTEGRATION, AREA_API_TESTS, AREA_SECURITY, AREA_HOTSPOTS, AREA_DIFF,
])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_detect_debug_profile_in_prod():
    code = "# production\nspring.profiles.active=dev\n"
    assert "debug_profile_in_prod" in detect_anti_pattern(code)


def test_detect_static_analysis_skipped():
    code = "spotbugs\n-Dskip=true\n"
    assert "static_analysis_skipped" in detect_anti_pattern(code)


def test_detect_h2_instead_of_testcontainers():
    code = "@SpringBootTest\njdbc:h2:mem\n"
    assert "h2_instead_of_testcontainers" in detect_anti_pattern(code)


def test_detect_vulnerable_dependencies():
    code = "OWASP dependency-check\n// vulnerable cve found\n"
    assert "vulnerable_dependencies" in detect_anti_pattern(code)


def test_detect_hotspots_not_checked():
    code = "hotspot coverage\n// changed code\n"
    assert "hotspots_not_checked" in detect_anti_pattern(code)


def test_detect_security_ignored():
    code = "csrf permitAll\n"
    assert "security_ignored" in detect_anti_pattern(code)


def test_detect_clean():
    code = "mvn verify\nspotbugs:check\n"
    assert detect_anti_pattern(code) == []


def test_review_and_format():
    review = review_springboot_verification_code("spotbugs\n-Dskip=true")
    assert isinstance(review, SpringBootVerificationReview)
    assert review.idiom == select_idiom(review.area)
    out = format_review(review)
    assert "# Spring Boot Verification Review" in out


def test_review_dataclass_is_frozen():
    review = review_springboot_verification_code("x = 1")
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = "other"


def test_anti_pattern_names_are_keys():
    for name in detect_anti_pattern("x = 1"):
        assert name in ANTI_PATTERNS


def test_springboot_verification_patterns_build_check_decision():
    import capri_runtime.springboot_verification_patterns as m
    r1 = m.springboot_verification_patterns_build_check_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.springboot_verification_patterns_build_check_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_springboot_verification_patterns_static_analysis_decision():
    import capri_runtime.springboot_verification_patterns as m
    r1 = m.springboot_verification_patterns_static_analysis_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.springboot_verification_patterns_static_analysis_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_springboot_verification_patterns_integration_tests_decision():
    import capri_runtime.springboot_verification_patterns as m
    r1 = m.springboot_verification_patterns_integration_tests_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.springboot_verification_patterns_integration_tests_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_springboot_verification_patterns_api_tests_decision():
    import capri_runtime.springboot_verification_patterns as m
    r1 = m.springboot_verification_patterns_api_tests_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.springboot_verification_patterns_api_tests_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_springboot_verification_patterns_security_deps_decision():
    import capri_runtime.springboot_verification_patterns as m
    r1 = m.springboot_verification_patterns_security_deps_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.springboot_verification_patterns_security_deps_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_springboot_verification_patterns_hotspots_diff_decision():
    import capri_runtime.springboot_verification_patterns as m
    r1 = m.springboot_verification_patterns_hotspots_diff_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.springboot_verification_patterns_hotspots_diff_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_springboot_verification_patterns_diff_review_decision():
    import capri_runtime.springboot_verification_patterns as m
    r1 = m.springboot_verification_patterns_diff_review_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.springboot_verification_patterns_diff_review_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_springboot_verification_patterns_anti_debug_profile_in_prod_decision():
    import capri_runtime.springboot_verification_patterns as m
    r1 = m.springboot_verification_patterns_anti_debug_profile_in_prod_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.springboot_verification_patterns_anti_debug_profile_in_prod_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_springboot_verification_patterns_anti_static_analysis_skipped_decision():
    import capri_runtime.springboot_verification_patterns as m
    r1 = m.springboot_verification_patterns_anti_static_analysis_skipped_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.springboot_verification_patterns_anti_static_analysis_skipped_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_springboot_verification_patterns_anti_h2_instead_of_testcontainers_decision():
    import capri_runtime.springboot_verification_patterns as m
    r1 = m.springboot_verification_patterns_anti_h2_instead_of_testcontainers_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.springboot_verification_patterns_anti_h2_instead_of_testcontainers_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_springboot_verification_patterns_anti_vulnerable_dependencies_decision():
    import capri_runtime.springboot_verification_patterns as m
    r1 = m.springboot_verification_patterns_anti_vulnerable_dependencies_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.springboot_verification_patterns_anti_vulnerable_dependencies_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_springboot_verification_patterns_anti_hotspots_not_checked_decision():
    import capri_runtime.springboot_verification_patterns as m
    r1 = m.springboot_verification_patterns_anti_hotspots_not_checked_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.springboot_verification_patterns_anti_hotspots_not_checked_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_springboot_verification_patterns_anti_security_ignored_decision():
    import capri_runtime.springboot_verification_patterns as m
    r1 = m.springboot_verification_patterns_anti_security_ignored_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.springboot_verification_patterns_anti_security_ignored_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_springboot_verification_patterns_anti_missing_endpoint_tests_decision():
    import capri_runtime.springboot_verification_patterns as m
    r1 = m.springboot_verification_patterns_anti_missing_endpoint_tests_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.springboot_verification_patterns_anti_missing_endpoint_tests_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
