"""Tests for capri_runtime.team_builder_patterns (S522)."""

import dataclasses

import pytest

from capri_runtime.team_builder_patterns import (
    AREA_DISCOVERY, AREA_DOMAINS, AREA_SELECTION, AREA_PARALLEL, AREA_SYNTHESIS, AREA_RULES,
    ANTI_PATTERNS, PATTERN_AREAS, TeamBuilderReview, classify_pattern_area,
    detect_anti_pattern, format_review, review_team_builder_code,
    select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("dynamic discovery claude agents glob", AREA_DISCOVERY),
    ("domain grouping subdirectory prefix", AREA_DOMAINS),
    ("selection max five agents", AREA_SELECTION),
    ("parallel dispatch agent tool", AREA_PARALLEL),
    ("synthesis agreements conflicts", AREA_SYNTHESIS),
    ("rules teamcreate enforce", AREA_RULES),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_discovery():
    assert classify_pattern_area("unrelated") == AREA_DISCOVERY


@pytest.mark.parametrize("area", [AREA_DISCOVERY, AREA_DOMAINS, AREA_SELECTION, AREA_PARALLEL, AREA_SYNTHESIS, AREA_RULES])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_falls_back():
    assert select_idiom("bogus") == select_idiom(AREA_DISCOVERY)


@pytest.mark.parametrize("name", sorted(ANTI_PATTERNS))
def test_anti_patterns_have_descriptions(name):
    assert isinstance(ANTI_PATTERNS[name], str) and ANTI_PATTERNS[name]


def test_detect_no_anti_pattern():
    assert detect_anti_pattern("dynamic discovery, domain grouped, five agents parallel, synthesis") == []


def test_detect_hardcoded_list():
    assert "hardcoded_list" in detect_anti_pattern("agent list hardcoded as a static manual list")


def test_detect_over_five():
    assert "over_five" in detect_anti_pattern("select more than five agents with no limit")


def test_detect_sequential_dispatch():
    assert "sequential_dispatch" in detect_anti_pattern("dispatch agents one by one, after each spawn")


def test_detect_no_one_agent_synthesis():
    assert "no_one_agent_synthesis" in detect_anti_pattern("synthesis for one agent with no synthesis for a single")


def test_detect_teamcreate_misuse():
    assert "teamcreate_misuse" in detect_anti_pattern("TeamCreate required for independent work, always needed")


def test_detect_no_failure_note():
    assert "no_failure_note" in detect_anti_pattern("agent failure ignored, no failure note at all")


def test_detect_static_domain_guess():
    assert "static_domain_guess" in detect_anti_pattern("assume the domain, guess the domain statically")


def test_review_is_frozen_dataclass():
    review = review_team_builder_code("dynamic discovery")
    assert isinstance(review, TeamBuilderReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = "x"
    assert review.area == AREA_DISCOVERY
    assert isinstance(review.anti_patterns, tuple)


def test_review_anti_patterns_detected():
    review = review_team_builder_code("agent list hardcoded and dispatch one by one")
    assert "hardcoded_list" in review.anti_patterns
    assert "sequential_dispatch" in review.anti_patterns


def test_format_review_renders():
    review = review_team_builder_code("dynamic discovery")
    text = format_review(review)
    assert "Team Builder" in text
    assert review.area in text
    assert review.idiom in text


def test_format_review_with_anti_patterns():
    review = review_team_builder_code("select more than five agents and no limit")
    text = format_review(review)
    assert "over_five" in text


def test_team_builder_patterns_dynamic_discovery_decision():
    import capri_runtime.team_builder_patterns as m
    r1 = m.team_builder_patterns_dynamic_discovery_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.team_builder_patterns_dynamic_discovery_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_team_builder_patterns_domain_grouping_decision():
    import capri_runtime.team_builder_patterns as m
    r1 = m.team_builder_patterns_domain_grouping_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.team_builder_patterns_domain_grouping_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_team_builder_patterns_selection_decision():
    import capri_runtime.team_builder_patterns as m
    r1 = m.team_builder_patterns_selection_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.team_builder_patterns_selection_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_team_builder_patterns_parallel_dispatch_decision():
    import capri_runtime.team_builder_patterns as m
    r1 = m.team_builder_patterns_parallel_dispatch_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.team_builder_patterns_parallel_dispatch_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_team_builder_patterns_synthesis_decision():
    import capri_runtime.team_builder_patterns as m
    r1 = m.team_builder_patterns_synthesis_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.team_builder_patterns_synthesis_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_team_builder_patterns_rules_decision():
    import capri_runtime.team_builder_patterns as m
    r1 = m.team_builder_patterns_rules_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.team_builder_patterns_rules_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_team_builder_patterns_anti_hardcoded_list_decision():
    import capri_runtime.team_builder_patterns as m
    r1 = m.team_builder_patterns_anti_hardcoded_list_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.team_builder_patterns_anti_hardcoded_list_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_team_builder_patterns_anti_over_five_decision():
    import capri_runtime.team_builder_patterns as m
    r1 = m.team_builder_patterns_anti_over_five_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.team_builder_patterns_anti_over_five_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_team_builder_patterns_anti_sequential_dispatch_decision():
    import capri_runtime.team_builder_patterns as m
    r1 = m.team_builder_patterns_anti_sequential_dispatch_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.team_builder_patterns_anti_sequential_dispatch_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_team_builder_patterns_anti_no_one_agent_synthesis_decision():
    import capri_runtime.team_builder_patterns as m
    r1 = m.team_builder_patterns_anti_no_one_agent_synthesis_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.team_builder_patterns_anti_no_one_agent_synthesis_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_team_builder_patterns_anti_teamcreate_misuse_decision():
    import capri_runtime.team_builder_patterns as m
    r1 = m.team_builder_patterns_anti_teamcreate_misuse_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.team_builder_patterns_anti_teamcreate_misuse_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_team_builder_patterns_anti_no_failure_note_decision():
    import capri_runtime.team_builder_patterns as m
    r1 = m.team_builder_patterns_anti_no_failure_note_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.team_builder_patterns_anti_no_failure_note_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_team_builder_patterns_anti_static_domain_guess_decision():
    import capri_runtime.team_builder_patterns as m
    r1 = m.team_builder_patterns_anti_static_domain_guess_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.team_builder_patterns_anti_static_domain_guess_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
