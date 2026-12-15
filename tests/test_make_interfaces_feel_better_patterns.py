"""Tests for capri_runtime.make_interfaces_feel_better_patterns (S618)."""

import dataclasses

import pytest

from capri_runtime.make_interfaces_feel_better_patterns import (
    ANTI_PATTERNS,
    PATTERN_AREAS,
    MakeInterfacesFeelBetterReview,
    classify_pattern_area,
    detect_anti_pattern,
    format_review,
    review_make_interfaces_feel_better_code,
    select_idiom,
    AREA_RADIUS,
    AREA_ALIGNMENT,
    AREA_SHADOWS,
    AREA_WRAP,
    AREA_MOTION,
    AREA_HIT
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("radius alignment for nested surfaces", AREA_RADIUS),
        ("optical alignment of icons", AREA_ALIGNMENT),
        ("shadows and borders for depth", AREA_SHADOWS),
        ("text wrapping for headings", AREA_WRAP),
        ("motion design for transitions", AREA_MOTION),
        ("hit areas for controls", AREA_HIT),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_first_area():
    assert classify_pattern_area("unrelated") == AREA_RADIUS


@pytest.mark.parametrize("area", [AREA_RADIUS, AREA_ALIGNMENT, AREA_SHADOWS, AREA_WRAP, AREA_MOTION, AREA_HIT])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_returns_default():
    assert select_idiom("nope") == select_idiom(AREA_RADIUS)


@pytest.mark.parametrize("anti,code", [
    ("transition_all", "the css uses transition: all on the control"),
        ("will_change_all", "css will-change: all set on the element"),
        ("radius_mismatch", "same radius on parent and child so the radius mismatch"),
        ("tabular_nums_missing", "price numbers shift with no tabular nums"),
        ("hit_area_small", "hit area too small below 40 px with no hit area expansion"),
        ("outline_tinted", "outline tinted brand so the image outline brand palette"),
])
def test_detect_anti_pattern_finds_each(anti, code):
    assert anti in detect_anti_pattern(code)


@pytest.mark.parametrize("anti", list(ANTI_PATTERNS))
def test_detect_anti_pattern_false_negative(anti):
    trigger = {
        "transition_all": "set transition-property to explicit props",
                "will_change_all": "use will-change transform on the compositor",
                "radius_mismatch": "make the radius account for padding with a concentric radius",
                "tabular_nums_missing": "use tabular-nums and tabular numerals for the counter",
                "hit_area_small": "expand the hit area to a 40x40 hit",
                "outline_tinted": "use a neutral outline with a neutral border",
    }[anti]
    assert anti not in detect_anti_pattern(trigger)


def test_review_fields_and_frozen():
    review = review_make_interfaces_feel_better_code("radius alignment for nested surfaces")
    assert isinstance(review, MakeInterfacesFeelBetterReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = AREA_RADIUS


def test_format_review_contains_area_and_anti_patterns():
    review = review_make_interfaces_feel_better_code("the css uses transition: all on the control")
    out = format_review(review)
    assert "Make Interfaces Feel Better Review" in out
    assert review.area in out
    for anti in review.anti_patterns:
        assert anti in out


def test_make_interfaces_feel_better_patterns_radius_alignment_decision():
    import capri_runtime.make_interfaces_feel_better_patterns as m
    r1 = m.make_interfaces_feel_better_patterns_radius_alignment_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.make_interfaces_feel_better_patterns_radius_alignment_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_make_interfaces_feel_better_patterns_optical_alignment_decision():
    import capri_runtime.make_interfaces_feel_better_patterns as m
    r1 = m.make_interfaces_feel_better_patterns_optical_alignment_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.make_interfaces_feel_better_patterns_optical_alignment_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_make_interfaces_feel_better_patterns_shadows_borders_decision():
    import capri_runtime.make_interfaces_feel_better_patterns as m
    r1 = m.make_interfaces_feel_better_patterns_shadows_borders_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.make_interfaces_feel_better_patterns_shadows_borders_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_make_interfaces_feel_better_patterns_text_wrapping_decision():
    import capri_runtime.make_interfaces_feel_better_patterns as m
    r1 = m.make_interfaces_feel_better_patterns_text_wrapping_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.make_interfaces_feel_better_patterns_text_wrapping_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_make_interfaces_feel_better_patterns_motion_design_decision():
    import capri_runtime.make_interfaces_feel_better_patterns as m
    r1 = m.make_interfaces_feel_better_patterns_motion_design_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.make_interfaces_feel_better_patterns_motion_design_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_make_interfaces_feel_better_patterns_hit_areas_decision():
    import capri_runtime.make_interfaces_feel_better_patterns as m
    r1 = m.make_interfaces_feel_better_patterns_hit_areas_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.make_interfaces_feel_better_patterns_hit_areas_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_make_interfaces_feel_better_patterns_anti_transition_all_decision():
    import capri_runtime.make_interfaces_feel_better_patterns as m
    r1 = m.make_interfaces_feel_better_patterns_anti_transition_all_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.make_interfaces_feel_better_patterns_anti_transition_all_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_make_interfaces_feel_better_patterns_anti_will_change_all_decision():
    import capri_runtime.make_interfaces_feel_better_patterns as m
    r1 = m.make_interfaces_feel_better_patterns_anti_will_change_all_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.make_interfaces_feel_better_patterns_anti_will_change_all_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_make_interfaces_feel_better_patterns_anti_radius_mismatch_decision():
    import capri_runtime.make_interfaces_feel_better_patterns as m
    r1 = m.make_interfaces_feel_better_patterns_anti_radius_mismatch_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.make_interfaces_feel_better_patterns_anti_radius_mismatch_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_make_interfaces_feel_better_patterns_anti_tabular_nums_missing_decision():
    import capri_runtime.make_interfaces_feel_better_patterns as m
    r1 = m.make_interfaces_feel_better_patterns_anti_tabular_nums_missing_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.make_interfaces_feel_better_patterns_anti_tabular_nums_missing_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_make_interfaces_feel_better_patterns_anti_hit_area_small_decision():
    import capri_runtime.make_interfaces_feel_better_patterns as m
    r1 = m.make_interfaces_feel_better_patterns_anti_hit_area_small_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.make_interfaces_feel_better_patterns_anti_hit_area_small_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_make_interfaces_feel_better_patterns_anti_outline_tinted_decision():
    import capri_runtime.make_interfaces_feel_better_patterns as m
    r1 = m.make_interfaces_feel_better_patterns_anti_outline_tinted_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.make_interfaces_feel_better_patterns_anti_outline_tinted_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
