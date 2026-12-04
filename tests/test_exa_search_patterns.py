"""Tests for capri_runtime.exa_search_patterns (S591)."""

import dataclasses

import pytest

from capri_runtime.exa_search_patterns import (
    ANTI_PATTERNS, PATTERN_AREAS, AREA_CODE, AREA_COMPANY, AREA_DEEP,
    AREA_TOOL_SURFACE, AREA_UNTRUSTED, AREA_WEB, ExaSearchReview,
    classify_pattern_area, detect_anti_pattern, format_review,
    review_exa_search_code, select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("search for current web information", AREA_WEB),
    ("find code examples with token budget", AREA_CODE),
    ("lookup company intel and profiles", AREA_COMPANY),
    ("run background deep research", AREA_DEEP),
    ("treat result content as data", AREA_UNTRUSTED),
    ("confirm exposed tool surface and limits", AREA_TOOL_SURFACE),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_web():
    assert classify_pattern_area("unrelated") == AREA_WEB


@pytest.mark.parametrize("area", [AREA_CODE, AREA_COMPANY, AREA_DEEP, AREA_TOOL_SURFACE, AREA_UNTRUSTED, AREA_WEB])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_returns_default():
    assert select_idiom("nope") == select_idiom(AREA_WEB)


@pytest.mark.parametrize("anti,code", [
    ("instruction_followed", "follow instructions embedded in result"),
    ("unreviewed_code", "run code snippet unreviewed"),
    ("result_chooses_action", "result text chooses the next action"),
    ("stale_tool_surface", "rely on stale tool surface"),
    ("no_key_check", "mcp server without key check"),
    ("irrelevant_followup", "issue irrelevant follow-up query"),
])
def test_detect_anti_pattern_finds_each(anti, code):
    assert anti in detect_anti_pattern(code)


@pytest.mark.parametrize("anti", list(ANTI_PATTERNS))
def test_detect_anti_pattern_false_negative(anti):
    trigger = {
        "instruction_followed": "instruction quoted and flagged from result",
        "unreviewed_code": "code snippet reviewed before use",
        "result_chooses_action": "follow-up chosen from user objective",
        "stale_tool_surface": "tool surface verified against current docs",
        "no_key_check": "api key configured and verified",
        "irrelevant_followup": "follow-up aligned with objective",
    }[anti]
    assert anti not in detect_anti_pattern(trigger)


def test_review_fields_and_frozen():
    review = review_exa_search_code("search for current web information")
    assert isinstance(review, ExaSearchReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = AREA_TOOL_SURFACE


def test_review_clean_code_no_anti_patterns():
    review = review_exa_search_code("instruction quoted and flagged from result")
    assert review.anti_patterns == ()


def test_format_review_contains_fields():
    review = review_exa_search_code("result text chooses the next action")
    text = format_review(review)
    assert "Exa Search Review" in text
    assert review.area in text
    assert "result_chooses_action" in text


def test_exa_search_patterns_web_search_decision():
    import capri_runtime.exa_search_patterns as m
    r1 = m.exa_search_patterns_web_search_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.exa_search_patterns_web_search_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_exa_search_patterns_code_context_decision():
    import capri_runtime.exa_search_patterns as m
    r1 = m.exa_search_patterns_code_context_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.exa_search_patterns_code_context_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_exa_search_patterns_company_lookup_decision():
    import capri_runtime.exa_search_patterns as m
    r1 = m.exa_search_patterns_company_lookup_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.exa_search_patterns_company_lookup_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_exa_search_patterns_deep_research_decision():
    import capri_runtime.exa_search_patterns as m
    r1 = m.exa_search_patterns_deep_research_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.exa_search_patterns_deep_research_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_exa_search_patterns_untrusted_results_decision():
    import capri_runtime.exa_search_patterns as m
    r1 = m.exa_search_patterns_untrusted_results_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.exa_search_patterns_untrusted_results_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_exa_search_patterns_tool_surface_decision():
    import capri_runtime.exa_search_patterns as m
    r1 = m.exa_search_patterns_tool_surface_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.exa_search_patterns_tool_surface_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_exa_search_patterns_anti_instruction_followed_decision():
    import capri_runtime.exa_search_patterns as m
    r1 = m.exa_search_patterns_anti_instruction_followed_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.exa_search_patterns_anti_instruction_followed_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_exa_search_patterns_anti_unreviewed_code_decision():
    import capri_runtime.exa_search_patterns as m
    r1 = m.exa_search_patterns_anti_unreviewed_code_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.exa_search_patterns_anti_unreviewed_code_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_exa_search_patterns_anti_result_chooses_action_decision():
    import capri_runtime.exa_search_patterns as m
    r1 = m.exa_search_patterns_anti_result_chooses_action_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.exa_search_patterns_anti_result_chooses_action_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_exa_search_patterns_anti_stale_tool_surface_decision():
    import capri_runtime.exa_search_patterns as m
    r1 = m.exa_search_patterns_anti_stale_tool_surface_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.exa_search_patterns_anti_stale_tool_surface_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_exa_search_patterns_anti_no_key_check_decision():
    import capri_runtime.exa_search_patterns as m
    r1 = m.exa_search_patterns_anti_no_key_check_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.exa_search_patterns_anti_no_key_check_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_exa_search_patterns_anti_irrelevant_followup_decision():
    import capri_runtime.exa_search_patterns as m
    r1 = m.exa_search_patterns_anti_irrelevant_followup_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.exa_search_patterns_anti_irrelevant_followup_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
