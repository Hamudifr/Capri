"""Tests for cost_aware_llm_pipeline_patterns."""

import pytest

from capri_runtime import cost_aware_llm_pipeline_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_ROUTE, m.AREA_TRACK, m.AREA_RETRY,
        m.AREA_CACHE, m.AREA_BUDGET, m.AREA_COMPOSE,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_ROUTE", "AREA_TRACK", "AREA_RETRY",
        "AREA_CACHE", "AREA_BUDGET", "AREA_COMPOSE",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('route the model by task complexity thresholds') == m.AREA_ROUTE
    assert m.classify_pattern_area('track cumulative spend with an immutable tracker') == m.AREA_TRACK
    assert m.classify_pattern_area('retry only on transient errors with backoff') == m.AREA_RETRY
    assert m.classify_pattern_area('cache long system prompts with cache control') == m.AREA_CACHE
    assert m.classify_pattern_area('check the budget before processing a batch') == m.AREA_BUDGET
    assert m.classify_pattern_area('compose all four techniques in one pipeline function') == m.AREA_COMPOSE


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_ROUTE) == m.IDIOMS[m.AREA_ROUTE]
    assert m.select_idiom(m.AREA_TRACK) == m.IDIOMS[m.AREA_TRACK]
    assert m.select_idiom(m.AREA_RETRY) == m.IDIOMS[m.AREA_RETRY]
    assert m.select_idiom(m.AREA_CACHE) == m.IDIOMS[m.AREA_CACHE]
    assert m.select_idiom(m.AREA_BUDGET) == m.IDIOMS[m.AREA_BUDGET]
    assert m.select_idiom(m.AREA_COMPOSE) == m.IDIOMS[m.AREA_COMPOSE]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('the most expensive model used for every request', ['expensive_for_all'])),
        (('retries attempted on all errors including permanent ones', ['retry_all_errors'])),
        (('cost tracking state mutated across calls', ['mutating_tracker'])),
        (('model names hardcoded throughout the codebase', ['hardcoded_models'])),
        (('repetitive system prompts sent uncached on every call', ['no_prompt_caching'])),
        (('batch processing run without an explicit budget limit', ['no_budget_limit'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == list(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('The model is routed by complexity, spend is tracked immutably, retries are limited to transient errors, and prompts are cached.') == []


def test_review_is_frozen_dataclass():
    review = m.review_cost_aware_llm_pipeline_code('The model is routed by complexity, spend is tracked immutably, retries are limited to transient errors, and prompts are cached.')
    assert review.area == m.classify_pattern_area('The model is routed by complexity, spend is tracked immutably, retries are limited to transient errors, and prompts are cached.')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_cost_aware_llm_pipeline_code('The model is routed by complexity, spend is tracked immutably, retries are limited to transient errors, and prompts are cached.')
    out = m.format_review(review)
    assert "# Cost-Aware LLM Pipeline Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['the most expensive model used for every request', 'retries attempted on all errors including permanent ones', 'cost tracking state mutated across calls', 'model names hardcoded throughout the codebase', 'repetitive system prompts sent uncached on every call', 'batch processing run without an explicit budget limit'])
    review = m.review_cost_aware_llm_pipeline_code(code)
    assert set(review.anti_patterns) == {'hardcoded_models', 'no_prompt_caching', 'expensive_for_all', 'retry_all_errors', 'no_budget_limit', 'mutating_tracker'}
