"""Tests for capri_runtime.design_system_patterns (S584)."""

import dataclasses

import pytest

from capri_runtime.design_system_patterns import (
    ANTI_PATTERNS, PATTERN_AREAS, AREA_AUDIT, AREA_GENERATE, AREA_PREVIEW,
    AREA_RATIONALE, AREA_SLOP, AREA_TOKENS, DesignSystemReview,
    classify_pattern_area, detect_anti_pattern, format_review,
    review_design_system_code, select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("generate a design system from the codebase", AREA_GENERATE),
    ("extract design tokens and colors", AREA_TOKENS),
    ("score the UI across audit dimensions", AREA_AUDIT),
    ("check for AI slop patterns", AREA_SLOP),
    ("build an interactive preview page", AREA_PREVIEW),
    ("document the rationale behind each decision", AREA_RATIONALE),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_generate():
    assert classify_pattern_area("unrelated") == AREA_GENERATE


@pytest.mark.parametrize("area", [AREA_AUDIT, AREA_GENERATE, AREA_PREVIEW, AREA_RATIONALE, AREA_SLOP, AREA_TOKENS])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_returns_default():
    assert select_idiom("nope") == select_idiom(AREA_GENERATE)


@pytest.mark.parametrize("anti,code", [
    ("random_hex", "use random hex color values"),
    ("skipped_audit", "audit skipped without scoring"),
    ("slop_defaults", "purple to blue gradient defaults used"),
    ("no_preview", "token set without an interactive preview"),
    ("tokenless_css", "styling written without design tokens"),
    ("unexplained_tokens", "tokens defined without DESIGN.md rationale"),
])
def test_detect_anti_pattern_finds_each(anti, code):
    assert anti in detect_anti_pattern(code)


@pytest.mark.parametrize("anti", list(ANTI_PATTERNS))
def test_detect_anti_pattern_false_negative(anti):
    trigger = {
        "random_hex": "colors taken from the extracted palette",
        "skipped_audit": "visual audit scored across all dimensions",
        "slop_defaults": "slop patterns flagged and removed",
        "no_preview": "self-contained HTML preview created",
        "tokenless_css": "CSS custom properties from design tokens applied",
        "unexplained_tokens": "token rationale documented in DESIGN.md",
    }[anti]
    assert anti not in detect_anti_pattern(trigger)


def test_review_fields_and_frozen():
    review = review_design_system_code("generate a design system from the codebase")
    assert isinstance(review, DesignSystemReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = AREA_RATIONALE


def test_review_clean_code_no_anti_patterns():
    review = review_design_system_code("colors taken from the extracted palette")
    assert review.anti_patterns == ()


def test_format_review_contains_fields():
    review = review_design_system_code("styling written without design tokens")
    text = format_review(review)
    assert "Design System Review" in text
    assert review.area in text
    assert "tokenless_css" in text


def test_design_system_patterns_generation_decision():
    import capri_runtime.design_system_patterns as m
    r1 = m.design_system_patterns_generation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.design_system_patterns_generation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_design_system_patterns_token_extraction_decision():
    import capri_runtime.design_system_patterns as m
    r1 = m.design_system_patterns_token_extraction_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.design_system_patterns_token_extraction_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_design_system_patterns_visual_audit_decision():
    import capri_runtime.design_system_patterns as m
    r1 = m.design_system_patterns_visual_audit_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.design_system_patterns_visual_audit_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_design_system_patterns_slop_detection_decision():
    import capri_runtime.design_system_patterns as m
    r1 = m.design_system_patterns_slop_detection_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.design_system_patterns_slop_detection_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_design_system_patterns_preview_decision():
    import capri_runtime.design_system_patterns as m
    r1 = m.design_system_patterns_preview_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.design_system_patterns_preview_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_design_system_patterns_token_rationale_decision():
    import capri_runtime.design_system_patterns as m
    r1 = m.design_system_patterns_token_rationale_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.design_system_patterns_token_rationale_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_design_system_patterns_anti_random_hex_decision():
    import capri_runtime.design_system_patterns as m
    r1 = m.design_system_patterns_anti_random_hex_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.design_system_patterns_anti_random_hex_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_design_system_patterns_anti_skipped_audit_decision():
    import capri_runtime.design_system_patterns as m
    r1 = m.design_system_patterns_anti_skipped_audit_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.design_system_patterns_anti_skipped_audit_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_design_system_patterns_anti_slop_defaults_decision():
    import capri_runtime.design_system_patterns as m
    r1 = m.design_system_patterns_anti_slop_defaults_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.design_system_patterns_anti_slop_defaults_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_design_system_patterns_anti_no_preview_decision():
    import capri_runtime.design_system_patterns as m
    r1 = m.design_system_patterns_anti_no_preview_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.design_system_patterns_anti_no_preview_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_design_system_patterns_anti_tokenless_css_decision():
    import capri_runtime.design_system_patterns as m
    r1 = m.design_system_patterns_anti_tokenless_css_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.design_system_patterns_anti_tokenless_css_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_design_system_patterns_anti_unexplained_tokens_decision():
    import capri_runtime.design_system_patterns as m
    r1 = m.design_system_patterns_anti_unexplained_tokens_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.design_system_patterns_anti_unexplained_tokens_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
