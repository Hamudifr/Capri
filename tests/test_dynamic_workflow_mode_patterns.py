"""Tests for capri_runtime.dynamic_workflow_mode_patterns (S494)."""

import dataclasses

import pytest

from capri_runtime.dynamic_workflow_mode_patterns import (
    AREA_TEMPLATE, AREA_ACTIONS, AREA_SCOPE, AREA_GATE, AREA_EVAL, AREA_HANDOFF,
    ANTI_PATTERNS, PATTERN_AREAS, DynamicWorkflowModeReview, classify_pattern_area,
    detect_anti_pattern, format_review, review_dynamic_workflow_mode_code,
    select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("harness template", AREA_TEMPLATE),
    ("action bindings", AREA_ACTIONS),
    ("entity scope", AREA_SCOPE),
    ("eval gate", AREA_GATE),
    ("eval check", AREA_EVAL),
    ("handoff", AREA_HANDOFF),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_template():
    assert classify_pattern_area("unrelated") == AREA_TEMPLATE


@pytest.mark.parametrize("area", [AREA_TEMPLATE, AREA_ACTIONS, AREA_SCOPE, AREA_GATE, AREA_EVAL, AREA_HANDOFF])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_detect_memory_built():
    code = "build the workflow template from memory only\n"
    assert "memory_built" in detect_anti_pattern(code)


def test_detect_non_eval_gate():
    code = "declare the workflow task complete now\n"
    assert "non_eval_gate" in detect_anti_pattern(code)


def test_detect_action_not_bound():
    code = "the workflow task has actions without tools\n"
    assert "action_not_bound" in detect_anti_pattern(code)


def test_detect_scope_mismatch():
    code = "the task action exceeds the declared entity scope\n"
    assert "scope_mismatch" in detect_anti_pattern(code)


def test_detect_template_drift():
    code = "the workflow template drifts stale against the task\n"
    assert "template_drift" in detect_anti_pattern(code)


def test_detect_prompt_copy():
    code = "copy the whole prompt into the message\n"
    assert "prompt_copy" in detect_anti_pattern(code)


def test_detect_no_deterministic_pass():
    code = "the task eval gate has no fixed rule\n"
    assert "no_deterministic_pass" in detect_anti_pattern(code)


def test_detect_stale_bindings():
    code = "the action-to-tool bindings are stale and wrong\n"
    assert "stale_bindings" in detect_anti_pattern(code)


def test_detect_clean():
    code = "write the harness template; bind actions to tools; eval gate with deterministic pass\n"
    assert detect_anti_pattern(code) == []


def test_review_is_frozen_dataclass():
    review = review_dynamic_workflow_mode_code("eval gate")
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = "other"
    assert review.area == AREA_GATE
    assert review.anti_patterns == ()


def test_format_review_renders_fields():
    review = review_dynamic_workflow_mode_code("harness template")
    text = format_review(review)
    assert "# Dynamic Workflow Mode Review" in text
    assert f"area: {AREA_TEMPLATE}" in text
    assert "idiom:" in text
