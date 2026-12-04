"""Tests for capri_runtime.scientific_thinking_scholar_evaluation_patterns (S549)."""

import dataclasses

import pytest

from capri_runtime.scientific_thinking_scholar_evaluation_patterns import (
    AREA_SCOPE, AREA_RUBRIC, AREA_DIMENSIONS, AREA_PROCESS, AREA_OUTPUT, AREA_PITFALLS,
    ANTI_PATTERNS, PATTERN_AREAS, ScientificThinkingScholarEvaluationReview, classify_pattern_area,
    detect_anti_pattern, format_review, review_scientific_thinking_scholar_evaluation_code,
    select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("evaluation scope artifact", AREA_SCOPE),
    ("rubric score 1-5", AREA_RUBRIC),
    ("dimensions methodology", AREA_DIMENSIONS),
    ("review process blockers", AREA_PROCESS),
    ("output template assessment", AREA_OUTPUT),
    ("pitfalls out of scope", AREA_PITFALLS),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_scope():
    assert classify_pattern_area("unrelated") == AREA_SCOPE


@pytest.mark.parametrize("area", [AREA_SCOPE, AREA_RUBRIC, AREA_DIMENSIONS, AREA_PROCESS, AREA_OUTPUT, AREA_PITFALLS])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_returns_default():
    assert select_idiom("nope") == select_idiom(AREA_SCOPE)


@pytest.mark.parametrize("anti,code", [
    ("score_without_feedback", "use the score as a substitute for feedback"),
    ("out_of_scope_penalty", "penalize a paper for omitting a dimension outside its scope"),
    ("citation_count_quality", "treat citation count as proof of quality"),
    ("unsupported_abstract_claims", "accept unsupported claims just because they appear in the abstract"),
])
def test_detect_anti_pattern_finds_each(anti, code):
    assert anti in detect_anti_pattern(code)


@pytest.mark.parametrize("anti", list(ANTI_PATTERNS))
def test_detect_anti_pattern_false_negative(anti):
    trigger = {
        "score_without_feedback": "give the score and concrete feedback together",
        "out_of_scope_penalty": "mark out-of-scope dimensions as n/a",
        "citation_count_quality": "do not treat citation count as proof of quality",
        "unsupported_abstract_claims": "verify every claim against the cited evidence",
    }[anti]
    assert anti not in detect_anti_pattern(trigger)


def test_review_fields_and_frozen():
    review = review_scientific_thinking_scholar_evaluation_code("evaluation scope artifact")
    assert isinstance(review, ScientificThinkingScholarEvaluationReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = AREA_PITFALLS


def test_review_clean_code_no_anti_patterns():
    review = review_scientific_thinking_scholar_evaluation_code("give the score and concrete feedback together")
    assert review.anti_patterns == ()


def test_format_review_contains_fields():
    review = review_scientific_thinking_scholar_evaluation_code("use the score as a substitute for feedback")
    text = format_review(review)
    assert "Scientific Thinking Scholar Evaluation Review" in text
    assert review.area in text
    assert "score_without_feedback" in text


def test_scientific_thinking_scholar_evaluation_patterns_evaluation_scope_decision():
    import capri_runtime.scientific_thinking_scholar_evaluation_patterns as m
    r1 = m.scientific_thinking_scholar_evaluation_patterns_evaluation_scope_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_thinking_scholar_evaluation_patterns_evaluation_scope_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_scientific_thinking_scholar_evaluation_patterns_rubric_decision():
    import capri_runtime.scientific_thinking_scholar_evaluation_patterns as m
    r1 = m.scientific_thinking_scholar_evaluation_patterns_rubric_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_thinking_scholar_evaluation_patterns_rubric_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_scientific_thinking_scholar_evaluation_patterns_dimensions_decision():
    import capri_runtime.scientific_thinking_scholar_evaluation_patterns as m
    r1 = m.scientific_thinking_scholar_evaluation_patterns_dimensions_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_thinking_scholar_evaluation_patterns_dimensions_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_scientific_thinking_scholar_evaluation_patterns_review_process_decision():
    import capri_runtime.scientific_thinking_scholar_evaluation_patterns as m
    r1 = m.scientific_thinking_scholar_evaluation_patterns_review_process_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_thinking_scholar_evaluation_patterns_review_process_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_scientific_thinking_scholar_evaluation_patterns_output_template_decision():
    import capri_runtime.scientific_thinking_scholar_evaluation_patterns as m
    r1 = m.scientific_thinking_scholar_evaluation_patterns_output_template_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_thinking_scholar_evaluation_patterns_output_template_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_scientific_thinking_scholar_evaluation_patterns_pitfalls_decision():
    import capri_runtime.scientific_thinking_scholar_evaluation_patterns as m
    r1 = m.scientific_thinking_scholar_evaluation_patterns_pitfalls_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_thinking_scholar_evaluation_patterns_pitfalls_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_scientific_thinking_scholar_evaluation_patterns_anti_score_without_feedback_decision():
    import capri_runtime.scientific_thinking_scholar_evaluation_patterns as m
    r1 = m.scientific_thinking_scholar_evaluation_patterns_anti_score_without_feedback_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_thinking_scholar_evaluation_patterns_anti_score_without_feedback_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_scientific_thinking_scholar_evaluation_patterns_anti_out_of_scope_penalty_decision():
    import capri_runtime.scientific_thinking_scholar_evaluation_patterns as m
    r1 = m.scientific_thinking_scholar_evaluation_patterns_anti_out_of_scope_penalty_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_thinking_scholar_evaluation_patterns_anti_out_of_scope_penalty_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_scientific_thinking_scholar_evaluation_patterns_anti_citation_count_quality_decision():
    import capri_runtime.scientific_thinking_scholar_evaluation_patterns as m
    r1 = m.scientific_thinking_scholar_evaluation_patterns_anti_citation_count_quality_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_thinking_scholar_evaluation_patterns_anti_citation_count_quality_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_scientific_thinking_scholar_evaluation_patterns_anti_unsupported_abstract_claims_decision():
    import capri_runtime.scientific_thinking_scholar_evaluation_patterns as m
    r1 = m.scientific_thinking_scholar_evaluation_patterns_anti_unsupported_abstract_claims_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_thinking_scholar_evaluation_patterns_anti_unsupported_abstract_claims_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_scientific_thinking_scholar_evaluation_patterns_area_classify_decision():
    import capri_runtime.scientific_thinking_scholar_evaluation_patterns as m
    r1 = m.scientific_thinking_scholar_evaluation_patterns_area_classify_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_thinking_scholar_evaluation_patterns_area_classify_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_scientific_thinking_scholar_evaluation_patterns_idiom_select_decision():
    import capri_runtime.scientific_thinking_scholar_evaluation_patterns as m
    r1 = m.scientific_thinking_scholar_evaluation_patterns_idiom_select_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_thinking_scholar_evaluation_patterns_idiom_select_decision("")
    assert isinstance(r2, dict) and "reason" in r2
