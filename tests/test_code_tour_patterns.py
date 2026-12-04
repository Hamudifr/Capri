"""Tests for capri_runtime.code_tour_patterns (S500)."""

import dataclasses

import pytest

from capri_runtime.code_tour_patterns import (
    AREA_DISCOVER, AREA_PERSONA, AREA_ANCHORS, AREA_REF, AREA_STEPS,
    AREA_NARRATIVE, ANTI_PATTERNS, PATTERN_AREAS, CodeTourReview,
    classify_pattern_area, detect_anti_pattern, format_review,
    review_code_tour_code, select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("discover", AREA_DISCOVER),
    ("persona depth", AREA_PERSONA),
    ("anchor verification", AREA_ANCHORS),
    ("ref field", AREA_REF),
    ("step types", AREA_STEPS),
    ("narrative shape", AREA_NARRATIVE),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_discover():
    assert classify_pattern_area("unrelated") == AREA_DISCOVER


@pytest.mark.parametrize("area", [AREA_DISCOVER, AREA_PERSONA, AREA_ANCHORS, AREA_REF, AREA_STEPS, AREA_NARRATIVE])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_detect_flat_listing():
    code = "the tour is a flat file listing\n"
    assert "flat_listing" in detect_anti_pattern(code)


def test_detect_generic_description():
    code = "the step description is vague\n"
    assert "generic_description" in detect_anti_pattern(code)


def test_detect_guessed_anchors():
    code = "the anchors are guessed\n"
    assert "guessed_anchors" in detect_anti_pattern(code)


def test_detect_wrong_ref_for_pr():
    code = "set ref to the base branch for the PR\n"
    assert "wrong_ref_for_pr" in detect_anti_pattern(code)


def test_detect_wrong_step_depth():
    code = "too many steps for a quick tour\n"
    assert "wrong_step_depth" in detect_anti_pattern(code)


def test_detect_content_only_first_step():
    code = "the first step is content only\n"
    assert "content_only_first_step" in detect_anti_pattern(code)


def test_detect_persona_mismatch():
    code = "the persona is a generic engineer\n"
    assert "persona_mismatch" in detect_anti_pattern(code)


def test_detect_wrong_output_format():
    code = "write the output as markdown notes\n"
    assert "wrong_output_format" in detect_anti_pattern(code)


def test_detect_clean():
    code = "discover the repo; pick a persona; verify every anchor; set ref to the PR branch; tell a story\n"
    assert detect_anti_pattern(code) == []


def test_review_is_frozen_dataclass():
    review = review_code_tour_code("anchor verification")
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = "other"
    assert review.area == AREA_ANCHORS
    assert review.anti_patterns == ()


def test_format_review_renders_fields():
    review = review_code_tour_code("ref field")
    text = format_review(review)
    assert "# Code Tour Review" in text
    assert f"area: {AREA_REF}" in text
    assert "idiom:" in text


def test_code_tour_patterns_discover_decision():
    import capri_runtime.code_tour_patterns as m
    r1 = m.code_tour_patterns_discover_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.code_tour_patterns_discover_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_code_tour_patterns_persona_depth_decision():
    import capri_runtime.code_tour_patterns as m
    r1 = m.code_tour_patterns_persona_depth_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.code_tour_patterns_persona_depth_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_code_tour_patterns_anchor_verification_decision():
    import capri_runtime.code_tour_patterns as m
    r1 = m.code_tour_patterns_anchor_verification_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.code_tour_patterns_anchor_verification_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_code_tour_patterns_ref_field_decision():
    import capri_runtime.code_tour_patterns as m
    r1 = m.code_tour_patterns_ref_field_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.code_tour_patterns_ref_field_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_code_tour_patterns_step_types_decision():
    import capri_runtime.code_tour_patterns as m
    r1 = m.code_tour_patterns_step_types_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.code_tour_patterns_step_types_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_code_tour_patterns_narrative_shape_decision():
    import capri_runtime.code_tour_patterns as m
    r1 = m.code_tour_patterns_narrative_shape_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.code_tour_patterns_narrative_shape_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_code_tour_patterns_anti_flat_listing_decision():
    import capri_runtime.code_tour_patterns as m
    r1 = m.code_tour_patterns_anti_flat_listing_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.code_tour_patterns_anti_flat_listing_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_code_tour_patterns_anti_generic_description_decision():
    import capri_runtime.code_tour_patterns as m
    r1 = m.code_tour_patterns_anti_generic_description_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.code_tour_patterns_anti_generic_description_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_code_tour_patterns_anti_guessed_anchors_decision():
    import capri_runtime.code_tour_patterns as m
    r1 = m.code_tour_patterns_anti_guessed_anchors_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.code_tour_patterns_anti_guessed_anchors_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_code_tour_patterns_anti_wrong_ref_for_pr_decision():
    import capri_runtime.code_tour_patterns as m
    r1 = m.code_tour_patterns_anti_wrong_ref_for_pr_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.code_tour_patterns_anti_wrong_ref_for_pr_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_code_tour_patterns_anti_wrong_step_depth_decision():
    import capri_runtime.code_tour_patterns as m
    r1 = m.code_tour_patterns_anti_wrong_step_depth_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.code_tour_patterns_anti_wrong_step_depth_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_code_tour_patterns_anti_content_only_first_step_decision():
    import capri_runtime.code_tour_patterns as m
    r1 = m.code_tour_patterns_anti_content_only_first_step_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.code_tour_patterns_anti_content_only_first_step_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_code_tour_patterns_anti_persona_mismatch_decision():
    import capri_runtime.code_tour_patterns as m
    r1 = m.code_tour_patterns_anti_persona_mismatch_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.code_tour_patterns_anti_persona_mismatch_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_code_tour_patterns_anti_wrong_output_format_decision():
    import capri_runtime.code_tour_patterns as m
    r1 = m.code_tour_patterns_anti_wrong_output_format_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.code_tour_patterns_anti_wrong_output_format_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
