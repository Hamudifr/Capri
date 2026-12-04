"""Tests for capri_runtime.council_patterns (S520)."""

import dataclasses

import pytest

from capri_runtime.council_patterns import (
    AREA_ROLES, AREA_ANTI_ANCHOR, AREA_SYNTHESIS, AREA_VERDICT, AREA_PERSIST, AREA_TRIGGERS,
    ANTI_PATTERNS, PATTERN_AREAS, CouncilReview, classify_pattern_area,
    detect_anti_pattern, format_review, review_council_code,
    select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("four voices architect skeptic", AREA_ROLES),
    ("anti anchoring fresh subagent", AREA_ANTI_ANCHOR),
    ("bias guardrails synthesis dissent", AREA_SYNTHESIS),
    ("compact verdict consensus", AREA_VERDICT),
    ("persistence durable truth", AREA_PERSIST),
    ("when to use triggers tradeoff", AREA_TRIGGERS),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_roles():
    assert classify_pattern_area("unrelated") == AREA_ROLES


@pytest.mark.parametrize("area", [AREA_ROLES, AREA_ANTI_ANCHOR, AREA_SYNTHESIS, AREA_VERDICT, AREA_PERSIST, AREA_TRIGGERS])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_falls_back():
    assert select_idiom("bogus") == select_idiom(AREA_ROLES)


@pytest.mark.parametrize("name", sorted(ANTI_PATTERNS))
def test_anti_patterns_have_descriptions(name):
    assert isinstance(ANTI_PATTERNS[name], str) and ANTI_PATTERNS[name]


def test_detect_no_anti_pattern():
    assert detect_anti_pattern("council decision, four voices, fresh subagents, verdict with dissent") == []


def test_detect_code_review_use():
    assert "code_review_use" in detect_anti_pattern("council for code review of bugs and security review")


def test_detect_impl_planning_use():
    assert "impl_planning_use" in detect_anti_pattern("council for implementation plan and planner steps")


def test_detect_transcript_dump():
    assert "transcript_dump" in detect_anti_pattern("feed the entire transcript to each subagent and the full conversation")


def test_detect_hidden_disagreement():
    assert "hidden_disagreement" in detect_anti_pattern("verdict with no dissent, hide all disagreement")


def test_detect_over_persist():
    assert "over_persist" in detect_anti_pattern("persist every decision and always note the outcome")


def test_detect_anchoring():
    assert "anchoring" in detect_anti_pattern("give subagents the full ongoing conversation and all history")


def test_detect_no_premise_check():
    assert "no_premise_check" in detect_anti_pattern("skip the premise check for the skeptic")


def test_detect_no_synthesis():
    assert "no_synthesis" in detect_anti_pattern("four positions presented with no synthesis")


def test_review_is_frozen_dataclass():
    review = review_council_code("four voices council decision")
    assert isinstance(review, CouncilReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = "x"
    assert review.area == AREA_ROLES
    assert isinstance(review.anti_patterns, tuple)


def test_review_anti_patterns_detected():
    review = review_council_code("council for code review with subagents given the full ongoing conversation")
    assert "code_review_use" in review.anti_patterns
    assert "anchoring" in review.anti_patterns


def test_format_review_renders():
    review = review_council_code("four voices council decision")
    text = format_review(review)
    assert "Council" in text
    assert review.area in text
    assert review.idiom in text


def test_format_review_with_anti_patterns():
    review = review_council_code("four positions presented with no synthesis")
    text = format_review(review)
    assert "no_synthesis" in text


def test_council_patterns_four_voices_decision():
    import capri_runtime.council_patterns as m
    r1 = m.council_patterns_four_voices_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.council_patterns_four_voices_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_council_patterns_area_anti_anchoring_decision():
    import capri_runtime.council_patterns as m
    r1 = m.council_patterns_area_anti_anchoring_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.council_patterns_area_anti_anchoring_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_council_patterns_bias_guardrails_decision():
    import capri_runtime.council_patterns as m
    r1 = m.council_patterns_bias_guardrails_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.council_patterns_bias_guardrails_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_council_patterns_compact_verdict_decision():
    import capri_runtime.council_patterns as m
    r1 = m.council_patterns_compact_verdict_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.council_patterns_compact_verdict_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_council_patterns_persistence_rule_decision():
    import capri_runtime.council_patterns as m
    r1 = m.council_patterns_persistence_rule_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.council_patterns_persistence_rule_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_council_patterns_when_to_use_decision():
    import capri_runtime.council_patterns as m
    r1 = m.council_patterns_when_to_use_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.council_patterns_when_to_use_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_council_patterns_anti_code_review_use_decision():
    import capri_runtime.council_patterns as m
    r1 = m.council_patterns_anti_code_review_use_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.council_patterns_anti_code_review_use_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_council_patterns_anti_impl_planning_use_decision():
    import capri_runtime.council_patterns as m
    r1 = m.council_patterns_anti_impl_planning_use_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.council_patterns_anti_impl_planning_use_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_council_patterns_anti_transcript_dump_decision():
    import capri_runtime.council_patterns as m
    r1 = m.council_patterns_anti_transcript_dump_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.council_patterns_anti_transcript_dump_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_council_patterns_anti_hidden_disagreement_decision():
    import capri_runtime.council_patterns as m
    r1 = m.council_patterns_anti_hidden_disagreement_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.council_patterns_anti_hidden_disagreement_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_council_patterns_anti_over_persist_decision():
    import capri_runtime.council_patterns as m
    r1 = m.council_patterns_anti_over_persist_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.council_patterns_anti_over_persist_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_council_patterns_anti_anchoring_decision():
    import capri_runtime.council_patterns as m
    r1 = m.council_patterns_anti_anchoring_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.council_patterns_anti_anchoring_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_council_patterns_anti_no_premise_check_decision():
    import capri_runtime.council_patterns as m
    r1 = m.council_patterns_anti_no_premise_check_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.council_patterns_anti_no_premise_check_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_council_patterns_anti_no_synthesis_decision():
    import capri_runtime.council_patterns as m
    r1 = m.council_patterns_anti_no_synthesis_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.council_patterns_anti_no_synthesis_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
