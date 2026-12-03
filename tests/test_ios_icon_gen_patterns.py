"""Tests for capri_runtime.ios_icon_gen_patterns (S607)."""

import dataclasses

import pytest

from capri_runtime.ios_icon_gen_patterns import (
    ANTI_PATTERNS,
    PATTERN_AREAS,
    IosIconGenReview,
    classify_pattern_area,
    detect_anti_pattern,
    format_review,
    review_ios_icon_gen_code,
    select_idiom,
    AREA_SOURCE,
    AREA_STYLE,
    AREA_SEARCH,
    AREA_GENERATION,
    AREA_VERIFICATION,
    AREA_INTEGRATION
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("source selection for icons", AREA_SOURCE),
        ("style match with the project", AREA_STYLE),
        ("icon search before generating", AREA_SEARCH),
        ("generation of the imageset", AREA_GENERATION),
        ("verification of the preview", AREA_VERIFICATION),
        ("integration into the asset catalog", AREA_INTEGRATION),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_first_area():
    assert classify_pattern_area("unrelated") == AREA_SOURCE


@pytest.mark.parametrize("area", [AREA_SOURCE, AREA_STYLE, AREA_SEARCH, AREA_GENERATION, AREA_VERIFICATION, AREA_INTEGRATION])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_returns_default():
    assert select_idiom("nope") == select_idiom(AREA_SOURCE)


@pytest.mark.parametrize("anti,code", [
    ("style_unchecked", "generate without checking style and skip style match"),
        ("default_colors", "default color used and the palette ignored for default tint"),
        ("wrong_sizes", "wrong sizes because size not checked"),
        ("verification_skipped", "commit without visual verification and no preview"),
        ("search_skipped", "generate without search and search skipped"),
        ("output_misplaced", "wrong output location with asset catalog skipped"),
])
def test_detect_anti_pattern_finds_each(anti, code):
    assert anti in detect_anti_pattern(code)


@pytest.mark.parametrize("anti", list(ANTI_PATTERNS))
def test_detect_anti_pattern_false_negative(anti):
    trigger = {
        "style_unchecked": "check existing style and match the style first",
                "default_colors": "use the palette and take the color from the project",
                "wrong_sizes": "verify the sizes and match the scale",
                "verification_skipped": "preview the @2x image and verify visually before commit",
                "search_skipped": "browse icons first and search before generating",
                "output_misplaced": "target the asset catalog and generate directly into it",
    }[anti]
    assert anti not in detect_anti_pattern(trigger)


def test_review_fields_and_frozen():
    review = review_ios_icon_gen_code("source selection for icons")
    assert isinstance(review, IosIconGenReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = AREA_SOURCE


def test_format_review_contains_area_and_anti_patterns():
    review = review_ios_icon_gen_code("generate without checking style and skip style match")
    out = format_review(review)
    assert "iOS Icon Gen Review" in out
    assert review.area in out
    for anti in review.anti_patterns:
        assert anti in out
