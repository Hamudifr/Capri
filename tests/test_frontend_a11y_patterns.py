"""Tests for capri_runtime.frontend_a11y_patterns (S597)."""

import dataclasses

import pytest

from capri_runtime.frontend_a11y_patterns import (
    ANTI_PATTERNS, PATTERN_AREAS, AREA_ARIA, AREA_FORMS, AREA_FOCUS,
    AREA_KEYBOARD, AREA_MOTION, AREA_SEMANTIC, FrontendA11yReview,
    classify_pattern_area, detect_anti_pattern, format_review,
    review_frontend_a11y_code, select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("form controls with labels and errors", AREA_FORMS),
    ("semantic html with landmarks and headings", AREA_SEMANTIC),
    ("aria usage with role and attribute", AREA_ARIA),
    ("keyboard navigation with tab order", AREA_KEYBOARD),
    ("focus management with visible focus order", AREA_FOCUS),
    ("reduced motion preference respected", AREA_MOTION),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_form():
    assert classify_pattern_area("unrelated") == AREA_FORMS


@pytest.mark.parametrize("area", [AREA_ARIA, AREA_FORMS, AREA_FOCUS, AREA_KEYBOARD, AREA_MOTION, AREA_SEMANTIC])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_returns_default():
    assert select_idiom("nope") == select_idiom(AREA_FORMS)


@pytest.mark.parametrize("anti,code", [
    ("disconnected_label", "label detached from the input"),
    ("visual_only_error", "error only styled visually"),
    ("div_onclick", "div onclick handler for button"),
    ("aria_on_div", "div aria label attribute"),
    ("placeholder_label", "placeholder label used as the label"),
    ("no_reduced_motion", "ignore reduced motion preference"),
])
def test_detect_anti_pattern_finds_each(anti, code):
    assert anti in detect_anti_pattern(code)


@pytest.mark.parametrize("anti", list(ANTI_PATTERNS))
def test_detect_anti_pattern_false_negative(anti):
    trigger = {
        "disconnected_label": "label bound to input via for",
        "visual_only_error": "error announced to the user",
        "div_onclick": "button element used for click",
        "aria_on_div": "aria attribute on a button",
        "placeholder_label": "label text provided in markup",
        "no_reduced_motion": "reduced motion check applied",
    }[anti]
    assert anti not in detect_anti_pattern(trigger)


def test_review_fields_and_frozen():
    review = review_frontend_a11y_code("form controls with labels and errors")
    assert isinstance(review, FrontendA11yReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = AREA_MOTION


def test_review_clean_code_no_anti_patterns():
    review = review_frontend_a11y_code("label bound to input via for")
    assert review.anti_patterns == ()


def test_format_review_contains_fields():
    review = review_frontend_a11y_code("div onclick handler for button")
    text = format_review(review)
    assert "Frontend Accessibility Review" in text
    assert review.area in text
    assert "div_onclick" in text
