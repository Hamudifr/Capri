"""Tests for capri_runtime.prediction_market_oracle_research_patterns (S629)."""

import dataclasses

import pytest

from capri_runtime.prediction_market_oracle_research_patterns import (
    AREA_GUARDRAILS, AREA_WORKFLOW, AREA_DISCOVERY, AREA_QUALITY, AREA_COMPARISON, AREA_RECOMMENDATION,
    ANTI_PATTERNS, PATTERN_AREAS, PredictionMarketOracleResearchReview, classify_pattern_area,
    detect_anti_pattern, format_review, review_prediction_market_oracle_research_code,
    select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ('guardrails and no investment advice', AREA_GUARDRAILS),
    ('workflow and decision definition', AREA_WORKFLOW),
    ('market discovery and implied probabilities', AREA_DISCOVERY),
    ('signal quality and liquidity', AREA_QUALITY),
    ('compare against filings and news', AREA_COMPARISON),
    ('integration recommendation usable or unsuitable', AREA_RECOMMENDATION),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_area_guardrails():
    assert classify_pattern_area("unrelated") == AREA_GUARDRAILS


@pytest.mark.parametrize("area", [AREA_GUARDRAILS, AREA_WORKFLOW, AREA_DISCOVERY, AREA_QUALITY, AREA_COMPARISON, AREA_RECOMMENDATION])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_returns_default():
    assert select_idiom("nope") == select_idiom(AREA_GUARDRAILS)


@pytest.mark.parametrize("anti,code", [
    ('price_as_truth', 'price treated as truth'),
    ('investment_advice', 'investment advice given on trading'),
    ('mechanics_as_signal', 'venue mechanics treated as the implied signal'),
    ('stale_market_ignored', 'stale market ignored without age check'),
    ('manipulation_unflagged', 'thin liquidity ignored and ambiguous outcome passed'),
    ('advice_without_disclaimer', 'recommendation without disclaimer or caveat'),
])
def test_detect_anti_pattern_finds_each(anti, code):
    assert anti in detect_anti_pattern(code)


@pytest.mark.parametrize("anti", list(ANTI_PATTERNS))
def test_detect_anti_pattern_false_negative(anti):
    trigger = {
        'price_as_truth': 'price treated as a signal',
        'investment_advice': 'no investment advice, informational only',
        'mechanics_as_signal': 'venue mechanics separated from the signal',
        'stale_market_ignored': 'market age checked before use',
        'manipulation_unflagged': 'manipulation flagged and thin liquidity called out',
        'advice_without_disclaimer': 'recommendation with disclaimer included',
    }[anti]
    assert anti not in detect_anti_pattern(trigger)


def test_review_fields_and_frozen():
    review = review_prediction_market_oracle_research_code('guardrails and no investment advice')
    assert isinstance(review, PredictionMarketOracleResearchReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = AREA_GUARDRAILS


def test_review_clean_code_no_anti_patterns():
    review = review_prediction_market_oracle_research_code('price treated as a signal with no investment advice')
    assert review.anti_patterns == ()


def test_format_review_contains_fields():
    review = review_prediction_market_oracle_research_code('price treated as truth')
    text = format_review(review)
    assert 'Prediction Market Oracle Research Review' in text
    assert review.area in text
    assert 'price_as_truth' in text


def test_prediction_market_oracle_research_patterns_guardrails_decision():
    import capri_runtime.prediction_market_oracle_research_patterns as m
    r1 = m.prediction_market_oracle_research_patterns_guardrails_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.prediction_market_oracle_research_patterns_guardrails_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_prediction_market_oracle_research_patterns_workflow_definition_decision():
    import capri_runtime.prediction_market_oracle_research_patterns as m
    r1 = m.prediction_market_oracle_research_patterns_workflow_definition_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.prediction_market_oracle_research_patterns_workflow_definition_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_prediction_market_oracle_research_patterns_market_discovery_decision():
    import capri_runtime.prediction_market_oracle_research_patterns as m
    r1 = m.prediction_market_oracle_research_patterns_market_discovery_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.prediction_market_oracle_research_patterns_market_discovery_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_prediction_market_oracle_research_patterns_signal_quality_decision():
    import capri_runtime.prediction_market_oracle_research_patterns as m
    r1 = m.prediction_market_oracle_research_patterns_signal_quality_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.prediction_market_oracle_research_patterns_signal_quality_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_prediction_market_oracle_research_patterns_comparison_decision():
    import capri_runtime.prediction_market_oracle_research_patterns as m
    r1 = m.prediction_market_oracle_research_patterns_comparison_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.prediction_market_oracle_research_patterns_comparison_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_prediction_market_oracle_research_patterns_integration_recommendation_decision():
    import capri_runtime.prediction_market_oracle_research_patterns as m
    r1 = m.prediction_market_oracle_research_patterns_integration_recommendation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.prediction_market_oracle_research_patterns_integration_recommendation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_prediction_market_oracle_research_patterns_anti_price_as_truth_decision():
    import capri_runtime.prediction_market_oracle_research_patterns as m
    r1 = m.prediction_market_oracle_research_patterns_anti_price_as_truth_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.prediction_market_oracle_research_patterns_anti_price_as_truth_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_prediction_market_oracle_research_patterns_anti_investment_advice_decision():
    import capri_runtime.prediction_market_oracle_research_patterns as m
    r1 = m.prediction_market_oracle_research_patterns_anti_investment_advice_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.prediction_market_oracle_research_patterns_anti_investment_advice_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_prediction_market_oracle_research_patterns_anti_mechanics_as_signal_decision():
    import capri_runtime.prediction_market_oracle_research_patterns as m
    r1 = m.prediction_market_oracle_research_patterns_anti_mechanics_as_signal_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.prediction_market_oracle_research_patterns_anti_mechanics_as_signal_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_prediction_market_oracle_research_patterns_anti_stale_market_ignored_decision():
    import capri_runtime.prediction_market_oracle_research_patterns as m
    r1 = m.prediction_market_oracle_research_patterns_anti_stale_market_ignored_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.prediction_market_oracle_research_patterns_anti_stale_market_ignored_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_prediction_market_oracle_research_patterns_anti_manipulation_unflagged_decision():
    import capri_runtime.prediction_market_oracle_research_patterns as m
    r1 = m.prediction_market_oracle_research_patterns_anti_manipulation_unflagged_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.prediction_market_oracle_research_patterns_anti_manipulation_unflagged_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_prediction_market_oracle_research_patterns_anti_advice_without_disclaimer_decision():
    import capri_runtime.prediction_market_oracle_research_patterns as m
    r1 = m.prediction_market_oracle_research_patterns_anti_advice_without_disclaimer_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.prediction_market_oracle_research_patterns_anti_advice_without_disclaimer_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
