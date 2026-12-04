"""Tests for capri_runtime.loop_design_check_patterns (S505)."""

import dataclasses

import pytest

from capri_runtime.loop_design_check_patterns import (
    AREA_GATE, AREA_GOAL, AREA_TYPE, AREA_SKELETON, AREA_DAMPING, AREA_LANDING, AREA_REVIEW,
    ANTI_PATTERNS, PATTERN_AREAS, LoopDesignCheckReview, classify_pattern_area,
    detect_anti_pattern, format_review, review_loop_design_check_code,
    select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 7
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("build gate 4 conditions", AREA_GATE),
    ("machine-decidable goal", AREA_GOAL),
    ("loop type servo", AREA_TYPE),
    ("skeleton plan build judge", AREA_SKELETON),
    ("damping retry cap", AREA_DAMPING),
    ("landing stages hand-run", AREA_LANDING),
    ("failure review checklist", AREA_REVIEW),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_gate():
    assert classify_pattern_area("unrelated") == AREA_GATE


@pytest.mark.parametrize("area", [AREA_GATE, AREA_GOAL, AREA_TYPE, AREA_SKELETON, AREA_DAMPING, AREA_LANDING, AREA_REVIEW])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_falls_back():
    assert select_idiom("bogus") == select_idiom(AREA_GATE)


@pytest.mark.parametrize("name", sorted(ANTI_PATTERNS))
def test_anti_patterns_have_descriptions(name):
    assert isinstance(ANTI_PATTERNS[name], str) and ANTI_PATTERNS[name]


def test_detect_no_anti_pattern():
    assert detect_anti_pattern("a machine-decidable goal with damping and boundaries") == []


def test_detect_vague_goal():
    assert "vague_goal" in detect_anti_pattern("goal is vague, make it good and sharper")


def test_detect_self_judging():
    assert "self_judging" in detect_anti_pattern("the judge says looks ok, a self-judging verifier")


def test_detect_no_damping():
    assert "no_damping" in detect_anti_pattern("feedback loop with no damping, undamped oscillation")


def test_detect_wrong_loop_type():
    assert "wrong_loop_type" in detect_anti_pattern("the loop type is a wrong type mismatched")


def test_detect_skip_hand_run():
    assert "skip_hand_run" in detect_anti_pattern("go fully automatic on day one, skip hand-run")


def test_detect_acceptance_editing():
    assert "acceptance_editing" in detect_anti_pattern("edit the acceptance conditions to pass")


def test_detect_no_boundaries():
    assert "no_boundaries" in detect_anti_pattern("goal without boundary conditions, missing boundaries")


def test_review_is_frozen_dataclass():
    review = review_loop_design_check_code("build gate")
    assert isinstance(review, LoopDesignCheckReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = "x"
    assert review.area == AREA_GATE
    assert isinstance(review.anti_patterns, tuple)


def test_review_anti_patterns_detected():
    review = review_loop_design_check_code("goal is vague, no damping in the loop")
    assert "vague_goal" in review.anti_patterns
    assert "no_damping" in review.anti_patterns


def test_format_review_renders():
    review = review_loop_design_check_code("build gate")
    text = format_review(review)
    assert "Loop Design Check" in text
    assert review.area in text
    assert review.idiom in text


def test_format_review_with_anti_patterns():
    review = review_loop_design_check_code("self-judging verifier looks ok")
    text = format_review(review)
    assert "self_judging" in text


def test_loop_design_check_patterns_build_gate_decision():
    import capri_runtime.loop_design_check_patterns as m
    r1 = m.loop_design_check_patterns_build_gate_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.loop_design_check_patterns_build_gate_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_loop_design_check_patterns_decidable_goal_decision():
    import capri_runtime.loop_design_check_patterns as m
    r1 = m.loop_design_check_patterns_decidable_goal_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.loop_design_check_patterns_decidable_goal_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_loop_design_check_patterns_loop_type_decision():
    import capri_runtime.loop_design_check_patterns as m
    r1 = m.loop_design_check_patterns_loop_type_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.loop_design_check_patterns_loop_type_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_loop_design_check_patterns_skeleton_decision():
    import capri_runtime.loop_design_check_patterns as m
    r1 = m.loop_design_check_patterns_skeleton_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.loop_design_check_patterns_skeleton_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_loop_design_check_patterns_damping_decision():
    import capri_runtime.loop_design_check_patterns as m
    r1 = m.loop_design_check_patterns_damping_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.loop_design_check_patterns_damping_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_loop_design_check_patterns_landing_stages_decision():
    import capri_runtime.loop_design_check_patterns as m
    r1 = m.loop_design_check_patterns_landing_stages_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.loop_design_check_patterns_landing_stages_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_loop_design_check_patterns_failure_review_decision():
    import capri_runtime.loop_design_check_patterns as m
    r1 = m.loop_design_check_patterns_failure_review_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.loop_design_check_patterns_failure_review_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_loop_design_check_patterns_anti_vague_goal_decision():
    import capri_runtime.loop_design_check_patterns as m
    r1 = m.loop_design_check_patterns_anti_vague_goal_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.loop_design_check_patterns_anti_vague_goal_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_loop_design_check_patterns_anti_self_judging_decision():
    import capri_runtime.loop_design_check_patterns as m
    r1 = m.loop_design_check_patterns_anti_self_judging_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.loop_design_check_patterns_anti_self_judging_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_loop_design_check_patterns_anti_no_damping_decision():
    import capri_runtime.loop_design_check_patterns as m
    r1 = m.loop_design_check_patterns_anti_no_damping_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.loop_design_check_patterns_anti_no_damping_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_loop_design_check_patterns_anti_wrong_loop_type_decision():
    import capri_runtime.loop_design_check_patterns as m
    r1 = m.loop_design_check_patterns_anti_wrong_loop_type_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.loop_design_check_patterns_anti_wrong_loop_type_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_loop_design_check_patterns_anti_skip_hand_run_decision():
    import capri_runtime.loop_design_check_patterns as m
    r1 = m.loop_design_check_patterns_anti_skip_hand_run_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.loop_design_check_patterns_anti_skip_hand_run_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_loop_design_check_patterns_anti_acceptance_editing_decision():
    import capri_runtime.loop_design_check_patterns as m
    r1 = m.loop_design_check_patterns_anti_acceptance_editing_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.loop_design_check_patterns_anti_acceptance_editing_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_loop_design_check_patterns_anti_no_boundaries_decision():
    import capri_runtime.loop_design_check_patterns as m
    r1 = m.loop_design_check_patterns_anti_no_boundaries_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.loop_design_check_patterns_anti_no_boundaries_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
