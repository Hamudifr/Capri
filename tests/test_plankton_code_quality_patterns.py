"""Tests for capri_runtime.plankton_code_quality_patterns (S537)."""

import dataclasses

import pytest

from capri_runtime.plankton_code_quality_patterns import (
    AREA_PHASE1, AREA_PHASE2, AREA_PHASE3, AREA_ROUTING, AREA_RATCHET, AREA_CONFIG,
    ANTI_PATTERNS, PATTERN_AREAS, PlanktonCodeQualityReview, classify_pattern_area,
    detect_anti_pattern, format_review, review_plankton_code_quality_code,
    select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("phase 1 reject unformatted", AREA_PHASE1),
    ("phase 2 after each write", AREA_PHASE2),
    ("phase 3 full project lint", AREA_PHASE3),
    ("model routing haiku sonnet", AREA_ROUTING),
    ("complexity ratchet ceiling", AREA_RATCHET),
    ("config configuration file", AREA_CONFIG),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_phase1():
    assert classify_pattern_area("unrelated") == AREA_PHASE1


@pytest.mark.parametrize("area", [AREA_PHASE1, AREA_PHASE2, AREA_PHASE3, AREA_ROUTING, AREA_RATCHET, AREA_CONFIG])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_falls_back():
    assert select_idiom("bogus") == select_idiom(AREA_PHASE1)


@pytest.mark.parametrize("name", sorted(ANTI_PATTERNS))
def test_anti_patterns_have_descriptions(name):
    assert isinstance(ANTI_PATTERNS[name], str) and ANTI_PATTERNS[name]


def test_detect_no_anti_pattern():
    assert detect_anti_pattern("reject unformatted code, lint after write, full lint, ratchet ceiling") == []


def test_detect_write_first_format_later():
    assert "write_first_format_later" in detect_anti_pattern("write code first and format later, format after write always")


def test_detect_skip_lint():
    assert "skip_lint" in detect_anti_pattern("hook that skips lint and no lint run")


def test_detect_no_phase3():
    assert "no_phase3" in detect_anti_pattern("phase plan with no phase 3 and skip the full lint")


def test_detect_no_model_routing():
    assert "no_model_routing" in detect_anti_pattern("model with no model routing and routing omitted")


def test_detect_no_ratchet():
    assert "no_ratchet" in detect_anti_pattern("complexity with no ratchet and ceiling not enforced")


def test_detect_blanket_suppression():
    assert "blanket_suppression" in detect_anti_pattern("suppress with blanket suppression and disable everywhere")


def test_detect_unmeasured_ceiling():
    assert "unmeasured_ceiling" in detect_anti_pattern("threshold with an unmeasured ceiling and arbitrary ceiling")


def test_detect_broad_no_ratchet():
    assert "broad_no_ratchet" in detect_anti_pattern("scope with a broad scope no ratchet and scope without ceiling")


def test_review_is_frozen_dataclass():
    review = review_plankton_code_quality_code("phase 1 reject unformatted")
    assert isinstance(review, PlanktonCodeQualityReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = "x"
    assert review.area == AREA_PHASE1
    assert isinstance(review.anti_patterns, tuple)


def test_review_anti_patterns_detected():
    review = review_plankton_code_quality_code("write first and format later, then skip lint")
    assert "write_first_format_later" in review.anti_patterns
    assert "skip_lint" in review.anti_patterns


def test_format_review_renders():
    review = review_plankton_code_quality_code("phase 1 reject unformatted")
    text = format_review(review)
    assert "Plankton Code Quality" in text
    assert review.area in text
    assert review.idiom in text


def test_format_review_with_anti_patterns():
    review = review_plankton_code_quality_code("suppress with blanket suppression")
    text = format_review(review)
    assert "blanket_suppression" in text


def test_plankton_code_quality_patterns_phase_1_pre_write_decision():
    import capri_runtime.plankton_code_quality_patterns as m
    r1 = m.plankton_code_quality_patterns_phase_1_pre_write_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.plankton_code_quality_patterns_phase_1_pre_write_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_plankton_code_quality_patterns_phase_2_post_write_decision():
    import capri_runtime.plankton_code_quality_patterns as m
    r1 = m.plankton_code_quality_patterns_phase_2_post_write_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.plankton_code_quality_patterns_phase_2_post_write_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_plankton_code_quality_patterns_phase_3_full_lint_decision():
    import capri_runtime.plankton_code_quality_patterns as m
    r1 = m.plankton_code_quality_patterns_phase_3_full_lint_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.plankton_code_quality_patterns_phase_3_full_lint_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_plankton_code_quality_patterns_model_routing_decision():
    import capri_runtime.plankton_code_quality_patterns as m
    r1 = m.plankton_code_quality_patterns_model_routing_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.plankton_code_quality_patterns_model_routing_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_plankton_code_quality_patterns_complexity_ratchet_decision():
    import capri_runtime.plankton_code_quality_patterns as m
    r1 = m.plankton_code_quality_patterns_complexity_ratchet_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.plankton_code_quality_patterns_complexity_ratchet_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_plankton_code_quality_patterns_config_decision():
    import capri_runtime.plankton_code_quality_patterns as m
    r1 = m.plankton_code_quality_patterns_config_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.plankton_code_quality_patterns_config_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_plankton_code_quality_patterns_anti_write_first_format_later_decision():
    import capri_runtime.plankton_code_quality_patterns as m
    r1 = m.plankton_code_quality_patterns_anti_write_first_format_later_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.plankton_code_quality_patterns_anti_write_first_format_later_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_plankton_code_quality_patterns_anti_skip_lint_decision():
    import capri_runtime.plankton_code_quality_patterns as m
    r1 = m.plankton_code_quality_patterns_anti_skip_lint_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.plankton_code_quality_patterns_anti_skip_lint_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_plankton_code_quality_patterns_anti_no_phase3_decision():
    import capri_runtime.plankton_code_quality_patterns as m
    r1 = m.plankton_code_quality_patterns_anti_no_phase3_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.plankton_code_quality_patterns_anti_no_phase3_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_plankton_code_quality_patterns_anti_no_model_routing_decision():
    import capri_runtime.plankton_code_quality_patterns as m
    r1 = m.plankton_code_quality_patterns_anti_no_model_routing_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.plankton_code_quality_patterns_anti_no_model_routing_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_plankton_code_quality_patterns_anti_no_ratchet_decision():
    import capri_runtime.plankton_code_quality_patterns as m
    r1 = m.plankton_code_quality_patterns_anti_no_ratchet_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.plankton_code_quality_patterns_anti_no_ratchet_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_plankton_code_quality_patterns_anti_blanket_suppression_decision():
    import capri_runtime.plankton_code_quality_patterns as m
    r1 = m.plankton_code_quality_patterns_anti_blanket_suppression_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.plankton_code_quality_patterns_anti_blanket_suppression_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_plankton_code_quality_patterns_anti_unmeasured_ceiling_decision():
    import capri_runtime.plankton_code_quality_patterns as m
    r1 = m.plankton_code_quality_patterns_anti_unmeasured_ceiling_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.plankton_code_quality_patterns_anti_unmeasured_ceiling_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_plankton_code_quality_patterns_anti_broad_no_ratchet_decision():
    import capri_runtime.plankton_code_quality_patterns as m
    r1 = m.plankton_code_quality_patterns_anti_broad_no_ratchet_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.plankton_code_quality_patterns_anti_broad_no_ratchet_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
