"""Tests for capri_runtime.dev_team_patterns (S514)."""

import dataclasses

import pytest

from capri_runtime.dev_team_patterns import (
    AREA_ROLES, AREA_PARALLEL, AREA_CONTEXT, AREA_SYNTHESIS, AREA_PERSONAS, AREA_GUARDRAILS,
    ANTI_PATTERNS, PATTERN_AREAS, DevTeamReview, classify_pattern_area,
    detect_anti_pattern, format_review, review_dev_team_code,
    select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("preset roles pm", AREA_ROLES),
    ("parallel launch same turn", AREA_PARALLEL),
    ("bounded context 150-word", AREA_CONTEXT),
    ("synthesis cross-role", AREA_SYNTHESIS),
    ("analysis-only personas", AREA_PERSONAS),
    ("guardrails untrusted", AREA_GUARDRAILS),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_roles():
    assert classify_pattern_area("unrelated") == AREA_ROLES


@pytest.mark.parametrize("area", [AREA_ROLES, AREA_PARALLEL, AREA_CONTEXT, AREA_SYNTHESIS, AREA_PERSONAS, AREA_GUARDRAILS])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_falls_back():
    assert select_idiom("bogus") == select_idiom(AREA_ROLES)


@pytest.mark.parametrize("name", sorted(ANTI_PATTERNS))
def test_anti_patterns_have_descriptions(name):
    assert isinstance(ANTI_PATTERNS[name], str) and ANTI_PATTERNS[name]


def test_detect_no_anti_pattern():
    assert detect_anti_pattern("four roles in parallel with a bounded summary and synthesis") == []


def test_detect_sequential_personas():
    assert "sequential_personas" in detect_anti_pattern("personas run sequentially one by one")


def test_detect_raw_context_file():
    assert "raw_context_file" in detect_anti_pattern("pass the raw file content, raw context")


def test_detect_missing_synthesis():
    assert "missing_synthesis" in detect_anti_pattern("skip synthesis of the responses")


def test_detect_stateful_personas():
    assert "stateful_personas" in detect_anti_pattern("personas edit files and change repo state")


def test_detect_unbounded_prompt():
    assert "unbounded_prompt" in detect_anti_pattern("paste the entire transcript, unbounded prompt")


def test_detect_code_review_use():
    assert "code_review_use" in detect_anti_pattern("dev-team code review of a diff")


def test_detect_missing_guardrails():
    assert "missing_guardrails" in detect_anti_pattern("context summary with no guardrails")


def test_review_is_frozen_dataclass():
    review = review_dev_team_code("preset roles")
    assert isinstance(review, DevTeamReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = "x"
    assert review.area == AREA_ROLES
    assert isinstance(review.anti_patterns, tuple)


def test_review_anti_patterns_detected():
    review = review_dev_team_code("personas run sequentially and skip synthesis")
    assert "sequential_personas" in review.anti_patterns
    assert "missing_synthesis" in review.anti_patterns


def test_format_review_renders():
    review = review_dev_team_code("preset roles")
    text = format_review(review)
    assert "Dev Team" in text
    assert review.area in text
    assert review.idiom in text


def test_format_review_with_anti_patterns():
    review = review_dev_team_code("raw file content passed, raw context")
    text = format_review(review)
    assert "raw_context_file" in text


def test_dev_team_patterns_preset_roles_decision():
    import capri_runtime.dev_team_patterns as m
    r1 = m.dev_team_patterns_preset_roles_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.dev_team_patterns_preset_roles_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_dev_team_patterns_parallel_launch_decision():
    import capri_runtime.dev_team_patterns as m
    r1 = m.dev_team_patterns_parallel_launch_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.dev_team_patterns_parallel_launch_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_dev_team_patterns_bounded_context_decision():
    import capri_runtime.dev_team_patterns as m
    r1 = m.dev_team_patterns_bounded_context_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.dev_team_patterns_bounded_context_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_dev_team_patterns_synthesis_decision():
    import capri_runtime.dev_team_patterns as m
    r1 = m.dev_team_patterns_synthesis_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.dev_team_patterns_synthesis_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_dev_team_patterns_analysis_only_decision():
    import capri_runtime.dev_team_patterns as m
    r1 = m.dev_team_patterns_analysis_only_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.dev_team_patterns_analysis_only_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_dev_team_patterns_guardrails_decision():
    import capri_runtime.dev_team_patterns as m
    r1 = m.dev_team_patterns_guardrails_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.dev_team_patterns_guardrails_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_dev_team_patterns_anti_sequential_personas_decision():
    import capri_runtime.dev_team_patterns as m
    r1 = m.dev_team_patterns_anti_sequential_personas_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.dev_team_patterns_anti_sequential_personas_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_dev_team_patterns_anti_raw_context_file_decision():
    import capri_runtime.dev_team_patterns as m
    r1 = m.dev_team_patterns_anti_raw_context_file_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.dev_team_patterns_anti_raw_context_file_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_dev_team_patterns_anti_missing_synthesis_decision():
    import capri_runtime.dev_team_patterns as m
    r1 = m.dev_team_patterns_anti_missing_synthesis_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.dev_team_patterns_anti_missing_synthesis_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_dev_team_patterns_anti_stateful_personas_decision():
    import capri_runtime.dev_team_patterns as m
    r1 = m.dev_team_patterns_anti_stateful_personas_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.dev_team_patterns_anti_stateful_personas_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_dev_team_patterns_anti_unbounded_prompt_decision():
    import capri_runtime.dev_team_patterns as m
    r1 = m.dev_team_patterns_anti_unbounded_prompt_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.dev_team_patterns_anti_unbounded_prompt_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_dev_team_patterns_anti_code_review_use_decision():
    import capri_runtime.dev_team_patterns as m
    r1 = m.dev_team_patterns_anti_code_review_use_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.dev_team_patterns_anti_code_review_use_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_dev_team_patterns_anti_missing_guardrails_decision():
    import capri_runtime.dev_team_patterns as m
    r1 = m.dev_team_patterns_anti_missing_guardrails_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.dev_team_patterns_anti_missing_guardrails_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
