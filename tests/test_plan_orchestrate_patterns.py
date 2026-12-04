"""Tests for capri_runtime.plan_orchestrate_patterns (S493)."""

import dataclasses

import pytest

from capri_runtime.plan_orchestrate_patterns import (
    AREA_GATE, AREA_SCOPE_MAP, AREA_STEP_TEXT, AREA_EXECUTION, AREA_PLAN_SOURCE,
    AREA_BLOCKED, ANTI_PATTERNS, PATTERN_AREAS, PlanOrchestrateReview,
    classify_pattern_area, detect_anti_pattern, format_review,
    review_plan_orchestrate_code, select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("fail closed gate", AREA_GATE),
    ("scope command map", AREA_SCOPE_MAP),
    ("step prompt text", AREA_STEP_TEXT),
    ("per step execution", AREA_EXECUTION),
    ("plan source", AREA_PLAN_SOURCE),
    ("blocked steps", AREA_BLOCKED),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_gate():
    assert classify_pattern_area("unrelated") == AREA_GATE


@pytest.mark.parametrize("area", [AREA_GATE, AREA_SCOPE_MAP, AREA_STEP_TEXT, AREA_EXECUTION, AREA_PLAN_SOURCE, AREA_BLOCKED])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_detect_unscoped_command():
    code = "execute commands freely with no restrictions\n"
    assert "unscoped_command" in detect_anti_pattern(code)


def test_detect_wrong_command_map():
    code = "map each plan step to a command without scope rules\n"
    assert "wrong_command_map" in detect_anti_pattern(code)


def test_detect_bare_step_text():
    code = "the step command uses bare prompt text\n"
    assert "bare_step_text" in detect_anti_pattern(code)


def test_detect_non_plan_step():
    code = "execute the step immediately\n"
    assert "non_plan_step" in detect_anti_pattern(code)


def test_detect_unprompted_freeform():
    code = "run free-form prompt text\n"
    assert "unprompted_freeform" in detect_anti_pattern(code)


def test_detect_no_plan_source():
    code = "orchestrate reading the plan without an artifact\n"
    assert "no_plan_source" in detect_anti_pattern(code)


def test_detect_plan_without_step_ids():
    code = "plan steps have no ids\n"
    assert "plan_without_step_ids" in detect_anti_pattern(code)


def test_detect_ignores_blocked_steps():
    code = "blocked steps are skipped silently\n"
    assert "ignores_blocked_steps" in detect_anti_pattern(code)


def test_detect_clean():
    code = "scope-carrying gate allows commands; map steps to orch commands; step text has [Plan: path#step-id]\n"
    assert detect_anti_pattern(code) == []


def test_review_is_frozen_dataclass():
    review = review_plan_orchestrate_code("fail closed gate")
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = "other"
    assert review.area == AREA_GATE
    assert review.anti_patterns == ()


def test_format_review_renders_fields():
    review = review_plan_orchestrate_code("blocked steps")
    text = format_review(review)
    assert "# Plan Orchestrate Review" in text
    assert f"area: {AREA_BLOCKED}" in text
    assert "idiom:" in text


def test_plan_orchestrate_patterns_fail_closed_gate_decision():
    import capri_runtime.plan_orchestrate_patterns as m
    r1 = m.plan_orchestrate_patterns_fail_closed_gate_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.plan_orchestrate_patterns_fail_closed_gate_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_plan_orchestrate_patterns_scope_command_map_decision():
    import capri_runtime.plan_orchestrate_patterns as m
    r1 = m.plan_orchestrate_patterns_scope_command_map_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.plan_orchestrate_patterns_scope_command_map_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_plan_orchestrate_patterns_step_prompt_text_decision():
    import capri_runtime.plan_orchestrate_patterns as m
    r1 = m.plan_orchestrate_patterns_step_prompt_text_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.plan_orchestrate_patterns_step_prompt_text_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_plan_orchestrate_patterns_per_step_execution_decision():
    import capri_runtime.plan_orchestrate_patterns as m
    r1 = m.plan_orchestrate_patterns_per_step_execution_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.plan_orchestrate_patterns_per_step_execution_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_plan_orchestrate_patterns_plan_source_decision():
    import capri_runtime.plan_orchestrate_patterns as m
    r1 = m.plan_orchestrate_patterns_plan_source_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.plan_orchestrate_patterns_plan_source_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_plan_orchestrate_patterns_blocked_steps_decision():
    import capri_runtime.plan_orchestrate_patterns as m
    r1 = m.plan_orchestrate_patterns_blocked_steps_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.plan_orchestrate_patterns_blocked_steps_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_plan_orchestrate_patterns_anti_unscoped_command_decision():
    import capri_runtime.plan_orchestrate_patterns as m
    r1 = m.plan_orchestrate_patterns_anti_unscoped_command_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.plan_orchestrate_patterns_anti_unscoped_command_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_plan_orchestrate_patterns_anti_wrong_command_map_decision():
    import capri_runtime.plan_orchestrate_patterns as m
    r1 = m.plan_orchestrate_patterns_anti_wrong_command_map_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.plan_orchestrate_patterns_anti_wrong_command_map_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_plan_orchestrate_patterns_anti_bare_step_text_decision():
    import capri_runtime.plan_orchestrate_patterns as m
    r1 = m.plan_orchestrate_patterns_anti_bare_step_text_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.plan_orchestrate_patterns_anti_bare_step_text_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_plan_orchestrate_patterns_anti_non_plan_step_decision():
    import capri_runtime.plan_orchestrate_patterns as m
    r1 = m.plan_orchestrate_patterns_anti_non_plan_step_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.plan_orchestrate_patterns_anti_non_plan_step_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_plan_orchestrate_patterns_anti_unprompted_freeform_decision():
    import capri_runtime.plan_orchestrate_patterns as m
    r1 = m.plan_orchestrate_patterns_anti_unprompted_freeform_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.plan_orchestrate_patterns_anti_unprompted_freeform_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_plan_orchestrate_patterns_anti_no_plan_source_decision():
    import capri_runtime.plan_orchestrate_patterns as m
    r1 = m.plan_orchestrate_patterns_anti_no_plan_source_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.plan_orchestrate_patterns_anti_no_plan_source_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_plan_orchestrate_patterns_anti_plan_without_step_ids_decision():
    import capri_runtime.plan_orchestrate_patterns as m
    r1 = m.plan_orchestrate_patterns_anti_plan_without_step_ids_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.plan_orchestrate_patterns_anti_plan_without_step_ids_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_plan_orchestrate_patterns_anti_ignores_blocked_steps_decision():
    import capri_runtime.plan_orchestrate_patterns as m
    r1 = m.plan_orchestrate_patterns_anti_ignores_blocked_steps_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.plan_orchestrate_patterns_anti_ignores_blocked_steps_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
