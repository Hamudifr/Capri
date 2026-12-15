"""Tests for capri_runtime.frontend_slides_patterns (S599)."""

import dataclasses

import pytest

from capri_runtime.frontend_slides_patterns import (
    ANTI_PATTERNS, PATTERN_AREAS, AREA_DENSITY, AREA_DELIVER, AREA_MODE,
    AREA_STYLE, AREA_VALIDATE, AREA_VIEWPORT, FrontendSlidesReview,
    classify_pattern_area, detect_anti_pattern, format_review,
    review_frontend_slides_code, select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("detect the presentation mode", AREA_MODE),
    ("discover style and brand assets", AREA_STYLE),
    ("viewport fit for 16:9", AREA_VIEWPORT),
    ("density limits for readability", AREA_DENSITY),
    ("validate the deck at 1920", AREA_VALIDATE),
    ("deliver the final slide deck", AREA_DELIVER),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_mode():
    assert classify_pattern_area("unrelated") == AREA_MODE


@pytest.mark.parametrize("area", [AREA_DENSITY, AREA_DELIVER, AREA_MODE, AREA_STYLE, AREA_VALIDATE, AREA_VIEWPORT])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_returns_default():
    assert select_idiom("nope") == select_idiom(AREA_MODE)


@pytest.mark.parametrize("anti,code", [
    ("scroll_in_slide", "scroll within a slide"),
    ("generic_gradient", "generic purple gradient default"),
    ("density_overflow", "density overflow clipping the text"),
    ("code_scroll", "code scroll inside slide"),
    ("fixed_height_boxes", "fixed height boxes overflow"),
    ("no_validate", "skip validation of overflow"),
])
def test_detect_anti_pattern_finds_each(anti, code):
    assert anti in detect_anti_pattern(code)


@pytest.mark.parametrize("anti", list(ANTI_PATTERNS))
def test_detect_anti_pattern_false_negative(anti):
    trigger = {
        "scroll_in_slide": "slide content sized to fit",
        "generic_gradient": "gradient from brand palette",
        "density_overflow": "density checked for overflow",
        "code_scroll": "code sized to fit the slide",
        "fixed_height_boxes": "boxes sized to content flow",
        "no_validate": "slides validated before delivery",
    }[anti]
    assert anti not in detect_anti_pattern(trigger)


def test_review_fields_and_frozen():
    review = review_frontend_slides_code("detect the presentation mode")
    assert isinstance(review, FrontendSlidesReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = AREA_DELIVER


def test_review_clean_code_no_anti_patterns():
    review = review_frontend_slides_code("slide content sized to fit")
    assert review.anti_patterns == ()


def test_format_review_contains_fields():
    review = review_frontend_slides_code("skip validation of overflow")
    text = format_review(review)
    assert "Frontend Slides Review" in text
    assert review.area in text
    assert "no_validate" in text


def test_frontend_slides_patterns_mode_detection_decision():
    import capri_runtime.frontend_slides_patterns as m
    r1 = m.frontend_slides_patterns_mode_detection_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.frontend_slides_patterns_mode_detection_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_frontend_slides_patterns_style_discovery_decision():
    import capri_runtime.frontend_slides_patterns as m
    r1 = m.frontend_slides_patterns_style_discovery_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.frontend_slides_patterns_style_discovery_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_frontend_slides_patterns_viewport_fit_decision():
    import capri_runtime.frontend_slides_patterns as m
    r1 = m.frontend_slides_patterns_viewport_fit_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.frontend_slides_patterns_viewport_fit_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_frontend_slides_patterns_density_limits_decision():
    import capri_runtime.frontend_slides_patterns as m
    r1 = m.frontend_slides_patterns_density_limits_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.frontend_slides_patterns_density_limits_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_frontend_slides_patterns_validation_decision():
    import capri_runtime.frontend_slides_patterns as m
    r1 = m.frontend_slides_patterns_validation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.frontend_slides_patterns_validation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_frontend_slides_patterns_delivery_decision():
    import capri_runtime.frontend_slides_patterns as m
    r1 = m.frontend_slides_patterns_delivery_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.frontend_slides_patterns_delivery_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_frontend_slides_patterns_anti_scroll_in_slide_decision():
    import capri_runtime.frontend_slides_patterns as m
    r1 = m.frontend_slides_patterns_anti_scroll_in_slide_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.frontend_slides_patterns_anti_scroll_in_slide_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_frontend_slides_patterns_anti_generic_gradient_decision():
    import capri_runtime.frontend_slides_patterns as m
    r1 = m.frontend_slides_patterns_anti_generic_gradient_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.frontend_slides_patterns_anti_generic_gradient_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_frontend_slides_patterns_anti_density_overflow_decision():
    import capri_runtime.frontend_slides_patterns as m
    r1 = m.frontend_slides_patterns_anti_density_overflow_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.frontend_slides_patterns_anti_density_overflow_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_frontend_slides_patterns_anti_code_scroll_decision():
    import capri_runtime.frontend_slides_patterns as m
    r1 = m.frontend_slides_patterns_anti_code_scroll_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.frontend_slides_patterns_anti_code_scroll_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_frontend_slides_patterns_anti_fixed_height_boxes_decision():
    import capri_runtime.frontend_slides_patterns as m
    r1 = m.frontend_slides_patterns_anti_fixed_height_boxes_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.frontend_slides_patterns_anti_fixed_height_boxes_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_frontend_slides_patterns_anti_no_validate_decision():
    import capri_runtime.frontend_slides_patterns as m
    r1 = m.frontend_slides_patterns_anti_no_validate_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.frontend_slides_patterns_anti_no_validate_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
