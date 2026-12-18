"""Tests for capri_runtime.agent_harness_construction_patterns (S472)."""

import dataclasses

import pytest

from capri_runtime.agent_harness_construction_patterns import (
    AREA_ACTION, AREA_OBSERVATION, AREA_RECOVERY, AREA_CONTEXT, AREA_ARCH, AREA_VERIFY,
    ANTI_PATTERNS, PATTERN_AREAS, AgentHarnessConstructionReview,
    classify_pattern_area, detect_anti_pattern, format_review,
    review_agent_harness_construction_code, select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("action space design", AREA_ACTION),
    ("observation formatting", AREA_OBSERVATION),
    ("error recovery contract", AREA_RECOVERY),
    ("context budgeting", AREA_CONTEXT),
    ("react architecture", AREA_ARCH),
    ("completion check", AREA_VERIFY),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_action():
    assert classify_pattern_area("unrelated") == AREA_ACTION


@pytest.mark.parametrize("area", [AREA_ACTION, AREA_OBSERVATION, AREA_RECOVERY, AREA_CONTEXT, AREA_ARCH, AREA_VERIFY])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_detect_overlapping_tools():
    code = "too many tools with overlapping semantics and no granularity\n"
    assert "overlapping_tools" in detect_anti_pattern(code)


def test_detect_opaque_output():
    code = "tool output is raw and opaque with no recovery hint\n"
    assert "opaque_output" in detect_anti_pattern(code)


def test_detect_error_only():
    code = "error response returned with no next steps\n"
    assert "error_only_output" in detect_anti_pattern(code)


def test_detect_context_overloading():
    code = "context overloaded with irrelevant inline references\n"
    assert "context_overloading" in detect_anti_pattern(code)


def test_detect_clean():
    code = (
        "micro-tool for deploy; status/summary/next_actions/artifacts; "
        "error path with retry and stop; minimal invariant prompt\n"
    )
    assert detect_anti_pattern(code) == []


def test_review_and_format():
    review = review_agent_harness_construction_code("too many tools with overlapping semantics")
    assert isinstance(review, AgentHarnessConstructionReview)
    assert review.idiom == select_idiom(review.area)
    out = format_review(review)
    assert "# Agent Harness Construction Review" in out


def test_review_dataclass_is_frozen():
    review = review_agent_harness_construction_code("x = 1")
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = "other"


def test_anti_pattern_names_are_keys():
    for name in detect_anti_pattern("x = 1"):
        assert name in ANTI_PATTERNS


def test_agent_harness_construction_patterns_action_space_decision():
    import capri_runtime.agent_harness_construction_patterns as m
    r1 = m.agent_harness_construction_patterns_action_space_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.agent_harness_construction_patterns_action_space_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_agent_harness_construction_patterns_observation_design_decision():
    import capri_runtime.agent_harness_construction_patterns as m
    r1 = m.agent_harness_construction_patterns_observation_design_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.agent_harness_construction_patterns_observation_design_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_agent_harness_construction_patterns_error_recovery_decision():
    import capri_runtime.agent_harness_construction_patterns as m
    r1 = m.agent_harness_construction_patterns_error_recovery_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.agent_harness_construction_patterns_error_recovery_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_agent_harness_construction_patterns_context_budgeting_decision():
    import capri_runtime.agent_harness_construction_patterns as m
    r1 = m.agent_harness_construction_patterns_context_budgeting_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.agent_harness_construction_patterns_context_budgeting_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_agent_harness_construction_patterns_architecture_pattern_decision():
    import capri_runtime.agent_harness_construction_patterns as m
    r1 = m.agent_harness_construction_patterns_architecture_pattern_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.agent_harness_construction_patterns_architecture_pattern_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_agent_harness_construction_patterns_completion_verification_decision():
    import capri_runtime.agent_harness_construction_patterns as m
    r1 = m.agent_harness_construction_patterns_completion_verification_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.agent_harness_construction_patterns_completion_verification_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_agent_harness_construction_patterns_anti_overlapping_tools_decision():
    import capri_runtime.agent_harness_construction_patterns as m
    r1 = m.agent_harness_construction_patterns_anti_overlapping_tools_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.agent_harness_construction_patterns_anti_overlapping_tools_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_agent_harness_construction_patterns_anti_opaque_output_decision():
    import capri_runtime.agent_harness_construction_patterns as m
    r1 = m.agent_harness_construction_patterns_anti_opaque_output_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.agent_harness_construction_patterns_anti_opaque_output_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_agent_harness_construction_patterns_anti_error_only_output_decision():
    import capri_runtime.agent_harness_construction_patterns as m
    r1 = m.agent_harness_construction_patterns_anti_error_only_output_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.agent_harness_construction_patterns_anti_error_only_output_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_agent_harness_construction_patterns_anti_context_overloading_decision():
    import capri_runtime.agent_harness_construction_patterns as m
    r1 = m.agent_harness_construction_patterns_anti_context_overloading_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.agent_harness_construction_patterns_anti_context_overloading_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_agent_harness_construction_patterns_anti_no_completion_check_decision():
    import capri_runtime.agent_harness_construction_patterns as m
    r1 = m.agent_harness_construction_patterns_anti_no_completion_check_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.agent_harness_construction_patterns_anti_no_completion_check_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_agent_harness_construction_patterns_anti_catch_all_tool_decision():
    import capri_runtime.agent_harness_construction_patterns as m
    r1 = m.agent_harness_construction_patterns_anti_catch_all_tool_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.agent_harness_construction_patterns_anti_catch_all_tool_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
