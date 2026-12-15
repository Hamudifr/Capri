"""Tests for capri_runtime.agent_architecture_audit_patterns (S470)."""

import dataclasses

import pytest

from capri_runtime.agent_architecture_audit_patterns import (
    AREA_WRAPPER, AREA_MEMORY, AREA_TOOLS, AREA_RENDER, AREA_HIDDEN, AREA_EVIDENCE,
    ANTI_PATTERNS, PATTERN_AREAS, AgentArchitectureAuditReview,
    classify_pattern_area, detect_anti_pattern, format_review,
    review_agent_architecture_audit_code, select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("wrapper regression", AREA_WRAPPER),
    ("memory contamination", AREA_MEMORY),
    ("tool discipline failure", AREA_TOOLS),
    ("rendering corruption", AREA_RENDER),
    ("hidden agent layers", AREA_HIDDEN),
    ("evidence gathering", AREA_EVIDENCE),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_evidence():
    assert classify_pattern_area("unrelated") == AREA_EVIDENCE


@pytest.mark.parametrize("area", [AREA_WRAPPER, AREA_MEMORY, AREA_TOOLS, AREA_RENDER, AREA_HIDDEN, AREA_EVIDENCE])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_detect_wrapper_regression():
    code = "wrapper prompt layer degrades the base model answer\n"
    assert "wrapper_regression" in detect_anti_pattern(code)


def test_detect_memory_contamination():
    code = "memory retrieval leaks stale context into new conversations\n"
    assert "memory_contamination" in detect_anti_pattern(code)


def test_detect_tool_discipline():
    code = "tool requirement only in prompt text, model skips the tool\n"
    assert "tool_discipline_failure" in detect_anti_pattern(code)


def test_detect_rendering_corruption():
    code = "transport layer rewrites the valid answer before delivery\n"
    assert "rendering_corruption" in detect_anti_pattern(code)


def test_detect_hidden_layers():
    code = "silent repair agent runs a second llm pass without a contract\n"
    assert "hidden_agent_layers" in detect_anti_pattern(code)


def test_detect_clean():
    code = "code-gate tool requirements; pass-through delivery; typed envelopes\n"
    assert detect_anti_pattern(code) == []


def test_review_and_format():
    review = review_agent_architecture_audit_code("wrapper prompt layer degrades the base model")
    assert isinstance(review, AgentArchitectureAuditReview)
    assert review.idiom == select_idiom(review.area)
    out = format_review(review)
    assert "# Agent Architecture Audit Review" in out


def test_review_dataclass_is_frozen():
    review = review_agent_architecture_audit_code("x = 1")
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = "other"


def test_anti_pattern_names_are_keys():
    for name in detect_anti_pattern("x = 1"):
        assert name in ANTI_PATTERNS


def test_agent_architecture_audit_patterns_wrapper_regression_decision():
    import capri_runtime.agent_architecture_audit_patterns as m
    r1 = m.agent_architecture_audit_patterns_wrapper_regression_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.agent_architecture_audit_patterns_wrapper_regression_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_agent_architecture_audit_patterns_memory_contamination_decision():
    import capri_runtime.agent_architecture_audit_patterns as m
    r1 = m.agent_architecture_audit_patterns_memory_contamination_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.agent_architecture_audit_patterns_memory_contamination_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_agent_architecture_audit_patterns_tool_discipline_decision():
    import capri_runtime.agent_architecture_audit_patterns as m
    r1 = m.agent_architecture_audit_patterns_tool_discipline_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.agent_architecture_audit_patterns_tool_discipline_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_agent_architecture_audit_patterns_rendering_corruption_decision():
    import capri_runtime.agent_architecture_audit_patterns as m
    r1 = m.agent_architecture_audit_patterns_rendering_corruption_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.agent_architecture_audit_patterns_rendering_corruption_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_agent_architecture_audit_patterns_hidden_agent_layers_decision():
    import capri_runtime.agent_architecture_audit_patterns as m
    r1 = m.agent_architecture_audit_patterns_hidden_agent_layers_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.agent_architecture_audit_patterns_hidden_agent_layers_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_agent_architecture_audit_patterns_evidence_gathering_decision():
    import capri_runtime.agent_architecture_audit_patterns as m
    r1 = m.agent_architecture_audit_patterns_evidence_gathering_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.agent_architecture_audit_patterns_evidence_gathering_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_agent_architecture_audit_patterns_anti_wrapper_regression_decision():
    import capri_runtime.agent_architecture_audit_patterns as m
    r1 = m.agent_architecture_audit_patterns_anti_wrapper_regression_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.agent_architecture_audit_patterns_anti_wrapper_regression_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_agent_architecture_audit_patterns_anti_memory_contamination_decision():
    import capri_runtime.agent_architecture_audit_patterns as m
    r1 = m.agent_architecture_audit_patterns_anti_memory_contamination_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.agent_architecture_audit_patterns_anti_memory_contamination_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_agent_architecture_audit_patterns_anti_tool_discipline_failure_decision():
    import capri_runtime.agent_architecture_audit_patterns as m
    r1 = m.agent_architecture_audit_patterns_anti_tool_discipline_failure_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.agent_architecture_audit_patterns_anti_tool_discipline_failure_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_agent_architecture_audit_patterns_anti_rendering_corruption_decision():
    import capri_runtime.agent_architecture_audit_patterns as m
    r1 = m.agent_architecture_audit_patterns_anti_rendering_corruption_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.agent_architecture_audit_patterns_anti_rendering_corruption_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_agent_architecture_audit_patterns_anti_hidden_agent_layers_decision():
    import capri_runtime.agent_architecture_audit_patterns as m
    r1 = m.agent_architecture_audit_patterns_anti_hidden_agent_layers_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.agent_architecture_audit_patterns_anti_hidden_agent_layers_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_agent_architecture_audit_patterns_anti_no_evidence_gathering_decision():
    import capri_runtime.agent_architecture_audit_patterns as m
    r1 = m.agent_architecture_audit_patterns_anti_no_evidence_gathering_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.agent_architecture_audit_patterns_anti_no_evidence_gathering_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
