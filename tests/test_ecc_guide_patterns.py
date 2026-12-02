"""Tests for capri_runtime.ecc_guide_patterns (S498)."""

import dataclasses

import pytest

from capri_runtime.ecc_guide_patterns import (
    AREA_SOURCE, AREA_SURFACE, AREA_NAVIGATE, AREA_INSTALL, AREA_STYLE, AREA_ONBOARD,
    ANTI_PATTERNS, PATTERN_AREAS, EccGuideReview, classify_pattern_area,
    detect_anti_pattern, format_review, review_ecc_guide_code, select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("live source", AREA_SOURCE),
    ("surface map", AREA_SURFACE),
    ("navigation", AREA_NAVIGATE),
    ("install guidance", AREA_INSTALL),
    ("response style", AREA_STYLE),
    ("onboarding", AREA_ONBOARD),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_source():
    assert classify_pattern_area("unrelated") == AREA_SOURCE


@pytest.mark.parametrize("area", [AREA_SOURCE, AREA_SURFACE, AREA_NAVIGATE, AREA_INSTALL, AREA_STYLE, AREA_ONBOARD])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_detect_memory_answer():
    code = "answer the ECC question from memory\n"
    assert "memory_answer" in detect_anti_pattern(code)


def test_detect_full_catalog_dump():
    code = "dump the full catalog of all skills\n"
    assert "full_catalog_dump" in detect_anti_pattern(code)


def test_detect_catalog_instead_of_skill():
    code = "recommend the slash command over everything\n"
    assert "catalog_instead_of_skill" in detect_anti_pattern(code)


def test_detect_unmanaged_install():
    code = "install by copying files manually\n"
    assert "unmanaged_install" in detect_anti_pattern(code)


def test_detect_unverified_component():
    code = "the component exists\n"
    assert "unverified_component" in detect_anti_pattern(code)


def test_detect_stale_catalog():
    code = "the hardcoded catalog counts are stale\n"
    assert "stale_catalog" in detect_anti_pattern(code)


def test_detect_retired_shim():
    code = "use the retired command shim\n"
    assert "retired_shim" in detect_anti_pattern(code)


def test_detect_claim_without_check():
    code = "the skill supports this feature\n"
    assert "claim_without_check" in detect_anti_pattern(code)


def test_detect_clean():
    code = "inspect the current files; lead with the answer; use the managed installer\n"
    assert detect_anti_pattern(code) == []


def test_review_is_frozen_dataclass():
    review = review_ecc_guide_code("install guidance")
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = "other"
    assert review.area == AREA_INSTALL
    assert review.anti_patterns == ()


def test_format_review_renders_fields():
    review = review_ecc_guide_code("live source")
    text = format_review(review)
    assert "# ECC Guide Review" in text
    assert f"area: {AREA_SOURCE}" in text
    assert "idiom:" in text
