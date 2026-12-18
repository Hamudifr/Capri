"""Tests for capri_runtime.inherit_legacy_style_patterns (S604)."""

import dataclasses

import pytest

from capri_runtime.inherit_legacy_style_patterns import (
    ANTI_PATTERNS,
    PATTERN_AREAS,
    InheritLegacyStyleReview,
    classify_pattern_area,
    detect_anti_pattern,
    format_review,
    review_inherit_legacy_style_code,
    select_idiom,
    AREA_MODE,
    AREA_SCALE,
    AREA_SCAN,
    AREA_GRILL,
    AREA_RULES,
    AREA_HOOK
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("mode detection for legacy projects", AREA_MODE),
        ("scale measurement of the design", AREA_SCALE),
        ("dimension scan of the components", AREA_SCAN),
        ("conflict grilling about styles", AREA_GRILL),
        ("rules generation for the project", AREA_RULES),
        ("enforcement hook for lint", AREA_HOOK),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_first_area():
    assert classify_pattern_area("unrelated") == AREA_MODE


@pytest.mark.parametrize("area", [AREA_MODE, AREA_SCALE, AREA_SCAN, AREA_GRILL, AREA_RULES, AREA_HOOK])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_returns_default():
    assert select_idiom("nope") == select_idiom(AREA_MODE)


@pytest.mark.parametrize("anti,code", [
    ("scale_skipped", "scan without tier so no file count taken"),
        ("questions_stacked", "questions stacked with all questions then answer"),
        ("rules_overwritten", "overwrite old rules and skip the evolution log"),
        ("hard_hook_default", "hard hook default so hook enforced by default blocks save"),
        ("stack_quality_judged", "style quality evaluated on the syntax of the stack"),
        ("bugs_copied", "bugs copied and copy bugs inherited"),
])
def test_detect_anti_pattern_finds_each(anti, code):
    assert anti in detect_anti_pattern(code)


@pytest.mark.parametrize("anti", list(ANTI_PATTERNS))
def test_detect_anti_pattern_false_negative(anti):
    trigger = {
        "scale_skipped": "measure the scale and use rems throughout",
                "questions_stacked": "answer one question first and sequence the rest",
                "rules_overwritten": "preserve existing rules and extend them",
                "hard_hook_default": "make the hook optional and let lint warn only",
                "stack_quality_judged": "audit the stack and verify each version",
                "bugs_copied": "fix bugs instead of copying them",
    }[anti]
    assert anti not in detect_anti_pattern(trigger)


def test_review_fields_and_frozen():
    review = review_inherit_legacy_style_code("mode detection for legacy projects")
    assert isinstance(review, InheritLegacyStyleReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = AREA_MODE


def test_format_review_contains_area_and_anti_patterns():
    review = review_inherit_legacy_style_code("scale skipped because rems ignored")
    out = format_review(review)
    assert "Inherit Legacy Style Review" in out
    assert review.area in out
    for anti in review.anti_patterns:
        assert anti in out


def test_inherit_legacy_style_patterns_mode_detection_decision():
    import capri_runtime.inherit_legacy_style_patterns as m
    r1 = m.inherit_legacy_style_patterns_mode_detection_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.inherit_legacy_style_patterns_mode_detection_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_inherit_legacy_style_patterns_scale_measurement_decision():
    import capri_runtime.inherit_legacy_style_patterns as m
    r1 = m.inherit_legacy_style_patterns_scale_measurement_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.inherit_legacy_style_patterns_scale_measurement_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_inherit_legacy_style_patterns_dimension_scan_decision():
    import capri_runtime.inherit_legacy_style_patterns as m
    r1 = m.inherit_legacy_style_patterns_dimension_scan_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.inherit_legacy_style_patterns_dimension_scan_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_inherit_legacy_style_patterns_conflict_grilling_decision():
    import capri_runtime.inherit_legacy_style_patterns as m
    r1 = m.inherit_legacy_style_patterns_conflict_grilling_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.inherit_legacy_style_patterns_conflict_grilling_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_inherit_legacy_style_patterns_rules_generation_decision():
    import capri_runtime.inherit_legacy_style_patterns as m
    r1 = m.inherit_legacy_style_patterns_rules_generation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.inherit_legacy_style_patterns_rules_generation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_inherit_legacy_style_patterns_enforcement_hook_decision():
    import capri_runtime.inherit_legacy_style_patterns as m
    r1 = m.inherit_legacy_style_patterns_enforcement_hook_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.inherit_legacy_style_patterns_enforcement_hook_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_inherit_legacy_style_patterns_anti_scale_skipped_decision():
    import capri_runtime.inherit_legacy_style_patterns as m
    r1 = m.inherit_legacy_style_patterns_anti_scale_skipped_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.inherit_legacy_style_patterns_anti_scale_skipped_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_inherit_legacy_style_patterns_anti_questions_stacked_decision():
    import capri_runtime.inherit_legacy_style_patterns as m
    r1 = m.inherit_legacy_style_patterns_anti_questions_stacked_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.inherit_legacy_style_patterns_anti_questions_stacked_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_inherit_legacy_style_patterns_anti_rules_overwritten_decision():
    import capri_runtime.inherit_legacy_style_patterns as m
    r1 = m.inherit_legacy_style_patterns_anti_rules_overwritten_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.inherit_legacy_style_patterns_anti_rules_overwritten_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_inherit_legacy_style_patterns_anti_hard_hook_default_decision():
    import capri_runtime.inherit_legacy_style_patterns as m
    r1 = m.inherit_legacy_style_patterns_anti_hard_hook_default_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.inherit_legacy_style_patterns_anti_hard_hook_default_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_inherit_legacy_style_patterns_anti_stack_quality_judged_decision():
    import capri_runtime.inherit_legacy_style_patterns as m
    r1 = m.inherit_legacy_style_patterns_anti_stack_quality_judged_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.inherit_legacy_style_patterns_anti_stack_quality_judged_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_inherit_legacy_style_patterns_anti_bugs_copied_decision():
    import capri_runtime.inherit_legacy_style_patterns as m
    r1 = m.inherit_legacy_style_patterns_anti_bugs_copied_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.inherit_legacy_style_patterns_anti_bugs_copied_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
