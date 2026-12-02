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
