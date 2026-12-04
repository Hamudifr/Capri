"""Tests for regex_vs_llm_structured_text_patterns."""

import pytest

from capri_runtime import regex_vs_llm_structured_text_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_DECISION, m.AREA_REGEX, m.AREA_CLEAN,
        m.AREA_SCORE, m.AREA_LLM, m.AREA_COST,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_DECISION", "AREA_REGEX", "AREA_CLEAN",
        "AREA_SCORE", "AREA_LLM", "AREA_COST",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('Decision framework picks regex or LLM from format consistency.') == m.AREA_DECISION
    assert m.classify_pattern_area('Regex parsing extracts the majority with a regex parser.') == m.AREA_REGEX
    assert m.classify_pattern_area('Text cleaning removes noise with artifact removal.') == m.AREA_CLEAN
    assert m.classify_pattern_area('Confidence scoring flags low confidence with a confidence score.') == m.AREA_SCORE
    assert m.classify_pattern_area('LLM validation fixes edge cases with the LLM validator.') == m.AREA_LLM
    assert m.classify_pattern_area('Cost optimization balances extraction cost with cost accuracy.') == m.AREA_COST


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_DECISION) == m.IDIOMS[m.AREA_DECISION]
    assert m.select_idiom(m.AREA_REGEX) == m.IDIOMS[m.AREA_REGEX]
    assert m.select_idiom(m.AREA_CLEAN) == m.IDIOMS[m.AREA_CLEAN]
    assert m.select_idiom(m.AREA_SCORE) == m.IDIOMS[m.AREA_SCORE]
    assert m.select_idiom(m.AREA_LLM) == m.IDIOMS[m.AREA_LLM]
    assert m.select_idiom(m.AREA_COST) == m.IDIOMS[m.AREA_COST]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('llm used for the majority of extractions instead of regex', ['llm_for_majority'])),
        (('regex applied to free-form variable text without pattern', ['regex_for_freeform'])),
        (('extraction performed without text cleaning of markers and artifacts', ['no_cleaning'])),
        (('extractions emitted without confidence scoring', ['no_confidence'])),
        (('all items sent to the llm validator instead of only edge cases', ['all_to_llm'])),
        (('low confidence flags ignored and items emitted as is', ['ignored_flags'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == list(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('Start with regex when the format is consistent and reserve LLM for free-form text; Extract the repeating majority with compiled regex patterns; Remove markers and artifacts before scoring; Flag extractions below the confidence threshold for review; Send only flagged edge cases to the LLM validator; Keep LLM calls for the edge cases to optimize cost and accuracy') == []


def test_review_is_frozen_dataclass():
    review = m.review_regex_vs_llm_structured_text_code('Start with regex when the format is consistent and reserve LLM for free-form text; Extract the repeating majority with compiled regex patterns; Remove markers and artifacts before scoring; Flag extractions below the confidence threshold for review; Send only flagged edge cases to the LLM validator; Keep LLM calls for the edge cases to optimize cost and accuracy')
    assert review.area == m.classify_pattern_area('Start with regex when the format is consistent and reserve LLM for free-form text; Extract the repeating majority with compiled regex patterns; Remove markers and artifacts before scoring; Flag extractions below the confidence threshold for review; Send only flagged edge cases to the LLM validator; Keep LLM calls for the edge cases to optimize cost and accuracy')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_regex_vs_llm_structured_text_code('Start with regex when the format is consistent and reserve LLM for free-form text; Extract the repeating majority with compiled regex patterns; Remove markers and artifacts before scoring; Flag extractions below the confidence threshold for review; Send only flagged edge cases to the LLM validator; Keep LLM calls for the edge cases to optimize cost and accuracy')
    out = m.format_review(review)
    assert "# Regex vs LLM Structured Text Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['llm used for the majority of extractions instead of regex', 'regex applied to free-form variable text without pattern', 'extraction performed without text cleaning of markers and artifacts', 'extractions emitted without confidence scoring', 'all items sent to the llm validator instead of only edge cases', 'low confidence flags ignored and items emitted as is'])
    review = m.review_regex_vs_llm_structured_text_code(code)
    assert set(review.anti_patterns) == {'no_confidence', 'all_to_llm', 'ignored_flags', 'regex_for_freeform', 'no_cleaning', 'llm_for_majority'}


def test_regex_vs_llm_structured_text_patterns_decision_framework_decision():
    import capri_runtime.regex_vs_llm_structured_text_patterns as m
    r1 = m.regex_vs_llm_structured_text_patterns_decision_framework_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.regex_vs_llm_structured_text_patterns_decision_framework_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_regex_vs_llm_structured_text_patterns_regex_parsing_decision():
    import capri_runtime.regex_vs_llm_structured_text_patterns as m
    r1 = m.regex_vs_llm_structured_text_patterns_regex_parsing_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.regex_vs_llm_structured_text_patterns_regex_parsing_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_regex_vs_llm_structured_text_patterns_text_cleaning_decision():
    import capri_runtime.regex_vs_llm_structured_text_patterns as m
    r1 = m.regex_vs_llm_structured_text_patterns_text_cleaning_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.regex_vs_llm_structured_text_patterns_text_cleaning_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_regex_vs_llm_structured_text_patterns_confidence_scoring_decision():
    import capri_runtime.regex_vs_llm_structured_text_patterns as m
    r1 = m.regex_vs_llm_structured_text_patterns_confidence_scoring_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.regex_vs_llm_structured_text_patterns_confidence_scoring_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_regex_vs_llm_structured_text_patterns_llm_validation_decision():
    import capri_runtime.regex_vs_llm_structured_text_patterns as m
    r1 = m.regex_vs_llm_structured_text_patterns_llm_validation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.regex_vs_llm_structured_text_patterns_llm_validation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_regex_vs_llm_structured_text_patterns_cost_optimization_decision():
    import capri_runtime.regex_vs_llm_structured_text_patterns as m
    r1 = m.regex_vs_llm_structured_text_patterns_cost_optimization_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.regex_vs_llm_structured_text_patterns_cost_optimization_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_regex_vs_llm_structured_text_patterns_anti_llm_for_majority_decision():
    import capri_runtime.regex_vs_llm_structured_text_patterns as m
    r1 = m.regex_vs_llm_structured_text_patterns_anti_llm_for_majority_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.regex_vs_llm_structured_text_patterns_anti_llm_for_majority_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_regex_vs_llm_structured_text_patterns_anti_regex_for_freeform_decision():
    import capri_runtime.regex_vs_llm_structured_text_patterns as m
    r1 = m.regex_vs_llm_structured_text_patterns_anti_regex_for_freeform_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.regex_vs_llm_structured_text_patterns_anti_regex_for_freeform_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_regex_vs_llm_structured_text_patterns_anti_no_cleaning_decision():
    import capri_runtime.regex_vs_llm_structured_text_patterns as m
    r1 = m.regex_vs_llm_structured_text_patterns_anti_no_cleaning_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.regex_vs_llm_structured_text_patterns_anti_no_cleaning_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_regex_vs_llm_structured_text_patterns_anti_no_confidence_decision():
    import capri_runtime.regex_vs_llm_structured_text_patterns as m
    r1 = m.regex_vs_llm_structured_text_patterns_anti_no_confidence_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.regex_vs_llm_structured_text_patterns_anti_no_confidence_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_regex_vs_llm_structured_text_patterns_anti_all_to_llm_decision():
    import capri_runtime.regex_vs_llm_structured_text_patterns as m
    r1 = m.regex_vs_llm_structured_text_patterns_anti_all_to_llm_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.regex_vs_llm_structured_text_patterns_anti_all_to_llm_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_regex_vs_llm_structured_text_patterns_anti_ignored_flags_decision():
    import capri_runtime.regex_vs_llm_structured_text_patterns as m
    r1 = m.regex_vs_llm_structured_text_patterns_anti_ignored_flags_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.regex_vs_llm_structured_text_patterns_anti_ignored_flags_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
