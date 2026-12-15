"""Tests for capri_runtime.devfleet_patterns (S515)."""

import dataclasses

import pytest

from capri_runtime.devfleet_patterns import (
    AREA_PLAN, AREA_DAG, AREA_DISPATCH, AREA_ISOLATION, AREA_MONITOR, AREA_REPORTS,
    ANTI_PATTERNS, PATTERN_AREAS, DevFleetReview, classify_pattern_area,
    detect_anti_pattern, format_review, review_devfleet_code,
    select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("plan approval", AREA_PLAN),
    ("mission dag depends_on", AREA_DAG),
    ("dispatch chain root mission", AREA_DISPATCH),
    ("worktree isolation", AREA_ISOLATION),
    ("monitoring poll", AREA_MONITOR),
    ("structured reports", AREA_REPORTS),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_plan():
    assert classify_pattern_area("unrelated") == AREA_PLAN


@pytest.mark.parametrize("area", [AREA_PLAN, AREA_DAG, AREA_DISPATCH, AREA_ISOLATION, AREA_MONITOR, AREA_REPORTS])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_falls_back():
    assert select_idiom("bogus") == select_idiom(AREA_PLAN)


@pytest.mark.parametrize("name", sorted(ANTI_PATTERNS))
def test_anti_patterns_have_descriptions(name):
    assert isinstance(ANTI_PATTERNS[name], str) and ANTI_PATTERNS[name]


def test_detect_no_anti_pattern():
    assert detect_anti_pattern("approved plan, mission dag, worktree isolation, reports") == []


def test_detect_dispatch_no_plan():
    assert "dispatch_no_plan" in detect_anti_pattern("dispatch without plan approval")


def test_detect_circular_dag():
    assert "circular_dag" in detect_anti_pattern("mission depends_on has a cycle, circular")


def test_detect_no_worktree():
    assert "no_worktree" in detect_anti_pattern("agents share a checkout, no worktree")


def test_detect_missing_reports():
    assert "missing_reports" in detect_anti_pattern("mission completes with no report")


def test_detect_blocking_wait():
    assert "blocking_wait" in detect_anti_pattern("long wait_for_mission, block forever")


def test_detect_draft_missions():
    assert "draft_missions" in detect_anti_pattern("missions in draft with no auto_dispatch")


def test_detect_untrusted_mcp():
    assert "untrusted_mcp" in detect_anti_pattern("mcp localhost connection unverified")


def test_review_is_frozen_dataclass():
    review = review_devfleet_code("plan approval")
    assert isinstance(review, DevFleetReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = "x"
    assert review.area == AREA_PLAN
    assert isinstance(review.anti_patterns, tuple)


def test_review_anti_patterns_detected():
    review = review_devfleet_code("dispatch without plan and circular dag")
    assert "dispatch_no_plan" in review.anti_patterns
    assert "circular_dag" in review.anti_patterns


def test_format_review_renders():
    review = review_devfleet_code("plan approval")
    text = format_review(review)
    assert "DevFleet" in text
    assert review.area in text
    assert review.idiom in text


def test_format_review_with_anti_patterns():
    review = review_devfleet_code("mission completes with no report")
    text = format_review(review)
    assert "missing_reports" in text


def test_devfleet_patterns_plan_approval_decision():
    import capri_runtime.devfleet_patterns as m
    r1 = m.devfleet_patterns_plan_approval_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.devfleet_patterns_plan_approval_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_devfleet_patterns_mission_dag_decision():
    import capri_runtime.devfleet_patterns as m
    r1 = m.devfleet_patterns_mission_dag_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.devfleet_patterns_mission_dag_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_devfleet_patterns_dispatch_chain_decision():
    import capri_runtime.devfleet_patterns as m
    r1 = m.devfleet_patterns_dispatch_chain_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.devfleet_patterns_dispatch_chain_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_devfleet_patterns_worktree_isolation_decision():
    import capri_runtime.devfleet_patterns as m
    r1 = m.devfleet_patterns_worktree_isolation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.devfleet_patterns_worktree_isolation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_devfleet_patterns_monitoring_decision():
    import capri_runtime.devfleet_patterns as m
    r1 = m.devfleet_patterns_monitoring_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.devfleet_patterns_monitoring_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_devfleet_patterns_structured_reports_decision():
    import capri_runtime.devfleet_patterns as m
    r1 = m.devfleet_patterns_structured_reports_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.devfleet_patterns_structured_reports_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_devfleet_patterns_anti_dispatch_no_plan_decision():
    import capri_runtime.devfleet_patterns as m
    r1 = m.devfleet_patterns_anti_dispatch_no_plan_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.devfleet_patterns_anti_dispatch_no_plan_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_devfleet_patterns_anti_circular_dag_decision():
    import capri_runtime.devfleet_patterns as m
    r1 = m.devfleet_patterns_anti_circular_dag_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.devfleet_patterns_anti_circular_dag_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_devfleet_patterns_anti_no_worktree_decision():
    import capri_runtime.devfleet_patterns as m
    r1 = m.devfleet_patterns_anti_no_worktree_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.devfleet_patterns_anti_no_worktree_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_devfleet_patterns_anti_missing_reports_decision():
    import capri_runtime.devfleet_patterns as m
    r1 = m.devfleet_patterns_anti_missing_reports_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.devfleet_patterns_anti_missing_reports_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_devfleet_patterns_anti_blocking_wait_decision():
    import capri_runtime.devfleet_patterns as m
    r1 = m.devfleet_patterns_anti_blocking_wait_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.devfleet_patterns_anti_blocking_wait_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_devfleet_patterns_anti_draft_missions_decision():
    import capri_runtime.devfleet_patterns as m
    r1 = m.devfleet_patterns_anti_draft_missions_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.devfleet_patterns_anti_draft_missions_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_devfleet_patterns_anti_untrusted_mcp_decision():
    import capri_runtime.devfleet_patterns as m
    r1 = m.devfleet_patterns_anti_untrusted_mcp_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.devfleet_patterns_anti_untrusted_mcp_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
