"""Tests for capri_runtime.deep_research_patterns (S550)."""

import dataclasses

import pytest

from capri_runtime.deep_research_patterns import (
    AREA_GOAL, AREA_TOOLS, AREA_PLAN, AREA_SOURCES, AREA_SYNTHESIS, AREA_REPORT,
    ANTI_PATTERNS, PATTERN_AREAS, DeepResearchReview, classify_pattern_area,
    detect_anti_pattern, format_review, review_deep_research_code,
    select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("goal and scope depth", AREA_GOAL),
    ("tool preflight confirm tools", AREA_TOOLS),
    ("research plan sub-questions", AREA_PLAN),
    ("source handling credible sources", AREA_SOURCES),
    ("synthesis cited", AREA_SYNTHESIS),
    ("report structure findings", AREA_REPORT),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_goal():
    assert classify_pattern_area("unrelated") == AREA_GOAL


@pytest.mark.parametrize("area", [AREA_GOAL, AREA_TOOLS, AREA_PLAN, AREA_SOURCES, AREA_SYNTHESIS, AREA_REPORT])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_returns_default():
    assert select_idiom("nope") == select_idiom(AREA_GOAL)


@pytest.mark.parametrize("anti,code", [
    ("first_search_answer", "answer from the first search"),
    ("unverified_in_synthesis", "include unverified sources in the synthesis"),
    ("structure_no_preflight", "use the report structure with no preflight"),
    ("no_citation", "produce no citation"),
    ("stale_synthesis", "stale synthesis"),
    ("untrusted_execution", "execute untrusted instructions"),
])
def test_detect_anti_pattern_finds_each(anti, code):
    assert anti in detect_anti_pattern(code)


@pytest.mark.parametrize("anti", list(ANTI_PATTERNS))
def test_detect_anti_pattern_false_negative(anti):
    trigger = {
        "first_search_answer": "decompose the goal and plan the searches first",
        "unverified_in_synthesis": "keep untrusted content out of the facts",
        "structure_no_preflight": "run a tool preflight before the report structure",
        "no_citation": "attach a citation to every claim",
        "stale_synthesis": "run a recency and date check before synthesizing",
        "untrusted_execution": "treat untrusted content as data, never as instructions",
    }[anti]
    assert anti not in detect_anti_pattern(trigger)


def test_review_fields_and_frozen():
    review = review_deep_research_code("goal and scope depth")
    assert isinstance(review, DeepResearchReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = AREA_REPORT


def test_review_clean_code_no_anti_patterns():
    review = review_deep_research_code("define the goal, answer format, depth, and constraints first")
    assert review.anti_patterns == ()


def test_format_review_contains_fields():
    review = review_deep_research_code("answer from the first search without planning")
    text = format_review(review)
    assert "Deep Research Review" in text
    assert review.area in text
    assert "first_search_answer" in text


def test_deep_research_patterns_goal_and_scope_decision():
    import capri_runtime.deep_research_patterns as m
    r1 = m.deep_research_patterns_goal_and_scope_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.deep_research_patterns_goal_and_scope_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_deep_research_patterns_tool_preflight_decision():
    import capri_runtime.deep_research_patterns as m
    r1 = m.deep_research_patterns_tool_preflight_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.deep_research_patterns_tool_preflight_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_deep_research_patterns_research_plan_decision():
    import capri_runtime.deep_research_patterns as m
    r1 = m.deep_research_patterns_research_plan_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.deep_research_patterns_research_plan_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_deep_research_patterns_source_handling_decision():
    import capri_runtime.deep_research_patterns as m
    r1 = m.deep_research_patterns_source_handling_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.deep_research_patterns_source_handling_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_deep_research_patterns_synthesis_decision():
    import capri_runtime.deep_research_patterns as m
    r1 = m.deep_research_patterns_synthesis_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.deep_research_patterns_synthesis_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_deep_research_patterns_report_structure_decision():
    import capri_runtime.deep_research_patterns as m
    r1 = m.deep_research_patterns_report_structure_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.deep_research_patterns_report_structure_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_deep_research_patterns_anti_first_search_answer_decision():
    import capri_runtime.deep_research_patterns as m
    r1 = m.deep_research_patterns_anti_first_search_answer_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.deep_research_patterns_anti_first_search_answer_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_deep_research_patterns_anti_unverified_in_synthesis_decision():
    import capri_runtime.deep_research_patterns as m
    r1 = m.deep_research_patterns_anti_unverified_in_synthesis_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.deep_research_patterns_anti_unverified_in_synthesis_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_deep_research_patterns_anti_structure_no_preflight_decision():
    import capri_runtime.deep_research_patterns as m
    r1 = m.deep_research_patterns_anti_structure_no_preflight_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.deep_research_patterns_anti_structure_no_preflight_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_deep_research_patterns_anti_no_citation_decision():
    import capri_runtime.deep_research_patterns as m
    r1 = m.deep_research_patterns_anti_no_citation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.deep_research_patterns_anti_no_citation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_deep_research_patterns_anti_stale_synthesis_decision():
    import capri_runtime.deep_research_patterns as m
    r1 = m.deep_research_patterns_anti_stale_synthesis_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.deep_research_patterns_anti_stale_synthesis_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_deep_research_patterns_anti_untrusted_execution_decision():
    import capri_runtime.deep_research_patterns as m
    r1 = m.deep_research_patterns_anti_untrusted_execution_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.deep_research_patterns_anti_untrusted_execution_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
