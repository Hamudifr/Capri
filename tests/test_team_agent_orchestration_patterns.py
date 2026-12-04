"""Tests for capri_runtime.team_agent_orchestration_patterns (S513)."""

import dataclasses

import pytest

from capri_runtime.team_agent_orchestration_patterns import (
    AREA_CONTRACT, AREA_KANBAN, AREA_FLOW, AREA_CONTROL, AREA_MERGE, AREA_PRODUCT,
    ANTI_PATTERNS, PATTERN_AREAS, TeamAgentOrchestrationReview, classify_pattern_area,
    detect_anti_pattern, format_review, review_team_agent_orchestration_code,
    select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("teammate contract owner", AREA_CONTRACT),
    ("agent kanban", AREA_KANBAN),
    ("orchestration flow shape board", AREA_FLOW),
    ("control pane heartbeat", AREA_CONTROL),
    ("merge gates integrator", AREA_MERGE),
    ("product artifact runnable", AREA_PRODUCT),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_contract():
    assert classify_pattern_area("unrelated") == AREA_CONTRACT


@pytest.mark.parametrize("area", [AREA_CONTRACT, AREA_KANBAN, AREA_FLOW, AREA_CONTROL, AREA_MERGE, AREA_PRODUCT])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_falls_back():
    assert select_idiom("bogus") == select_idiom(AREA_CONTRACT)


@pytest.mark.parametrize("name", sorted(ANTI_PATTERNS))
def test_anti_patterns_have_descriptions(name):
    assert isinstance(ANTI_PATTERNS[name], str) and ANTI_PATTERNS[name]


def test_detect_no_anti_pattern():
    assert detect_anti_pattern("agents with owners, kanban, merge gates, and a control pane") == []


def test_detect_agent_soup():
    assert "agent_soup" in detect_anti_pattern("many agents running with no owner")


def test_detect_invisible_work():
    assert "invisible_work" in detect_anti_pattern("output exists only in a chat transcript, invisible work")


def test_detect_board_theater():
    assert "board_theater" in detect_anti_pattern("kanban board exists but cards no acceptance criteria")


def test_detect_overlapping_writes():
    assert "overlapping_writes" in detect_anti_pattern("parallel agents editing same files, overlapping")


def test_detect_no_product():
    assert "no_product" in detect_anti_pattern("process produces docs but no product, docs only")


def test_detect_missing_merge_gate():
    assert "missing_merge_gate" in detect_anti_pattern("merge without a gate, missing merge gate")


def test_detect_no_control_pane():
    assert "no_control_pane" in detect_anti_pattern("no control pane, cannot answer who owns")


def test_detect_no_skill_promotion():
    assert "no_skill_promotion" in detect_anti_pattern("card pattern never promoted to shared skill")


def test_review_is_frozen_dataclass():
    review = review_team_agent_orchestration_code("teammate contract")
    assert isinstance(review, TeamAgentOrchestrationReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = "x"
    assert review.area == AREA_CONTRACT
    assert isinstance(review.anti_patterns, tuple)


def test_review_anti_patterns_detected():
    review = review_team_agent_orchestration_code("many agents no owner, invisible work in chat")
    assert "agent_soup" in review.anti_patterns
    assert "invisible_work" in review.anti_patterns


def test_format_review_renders():
    review = review_team_agent_orchestration_code("teammate contract")
    text = format_review(review)
    assert "Team Agent Orchestration" in text
    assert review.area in text
    assert review.idiom in text


def test_format_review_with_anti_patterns():
    review = review_team_agent_orchestration_code("board theater, no acceptance criteria")
    text = format_review(review)
    assert "board_theater" in text


def test_team_agent_orchestration_patterns_teammate_contract_decision():
    import capri_runtime.team_agent_orchestration_patterns as m
    r1 = m.team_agent_orchestration_patterns_teammate_contract_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.team_agent_orchestration_patterns_teammate_contract_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_team_agent_orchestration_patterns_agent_kanban_decision():
    import capri_runtime.team_agent_orchestration_patterns as m
    r1 = m.team_agent_orchestration_patterns_agent_kanban_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.team_agent_orchestration_patterns_agent_kanban_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_team_agent_orchestration_patterns_orchestration_flow_decision():
    import capri_runtime.team_agent_orchestration_patterns as m
    r1 = m.team_agent_orchestration_patterns_orchestration_flow_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.team_agent_orchestration_patterns_orchestration_flow_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_team_agent_orchestration_patterns_control_pane_decision():
    import capri_runtime.team_agent_orchestration_patterns as m
    r1 = m.team_agent_orchestration_patterns_control_pane_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.team_agent_orchestration_patterns_control_pane_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_team_agent_orchestration_patterns_merge_gates_decision():
    import capri_runtime.team_agent_orchestration_patterns as m
    r1 = m.team_agent_orchestration_patterns_merge_gates_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.team_agent_orchestration_patterns_merge_gates_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_team_agent_orchestration_patterns_product_artifact_decision():
    import capri_runtime.team_agent_orchestration_patterns as m
    r1 = m.team_agent_orchestration_patterns_product_artifact_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.team_agent_orchestration_patterns_product_artifact_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_team_agent_orchestration_patterns_anti_agent_soup_decision():
    import capri_runtime.team_agent_orchestration_patterns as m
    r1 = m.team_agent_orchestration_patterns_anti_agent_soup_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.team_agent_orchestration_patterns_anti_agent_soup_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_team_agent_orchestration_patterns_anti_invisible_work_decision():
    import capri_runtime.team_agent_orchestration_patterns as m
    r1 = m.team_agent_orchestration_patterns_anti_invisible_work_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.team_agent_orchestration_patterns_anti_invisible_work_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_team_agent_orchestration_patterns_anti_board_theater_decision():
    import capri_runtime.team_agent_orchestration_patterns as m
    r1 = m.team_agent_orchestration_patterns_anti_board_theater_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.team_agent_orchestration_patterns_anti_board_theater_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_team_agent_orchestration_patterns_anti_overlapping_writes_decision():
    import capri_runtime.team_agent_orchestration_patterns as m
    r1 = m.team_agent_orchestration_patterns_anti_overlapping_writes_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.team_agent_orchestration_patterns_anti_overlapping_writes_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_team_agent_orchestration_patterns_anti_no_product_decision():
    import capri_runtime.team_agent_orchestration_patterns as m
    r1 = m.team_agent_orchestration_patterns_anti_no_product_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.team_agent_orchestration_patterns_anti_no_product_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_team_agent_orchestration_patterns_anti_missing_merge_gate_decision():
    import capri_runtime.team_agent_orchestration_patterns as m
    r1 = m.team_agent_orchestration_patterns_anti_missing_merge_gate_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.team_agent_orchestration_patterns_anti_missing_merge_gate_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_team_agent_orchestration_patterns_anti_no_control_pane_decision():
    import capri_runtime.team_agent_orchestration_patterns as m
    r1 = m.team_agent_orchestration_patterns_anti_no_control_pane_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.team_agent_orchestration_patterns_anti_no_control_pane_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_team_agent_orchestration_patterns_anti_no_skill_promotion_decision():
    import capri_runtime.team_agent_orchestration_patterns as m
    r1 = m.team_agent_orchestration_patterns_anti_no_skill_promotion_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.team_agent_orchestration_patterns_anti_no_skill_promotion_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
