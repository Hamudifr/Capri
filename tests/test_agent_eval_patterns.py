"""Tests for capri_runtime.agent_eval_patterns (S471)."""

import dataclasses

import pytest

from capri_runtime.agent_eval_patterns import (
    AREA_TASKS, AREA_METRICS, AREA_JUDGE, AREA_ISOLATION, AREA_COMPARE, AREA_REPORT,
    ANTI_PATTERNS, PATTERN_AREAS, AgentEvalReview,
    classify_pattern_area, detect_anti_pattern, format_review,
    review_agent_eval_code, select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("task definition", AREA_TASKS),
    ("pass rate cost time consistency", AREA_METRICS),
    ("judge pytest grep", AREA_JUDGE),
    ("worktree isolation", AREA_ISOLATION),
    ("compare runs", AREA_COMPARE),
    ("report table", AREA_REPORT),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_tasks():
    assert classify_pattern_area("unrelated") == AREA_TASKS


@pytest.mark.parametrize("area", [AREA_TASKS, AREA_METRICS, AREA_JUDGE, AREA_ISOLATION, AREA_COMPARE, AREA_REPORT])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_detect_no_pinned_commit():
    code = "repo: ./my-project\nprompt: add retry\n"
    assert "no_pinned_commit" in detect_anti_pattern(code)


def test_detect_no_deterministic_judge():
    code = "judge: llm only, no tests\n"
    assert "no_deterministic_judge" in detect_anti_pattern(code)


def test_detect_too_few_trials():
    code = "runs: 1\nagent: claude-code\n"
    assert "too_few_trials" in detect_anti_pattern(code)


def test_detect_no_cost_tracking():
    code = "metric: pass rate and time only\n"
    assert "no_cost_tracking" in detect_anti_pattern(code)


def test_detect_clean():
    code = (
        "repo: ./p\ncommit: 'abc1234'\njudge:\n  - type: pytest\n"
        "runs: 3\ncost: tracked\n"
    )
    assert detect_anti_pattern(code) == []


def test_review_and_format():
    review = review_agent_eval_code("repo: ./p\nprompt: add retry")
    assert isinstance(review, AgentEvalReview)
    assert review.idiom == select_idiom(review.area)
    out = format_review(review)
    assert "# Agent Eval Review" in out


def test_review_dataclass_is_frozen():
    review = review_agent_eval_code("x = 1")
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = "other"


def test_anti_pattern_names_are_keys():
    for name in detect_anti_pattern("x = 1"):
        assert name in ANTI_PATTERNS


def test_agent_eval_patterns_task_definitions_decision():
    import capri_runtime.agent_eval_patterns as m
    r1 = m.agent_eval_patterns_task_definitions_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.agent_eval_patterns_task_definitions_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_agent_eval_patterns_metrics_collected_decision():
    import capri_runtime.agent_eval_patterns as m
    r1 = m.agent_eval_patterns_metrics_collected_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.agent_eval_patterns_metrics_collected_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_agent_eval_patterns_judge_types_decision():
    import capri_runtime.agent_eval_patterns as m
    r1 = m.agent_eval_patterns_judge_types_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.agent_eval_patterns_judge_types_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_agent_eval_patterns_worktree_isolation_decision():
    import capri_runtime.agent_eval_patterns as m
    r1 = m.agent_eval_patterns_worktree_isolation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.agent_eval_patterns_worktree_isolation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_agent_eval_patterns_comparison_runs_decision():
    import capri_runtime.agent_eval_patterns as m
    r1 = m.agent_eval_patterns_comparison_runs_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.agent_eval_patterns_comparison_runs_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_agent_eval_patterns_report_output_decision():
    import capri_runtime.agent_eval_patterns as m
    r1 = m.agent_eval_patterns_report_output_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.agent_eval_patterns_report_output_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_agent_eval_patterns_anti_no_pinned_commit_decision():
    import capri_runtime.agent_eval_patterns as m
    r1 = m.agent_eval_patterns_anti_no_pinned_commit_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.agent_eval_patterns_anti_no_pinned_commit_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_agent_eval_patterns_anti_no_deterministic_judge_decision():
    import capri_runtime.agent_eval_patterns as m
    r1 = m.agent_eval_patterns_anti_no_deterministic_judge_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.agent_eval_patterns_anti_no_deterministic_judge_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_agent_eval_patterns_anti_too_few_trials_decision():
    import capri_runtime.agent_eval_patterns as m
    r1 = m.agent_eval_patterns_anti_too_few_trials_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.agent_eval_patterns_anti_too_few_trials_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_agent_eval_patterns_anti_no_cost_tracking_decision():
    import capri_runtime.agent_eval_patterns as m
    r1 = m.agent_eval_patterns_anti_no_cost_tracking_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.agent_eval_patterns_anti_no_cost_tracking_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_agent_eval_patterns_anti_no_worktree_isolation_decision():
    import capri_runtime.agent_eval_patterns as m
    r1 = m.agent_eval_patterns_anti_no_worktree_isolation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.agent_eval_patterns_anti_no_worktree_isolation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_agent_eval_patterns_anti_no_report_format_decision():
    import capri_runtime.agent_eval_patterns as m
    r1 = m.agent_eval_patterns_anti_no_report_format_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.agent_eval_patterns_anti_no_report_format_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
