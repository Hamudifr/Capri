"""Tests for capri_runtime.orch_add_feature_patterns (S507)."""

import dataclasses

import pytest

from capri_runtime.orch_add_feature_patterns import (
    AREA_PHASES, AREA_GATES, AREA_TDD, AREA_INPUT, AREA_OUTPUT, AREA_GATE2,
    ANTI_PATTERNS, PATTERN_AREAS, OrchAddFeatureReview, classify_pattern_area,
    detect_anti_pattern, format_review, review_orch_add_feature_code,
    select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("phase mask 0 to 6", AREA_PHASES),
    ("human gates gate 1", AREA_GATES),
    ("tdd-first failing test", AREA_TDD),
    ("gap intake capability", AREA_INPUT),
    ("feature output feat commit", AREA_OUTPUT),
    ("commit gate pre-commit", AREA_GATE2),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_phases():
    assert classify_pattern_area("unrelated") == AREA_PHASES


@pytest.mark.parametrize("area", [AREA_PHASES, AREA_GATES, AREA_TDD, AREA_INPUT, AREA_OUTPUT, AREA_GATE2])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_falls_back():
    assert select_idiom("bogus") == select_idiom(AREA_PHASES)


@pytest.mark.parametrize("name", sorted(ANTI_PATTERNS))
def test_anti_patterns_have_descriptions(name):
    assert isinstance(ANTI_PATTERNS[name], str) and ANTI_PATTERNS[name]


def test_detect_no_anti_pattern():
    assert detect_anti_pattern("phase mask in order with gates and tdd-first") == []


def test_detect_skipped_gate1():
    assert "skipped_gate1" in detect_anti_pattern("skip gate 1 plan approval")


def test_detect_pre_impl_commit():
    assert "pre_impl_commit" in detect_anti_pattern("commit before implementation")


def test_detect_missing_tdd():
    assert "missing_tdd" in detect_anti_pattern("no tdd, tests after implementation")


def test_detect_skipped_research():
    assert "skipped_research" in detect_anti_pattern("skip research phase 1")


def test_detect_stale_plan():
    assert "stale_plan" in detect_anti_pattern("stale plan modified after approval")


def test_detect_unscoped_phases():
    assert "unscoped_phases" in detect_anti_pattern("phases run in random order unscoped")


def test_review_is_frozen_dataclass():
    review = review_orch_add_feature_code("phase mask")
    assert isinstance(review, OrchAddFeatureReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = "x"
    assert review.area == AREA_PHASES
    assert isinstance(review.anti_patterns, tuple)


def test_review_anti_patterns_detected():
    review = review_orch_add_feature_code("skip gate 1, no tdd test last")
    assert "skipped_gate1" in review.anti_patterns
    assert "missing_tdd" in review.anti_patterns


def test_format_review_renders():
    review = review_orch_add_feature_code("phase mask")
    text = format_review(review)
    assert "Orchestrate Add Feature" in text
    assert review.area in text
    assert review.idiom in text


def test_format_review_with_anti_patterns():
    review = review_orch_add_feature_code("commit before gate 2 confirmation")
    text = format_review(review)
    assert "pre_impl_commit" in text


def test_orch_add_feature_patterns_phase_mask_decision():
    import capri_runtime.orch_add_feature_patterns as m
    r1 = m.orch_add_feature_patterns_phase_mask_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.orch_add_feature_patterns_phase_mask_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_orch_add_feature_patterns_human_gates_decision():
    import capri_runtime.orch_add_feature_patterns as m
    r1 = m.orch_add_feature_patterns_human_gates_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.orch_add_feature_patterns_human_gates_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_orch_add_feature_patterns_tdd_first_decision():
    import capri_runtime.orch_add_feature_patterns as m
    r1 = m.orch_add_feature_patterns_tdd_first_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.orch_add_feature_patterns_tdd_first_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_orch_add_feature_patterns_gap_intake_decision():
    import capri_runtime.orch_add_feature_patterns as m
    r1 = m.orch_add_feature_patterns_gap_intake_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.orch_add_feature_patterns_gap_intake_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_orch_add_feature_patterns_feature_output_decision():
    import capri_runtime.orch_add_feature_patterns as m
    r1 = m.orch_add_feature_patterns_feature_output_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.orch_add_feature_patterns_feature_output_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_orch_add_feature_patterns_commit_gate_decision():
    import capri_runtime.orch_add_feature_patterns as m
    r1 = m.orch_add_feature_patterns_commit_gate_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.orch_add_feature_patterns_commit_gate_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_orch_add_feature_patterns_anti_skipped_gate1_decision():
    import capri_runtime.orch_add_feature_patterns as m
    r1 = m.orch_add_feature_patterns_anti_skipped_gate1_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.orch_add_feature_patterns_anti_skipped_gate1_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_orch_add_feature_patterns_anti_pre_impl_commit_decision():
    import capri_runtime.orch_add_feature_patterns as m
    r1 = m.orch_add_feature_patterns_anti_pre_impl_commit_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.orch_add_feature_patterns_anti_pre_impl_commit_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_orch_add_feature_patterns_anti_missing_tdd_decision():
    import capri_runtime.orch_add_feature_patterns as m
    r1 = m.orch_add_feature_patterns_anti_missing_tdd_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.orch_add_feature_patterns_anti_missing_tdd_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_orch_add_feature_patterns_anti_skipped_research_decision():
    import capri_runtime.orch_add_feature_patterns as m
    r1 = m.orch_add_feature_patterns_anti_skipped_research_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.orch_add_feature_patterns_anti_skipped_research_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_orch_add_feature_patterns_anti_stale_plan_decision():
    import capri_runtime.orch_add_feature_patterns as m
    r1 = m.orch_add_feature_patterns_anti_stale_plan_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.orch_add_feature_patterns_anti_stale_plan_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_orch_add_feature_patterns_anti_unscoped_phases_decision():
    import capri_runtime.orch_add_feature_patterns as m
    r1 = m.orch_add_feature_patterns_anti_unscoped_phases_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.orch_add_feature_patterns_anti_unscoped_phases_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
