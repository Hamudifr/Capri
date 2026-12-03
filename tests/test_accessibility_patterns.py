"""Tests for capri_runtime.accessibility_patterns (S560)."""

import dataclasses

import pytest

from capri_runtime.accessibility_patterns import (
    ANTI_PATTERNS, PATTERN_AREAS, AREA_AUDIT, AREA_OPERABLE, AREA_PERCEIVABLE,
    AREA_ROBUST, AREA_ROLE, AREA_UNDERSTANDABLE,
    AccessibilityReview, classify_pattern_area, detect_anti_pattern, format_review,
    review_accessibility_code, select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("semantic native element role", AREA_ROLE),
    ("contrast and reflow checks", AREA_PERCEIVABLE),
    ("keyboard focus target size", AREA_OPERABLE),
    ("error messages and navigation", AREA_UNDERSTANDABLE),
    ("aria live regions for assistive technology", AREA_ROBUST),
    ("wcag compliance audit", AREA_AUDIT),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_role():
    assert classify_pattern_area("unrelated") == AREA_ROLE


@pytest.mark.parametrize("area", [AREA_AUDIT, AREA_OPERABLE, AREA_PERCEIVABLE, AREA_ROBUST, AREA_ROLE, AREA_UNDERSTANDABLE])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_returns_default():
    assert select_idiom("nope") == select_idiom(AREA_ROLE)


@pytest.mark.parametrize("anti,code", [
    ("div_button", "div onclick handler without keyboard support"),
    ("color_only_meaning", "error indicated only with color and no text"),
    ("uncontained_modal_focus", "modal with no focus trap for keyboard users"),
    ("redundant_alt_text", "alt text image of a chart"),
    ("missing_target_size", "button target size below 24 px"),
    ("skipped_focus_check", "no focus check performed"),
])
def test_detect_anti_pattern_finds_each(anti, code):
    assert anti in detect_anti_pattern(code)


@pytest.mark.parametrize("anti", list(ANTI_PATTERNS))
def test_detect_anti_pattern_false_negative(anti):
    trigger = {
        "div_button": "div role button with keyboard support added",
        "color_only_meaning": "error with text message added",
        "uncontained_modal_focus": "modal with focus trapped and escape closes it",
        "redundant_alt_text": "alt text describes the function",
        "missing_target_size": "target size verified at 24x24",
        "skipped_focus_check": "focus indicator visible and checked",
    }[anti]
    assert anti not in detect_anti_pattern(trigger)


def test_review_fields_and_frozen():
    review = review_accessibility_code("semantic native element role")
    assert isinstance(review, AccessibilityReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = AREA_AUDIT


def test_review_clean_code_no_anti_patterns():
    review = review_accessibility_code("div role button with keyboard support added")
    assert review.anti_patterns == ()


def test_format_review_contains_fields():
    review = review_accessibility_code("no focus check performed")
    text = format_review(review)
    assert "Accessibility Review" in text
    assert review.area in text
    assert "skipped_focus_check" in text
