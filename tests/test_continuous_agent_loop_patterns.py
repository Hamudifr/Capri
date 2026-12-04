"""Tests for capri_runtime.continuous_agent_loop_patterns (S502)."""

import dataclasses

import pytest

from capri_runtime.continuous_agent_loop_patterns import (
    AREA_SELECTION, AREA_STACK, AREA_FAILURE, AREA_RECOVERY, AREA_GATES, AREA_EVAL,
    ANTI_PATTERNS, PATTERN_AREAS, ContinuousAgentLoopReview, classify_pattern_area,
    detect_anti_pattern, format_review, review_continuous_agent_loop_code,
    select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("loop selection flow", AREA_SELECTION),
    ("combined production stack", AREA_STACK),
    ("failure modes churn", AREA_FAILURE),
    ("recovery freeze loop", AREA_RECOVERY),
    ("quality gates", AREA_GATES),
    ("eval loop", AREA_EVAL),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_selection():
    assert classify_pattern_area("unrelated") == AREA_SELECTION


@pytest.mark.parametrize("area", [AREA_SELECTION, AREA_STACK, AREA_FAILURE, AREA_RECOVERY, AREA_GATES, AREA_EVAL])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_falls_back():
    assert select_idiom("bogus") == select_idiom(AREA_SELECTION)


@pytest.mark.parametrize("name", sorted(ANTI_PATTERNS))
def test_anti_patterns_have_descriptions(name):
    assert isinstance(ANTI_PATTERNS[name], str) and ANTI_PATTERNS[name]


def test_detect_no_anti_pattern():
    assert detect_anti_pattern("a normal loop with gates and evals") == []


def test_detect_loop_churn():
    assert "loop_churn" in detect_anti_pattern("the loop spins with churn and no measurable progress")


def test_detect_same_root_cause():
    assert "same_root_cause_retries" in detect_anti_pattern("retrying the same root cause again")


def test_detect_merge_queue_stall():
    assert "merge_queue_stall" in detect_anti_pattern("the merge queue is stalled")


def test_detect_cost_drift():
    assert "cost_drift" in detect_anti_pattern("cost drift with no backstop")


def test_detect_missing_recovery():
    assert "missing_recovery" in detect_anti_pattern("the agent loop fails and breaks")


def test_detect_gate_bypass():
    assert "gate_bypass" in detect_anti_pattern("skip the quality gate")


def test_review_is_frozen_dataclass():
    review = review_continuous_agent_loop_code("loop selection flow")
    assert isinstance(review, ContinuousAgentLoopReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = "x"
    assert review.area == AREA_SELECTION
    assert isinstance(review.anti_patterns, tuple)


def test_review_anti_patterns_detected():
    review = review_continuous_agent_loop_code("loop spins with churn and no measurable progress")
    assert "loop_churn" in review.anti_patterns


def test_format_review_renders():
    review = review_continuous_agent_loop_code("loop selection flow")
    text = format_review(review)
    assert "Continuous Agent Loop" in text
    assert review.area in text
    assert review.idiom in text


def test_format_review_with_anti_patterns():
    review = review_continuous_agent_loop_code("the loop spins with churn and no measurable progress")
    text = format_review(review)
    assert "loop_churn" in text


def test_continuous_agent_loop_patterns_loop_selection_decision():
    import capri_runtime.continuous_agent_loop_patterns as m
    r1 = m.continuous_agent_loop_patterns_loop_selection_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.continuous_agent_loop_patterns_loop_selection_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_continuous_agent_loop_patterns_combined_stack_decision():
    import capri_runtime.continuous_agent_loop_patterns as m
    r1 = m.continuous_agent_loop_patterns_combined_stack_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.continuous_agent_loop_patterns_combined_stack_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_continuous_agent_loop_patterns_failure_modes_decision():
    import capri_runtime.continuous_agent_loop_patterns as m
    r1 = m.continuous_agent_loop_patterns_failure_modes_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.continuous_agent_loop_patterns_failure_modes_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_continuous_agent_loop_patterns_recovery_decision():
    import capri_runtime.continuous_agent_loop_patterns as m
    r1 = m.continuous_agent_loop_patterns_recovery_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.continuous_agent_loop_patterns_recovery_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_continuous_agent_loop_patterns_quality_gates_decision():
    import capri_runtime.continuous_agent_loop_patterns as m
    r1 = m.continuous_agent_loop_patterns_quality_gates_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.continuous_agent_loop_patterns_quality_gates_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_continuous_agent_loop_patterns_eval_loop_decision():
    import capri_runtime.continuous_agent_loop_patterns as m
    r1 = m.continuous_agent_loop_patterns_eval_loop_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.continuous_agent_loop_patterns_eval_loop_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_continuous_agent_loop_patterns_anti_loop_churn_decision():
    import capri_runtime.continuous_agent_loop_patterns as m
    r1 = m.continuous_agent_loop_patterns_anti_loop_churn_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.continuous_agent_loop_patterns_anti_loop_churn_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_continuous_agent_loop_patterns_anti_same_root_cause_retries_decision():
    import capri_runtime.continuous_agent_loop_patterns as m
    r1 = m.continuous_agent_loop_patterns_anti_same_root_cause_retries_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.continuous_agent_loop_patterns_anti_same_root_cause_retries_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_continuous_agent_loop_patterns_anti_merge_queue_stall_decision():
    import capri_runtime.continuous_agent_loop_patterns as m
    r1 = m.continuous_agent_loop_patterns_anti_merge_queue_stall_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.continuous_agent_loop_patterns_anti_merge_queue_stall_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_continuous_agent_loop_patterns_anti_cost_drift_decision():
    import capri_runtime.continuous_agent_loop_patterns as m
    r1 = m.continuous_agent_loop_patterns_anti_cost_drift_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.continuous_agent_loop_patterns_anti_cost_drift_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_continuous_agent_loop_patterns_anti_missing_recovery_decision():
    import capri_runtime.continuous_agent_loop_patterns as m
    r1 = m.continuous_agent_loop_patterns_anti_missing_recovery_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.continuous_agent_loop_patterns_anti_missing_recovery_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_continuous_agent_loop_patterns_anti_gate_bypass_decision():
    import capri_runtime.continuous_agent_loop_patterns as m
    r1 = m.continuous_agent_loop_patterns_anti_gate_bypass_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.continuous_agent_loop_patterns_anti_gate_bypass_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
