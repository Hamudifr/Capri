"""Tests for capri_runtime.agent_self_evaluation_patterns (S477)."""

import dataclasses

import pytest

from capri_runtime.agent_self_evaluation_patterns import (
    AREA_ACCURACY, AREA_COMPLETENESS, AREA_CLARITY, AREA_ACTION, AREA_CONCISE, AREA_SCORE,
    ANTI_PATTERNS, PATTERN_AREAS, AgentSelfEvaluationReview,
    classify_pattern_area, detect_anti_pattern, format_review,
    review_agent_self_evaluation_code, select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("accuracy", AREA_ACCURACY),
    ("completeness", AREA_COMPLETENESS),
    ("clarity", AREA_CLARITY),
    ("actionability", AREA_ACTION),
    ("conciseness", AREA_CONCISE),
    ("scorecard", AREA_SCORE),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_score():
    assert classify_pattern_area("unrelated") == AREA_SCORE


@pytest.mark.parametrize("area", [AREA_ACCURACY, AREA_COMPLETENESS, AREA_CLARITY, AREA_ACTION, AREA_CONCISE, AREA_SCORE])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_detect_everything_is_five():
    code = "Accuracy: 5. Completeness: 5. Clarity: 5.\n"
    assert "everything_is_five" in detect_anti_pattern(code)


def test_detect_no_evidence():
    code = "Score: 4. Good and covered.\n"
    assert "no_evidence" in detect_anti_pattern(code)


def test_detect_scope_creep():
    code = "Completeness: 2. Did not handle WebSocket the user did not ask for.\n"
    assert "scope_creep" in detect_anti_pattern(code)


def test_detect_re_litigate():
    code = "As I said earlier, the approach is wrong. Score: 1.\n"
    assert "re_litigate" in detect_anti_pattern(code)


def test_detect_clean():
    code = (
        "Accuracy: 5 — verified by tests. Completeness: 4 — missing timeout, evidence cited.\n"
        "Clarity: 5. Actionability: 5. Conciseness: 4. Improvement: add timeout handling.\n"
    )
    assert detect_anti_pattern(code) == []


def test_review_and_format():
    review = review_agent_self_evaluation_code("Accuracy: 5. Completeness: 5. Clarity: 5.")
    assert isinstance(review, AgentSelfEvaluationReview)
    assert review.idiom == select_idiom(review.area)
    out = format_review(review)
    assert "# Agent Self-Evaluation Review" in out


def test_review_dataclass_is_frozen():
    review = review_agent_self_evaluation_code("x = 1")
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = "other"


def test_anti_pattern_names_are_keys():
    for name in detect_anti_pattern("x = 1"):
        assert name in ANTI_PATTERNS


def test_agent_self_evaluation_patterns_accuracy_decision():
    import capri_runtime.agent_self_evaluation_patterns as m
    r1 = m.agent_self_evaluation_patterns_accuracy_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.agent_self_evaluation_patterns_accuracy_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_agent_self_evaluation_patterns_completeness_decision():
    import capri_runtime.agent_self_evaluation_patterns as m
    r1 = m.agent_self_evaluation_patterns_completeness_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.agent_self_evaluation_patterns_completeness_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_agent_self_evaluation_patterns_clarity_decision():
    import capri_runtime.agent_self_evaluation_patterns as m
    r1 = m.agent_self_evaluation_patterns_clarity_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.agent_self_evaluation_patterns_clarity_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_agent_self_evaluation_patterns_actionability_decision():
    import capri_runtime.agent_self_evaluation_patterns as m
    r1 = m.agent_self_evaluation_patterns_actionability_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.agent_self_evaluation_patterns_actionability_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_agent_self_evaluation_patterns_conciseness_decision():
    import capri_runtime.agent_self_evaluation_patterns as m
    r1 = m.agent_self_evaluation_patterns_conciseness_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.agent_self_evaluation_patterns_conciseness_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_agent_self_evaluation_patterns_scorecard_decision():
    import capri_runtime.agent_self_evaluation_patterns as m
    r1 = m.agent_self_evaluation_patterns_scorecard_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.agent_self_evaluation_patterns_scorecard_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_agent_self_evaluation_patterns_anti_everything_is_five_decision():
    import capri_runtime.agent_self_evaluation_patterns as m
    r1 = m.agent_self_evaluation_patterns_anti_everything_is_five_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.agent_self_evaluation_patterns_anti_everything_is_five_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_agent_self_evaluation_patterns_anti_no_evidence_decision():
    import capri_runtime.agent_self_evaluation_patterns as m
    r1 = m.agent_self_evaluation_patterns_anti_no_evidence_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.agent_self_evaluation_patterns_anti_no_evidence_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_agent_self_evaluation_patterns_anti_scope_creep_decision():
    import capri_runtime.agent_self_evaluation_patterns as m
    r1 = m.agent_self_evaluation_patterns_anti_scope_creep_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.agent_self_evaluation_patterns_anti_scope_creep_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_agent_self_evaluation_patterns_anti_re_litigate_decision():
    import capri_runtime.agent_self_evaluation_patterns as m
    r1 = m.agent_self_evaluation_patterns_anti_re_litigate_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.agent_self_evaluation_patterns_anti_re_litigate_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_agent_self_evaluation_patterns_anti_preference_not_evidence_decision():
    import capri_runtime.agent_self_evaluation_patterns as m
    r1 = m.agent_self_evaluation_patterns_anti_preference_not_evidence_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.agent_self_evaluation_patterns_anti_preference_not_evidence_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_agent_self_evaluation_patterns_anti_no_improvement_plan_decision():
    import capri_runtime.agent_self_evaluation_patterns as m
    r1 = m.agent_self_evaluation_patterns_anti_no_improvement_plan_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.agent_self_evaluation_patterns_anti_no_improvement_plan_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
