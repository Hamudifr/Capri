"""Tests for capri_runtime.liquid_glass_design_patterns (S615)."""

import dataclasses

import pytest

from capri_runtime.liquid_glass_design_patterns import (
    ANTI_PATTERNS,
    PATTERN_AREAS,
    LiquidGlassDesignReview,
    classify_pattern_area,
    detect_anti_pattern,
    format_review,
    review_liquid_glass_design_code,
    select_idiom,
    AREA_SWIFTUI,
    AREA_SHAPE,
    AREA_BUTTONS,
    AREA_CONTAINER,
    AREA_MORPHING,
    AREA_INTEGRATION
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("swiftui glass effect", AREA_SWIFTUI),
        ("shape and tint for the control", AREA_SHAPE),
        ("button styles with glassprominent", AREA_BUTTONS),
        ("container grouping of views", AREA_CONTAINER),
        ("morphing transitions with namespace", AREA_MORPHING),
        ("uikit and widgetkit integration", AREA_INTEGRATION),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_first_area():
    assert classify_pattern_area("unrelated") == AREA_SWIFTUI


@pytest.mark.parametrize("area", [AREA_SWIFTUI, AREA_SHAPE, AREA_BUTTONS, AREA_CONTAINER, AREA_MORPHING, AREA_INTEGRATION])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_returns_default():
    assert select_idiom("nope") == select_idiom(AREA_SWIFTUI)


@pytest.mark.parametrize("anti,code", [
    ("standalone_glass", "standalone glass without container and glass views not wrapped"),
        ("glass_overuse", "too many glass effects and glass nested too deep"),
        ("glass_everywhere", "glass on every view and glass applied everywhere"),
        ("clips_forgotten", "clips forgotten so clipstobounds missing and clips not set"),
        ("widget_accent_ignored", "accented rendering ignored so the widget tint broken"),
        ("opaque_background", "opaque background behind glass so the translucenty defeated"),
])
def test_detect_anti_pattern_finds_each(anti, code):
    assert anti in detect_anti_pattern(code)


@pytest.mark.parametrize("anti", list(ANTI_PATTERNS))
def test_detect_anti_pattern_false_negative(anti):
    trigger = {
        "standalone_glass": "wrap in a glasseffectcontainer so views are wrapped in a container",
                "glass_overuse": "limit the glass and reduce the nesting",
                "glass_everywhere": "reserve glass and apply glass only to interactive controls",
                "clips_forgotten": "set clipsToBounds true and enable clips",
                "widget_accent_ignored": "honor accented rendering and check the widget tint",
                "opaque_background": "use a translucent background with a transparent background",
    }[anti]
    assert anti not in detect_anti_pattern(trigger)


def test_review_fields_and_frozen():
    review = review_liquid_glass_design_code("swiftui glass effect")
    assert isinstance(review, LiquidGlassDesignReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = AREA_SWIFTUI


def test_format_review_contains_area_and_anti_patterns():
    review = review_liquid_glass_design_code("standalone glass without container and glass views not wrapped")
    out = format_review(review)
    assert "Liquid Glass Design Review" in out
    assert review.area in out
    for anti in review.anti_patterns:
        assert anti in out


def test_liquid_glass_design_patterns_swiftui_glass_decision():
    import capri_runtime.liquid_glass_design_patterns as m
    r1 = m.liquid_glass_design_patterns_swiftui_glass_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.liquid_glass_design_patterns_swiftui_glass_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_liquid_glass_design_patterns_shape_tint_decision():
    import capri_runtime.liquid_glass_design_patterns as m
    r1 = m.liquid_glass_design_patterns_shape_tint_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.liquid_glass_design_patterns_shape_tint_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_liquid_glass_design_patterns_button_styles_decision():
    import capri_runtime.liquid_glass_design_patterns as m
    r1 = m.liquid_glass_design_patterns_button_styles_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.liquid_glass_design_patterns_button_styles_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_liquid_glass_design_patterns_container_grouping_decision():
    import capri_runtime.liquid_glass_design_patterns as m
    r1 = m.liquid_glass_design_patterns_container_grouping_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.liquid_glass_design_patterns_container_grouping_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_liquid_glass_design_patterns_morphing_transitions_decision():
    import capri_runtime.liquid_glass_design_patterns as m
    r1 = m.liquid_glass_design_patterns_morphing_transitions_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.liquid_glass_design_patterns_morphing_transitions_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_liquid_glass_design_patterns_uikit_widgetkit_decision():
    import capri_runtime.liquid_glass_design_patterns as m
    r1 = m.liquid_glass_design_patterns_uikit_widgetkit_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.liquid_glass_design_patterns_uikit_widgetkit_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_liquid_glass_design_patterns_anti_standalone_glass_decision():
    import capri_runtime.liquid_glass_design_patterns as m
    r1 = m.liquid_glass_design_patterns_anti_standalone_glass_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.liquid_glass_design_patterns_anti_standalone_glass_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_liquid_glass_design_patterns_anti_glass_overuse_decision():
    import capri_runtime.liquid_glass_design_patterns as m
    r1 = m.liquid_glass_design_patterns_anti_glass_overuse_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.liquid_glass_design_patterns_anti_glass_overuse_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_liquid_glass_design_patterns_anti_glass_everywhere_decision():
    import capri_runtime.liquid_glass_design_patterns as m
    r1 = m.liquid_glass_design_patterns_anti_glass_everywhere_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.liquid_glass_design_patterns_anti_glass_everywhere_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_liquid_glass_design_patterns_anti_clips_forgotten_decision():
    import capri_runtime.liquid_glass_design_patterns as m
    r1 = m.liquid_glass_design_patterns_anti_clips_forgotten_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.liquid_glass_design_patterns_anti_clips_forgotten_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_liquid_glass_design_patterns_anti_widget_accent_ignored_decision():
    import capri_runtime.liquid_glass_design_patterns as m
    r1 = m.liquid_glass_design_patterns_anti_widget_accent_ignored_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.liquid_glass_design_patterns_anti_widget_accent_ignored_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_liquid_glass_design_patterns_anti_opaque_background_decision():
    import capri_runtime.liquid_glass_design_patterns as m
    r1 = m.liquid_glass_design_patterns_anti_opaque_background_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.liquid_glass_design_patterns_anti_opaque_background_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
