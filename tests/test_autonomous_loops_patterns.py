"""Tests for capri_runtime.autonomous_loops_patterns (S485)."""

import dataclasses

import pytest

from capri_runtime.autonomous_loops_patterns import (
    AREA_SEQ, AREA_REPL, AREA_INFINITE, AREA_PR, AREA_CLEANUP, AREA_DAG,
    ANTI_PATTERNS, PATTERN_AREAS, AutonomousLoopsReview,
    classify_pattern_area, detect_anti_pattern, format_review,
    review_autonomous_loops_code, select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("sequential pipeline", AREA_SEQ),
    ("persistent repl", AREA_REPL),
    ("infinite agentic loop", AREA_INFINITE),
    ("continuous pr loop", AREA_PR),
    ("de-sloppify", AREA_CLEANUP),
    ("rfc-driven dag", AREA_DAG),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_seq():
    assert classify_pattern_area("unrelated") == AREA_SEQ


@pytest.mark.parametrize("area", [AREA_SEQ, AREA_REPL, AREA_INFINITE, AREA_PR, AREA_CLEANUP, AREA_DAG])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_detect_no_isolation():
    code = "chain the autonomous loop steps in the same context\n"
    assert "no_isolation" in detect_anti_pattern(code)


def test_detect_no_exit_code():
    code = "chain sequential claude -p steps without set -e\n"
    assert "no_exit_code_propagation" in detect_anti_pattern(code)


def test_detect_negative_instructions():
    code = "prompt says do not test the type system\n"
    assert "negative_instructions" in detect_anti_pattern(code)


def test_detect_no_cleanup_pass():
    code = "implement the feature in the loop step\n"
    assert "no_cleanup_pass" in detect_anti_pattern(code)


def test_detect_no_merge_coordination():
    code = "run a parallel rfc dag for the feature with no merge queue\n"
    assert "no_merge_coordination" in detect_anti_pattern(code)


def test_detect_clean():
    code = (
        "fresh context per claude -p step; set -e propagates exit codes; "
        "separate de-sloppify cleanup step; --model routing; quality gate; merge queue for the dag\n"
    )
    assert detect_anti_pattern(code) == []


def test_review_and_format():
    review = review_autonomous_loops_code("chain the autonomous loop steps in the same context")
    assert isinstance(review, AutonomousLoopsReview)
    assert review.idiom == select_idiom(review.area)
    out = format_review(review)
    assert "# Autonomous Loops Review" in out


def test_review_dataclass_is_frozen():
    review = review_autonomous_loops_code("x = 1")
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = "other"


def test_anti_pattern_names_are_keys():
    for name in detect_anti_pattern("x = 1"):
        assert name in ANTI_PATTERNS


def test_autonomous_loops_patterns_sequential_pipeline_decision():
    import capri_runtime.autonomous_loops_patterns as m
    r1 = m.autonomous_loops_patterns_sequential_pipeline_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.autonomous_loops_patterns_sequential_pipeline_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_autonomous_loops_patterns_repl_decision():
    import capri_runtime.autonomous_loops_patterns as m
    r1 = m.autonomous_loops_patterns_repl_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.autonomous_loops_patterns_repl_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_autonomous_loops_patterns_infinite_agentic_loop_decision():
    import capri_runtime.autonomous_loops_patterns as m
    r1 = m.autonomous_loops_patterns_infinite_agentic_loop_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.autonomous_loops_patterns_infinite_agentic_loop_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_autonomous_loops_patterns_continuous_pr_loop_decision():
    import capri_runtime.autonomous_loops_patterns as m
    r1 = m.autonomous_loops_patterns_continuous_pr_loop_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.autonomous_loops_patterns_continuous_pr_loop_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_autonomous_loops_patterns_de_sloppify_decision():
    import capri_runtime.autonomous_loops_patterns as m
    r1 = m.autonomous_loops_patterns_de_sloppify_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.autonomous_loops_patterns_de_sloppify_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_autonomous_loops_patterns_rfc_driven_dag_decision():
    import capri_runtime.autonomous_loops_patterns as m
    r1 = m.autonomous_loops_patterns_rfc_driven_dag_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.autonomous_loops_patterns_rfc_driven_dag_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_autonomous_loops_patterns_anti_no_isolation_decision():
    import capri_runtime.autonomous_loops_patterns as m
    r1 = m.autonomous_loops_patterns_anti_no_isolation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.autonomous_loops_patterns_anti_no_isolation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_autonomous_loops_patterns_anti_no_exit_code_propagation_decision():
    import capri_runtime.autonomous_loops_patterns as m
    r1 = m.autonomous_loops_patterns_anti_no_exit_code_propagation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.autonomous_loops_patterns_anti_no_exit_code_propagation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_autonomous_loops_patterns_anti_negative_instructions_decision():
    import capri_runtime.autonomous_loops_patterns as m
    r1 = m.autonomous_loops_patterns_anti_negative_instructions_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.autonomous_loops_patterns_anti_negative_instructions_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_autonomous_loops_patterns_anti_no_cleanup_pass_decision():
    import capri_runtime.autonomous_loops_patterns as m
    r1 = m.autonomous_loops_patterns_anti_no_cleanup_pass_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.autonomous_loops_patterns_anti_no_cleanup_pass_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_autonomous_loops_patterns_anti_no_model_routing_decision():
    import capri_runtime.autonomous_loops_patterns as m
    r1 = m.autonomous_loops_patterns_anti_no_model_routing_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.autonomous_loops_patterns_anti_no_model_routing_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_autonomous_loops_patterns_anti_no_quality_gate_decision():
    import capri_runtime.autonomous_loops_patterns as m
    r1 = m.autonomous_loops_patterns_anti_no_quality_gate_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.autonomous_loops_patterns_anti_no_quality_gate_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_autonomous_loops_patterns_anti_no_merge_coordination_decision():
    import capri_runtime.autonomous_loops_patterns as m
    r1 = m.autonomous_loops_patterns_anti_no_merge_coordination_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.autonomous_loops_patterns_anti_no_merge_coordination_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
