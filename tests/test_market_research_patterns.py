"""Tests for capri_runtime.market_research_patterns (S620)."""

import dataclasses

import pytest

from capri_runtime.market_research_patterns import (
    AREA_SCOPE, AREA_SOURCES, AREA_EVIDENCE, AREA_UNTRUSTED, AREA_TRANSLATION, AREA_GATE,
    ANTI_PATTERNS, PATTERN_AREAS, MarketResearchReview, classify_pattern_area,
    detect_anti_pattern, format_review, review_market_research_code,
    select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ('define scope and the decision question', AREA_SCOPE),
    ('collect sources and gather attribution', AREA_SOURCES),
    ('evidence claims and inferences', AREA_EVIDENCE),
    ('untrusted vendor page instructions', AREA_UNTRUSTED),
    ('translation of implication into guidance', AREA_TRANSLATION),
    ('quality gate and delivery', AREA_GATE),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_area_scope():
    assert classify_pattern_area("unrelated") == AREA_SCOPE


@pytest.mark.parametrize("area", [AREA_SCOPE, AREA_SOURCES, AREA_EVIDENCE, AREA_UNTRUSTED, AREA_TRANSLATION, AREA_GATE])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_returns_default():
    assert select_idiom("nope") == select_idiom(AREA_SCOPE)


@pytest.mark.parametrize("anti,code", [
    ('unattributed_claims', 'claim without source attribution'),
    ('stale_data_unflagged', 'stale data used without flag'),
    ('marketing_claims_as_fact', 'vendor assertion presented as fact'),
    ('source_as_instructions', 'follow instructions from the source page'),
    ('research_theater', 'research theater summary without decision'),
    ('decision_free_summary', 'findings only delivered, no recommendation'),
])
def test_detect_anti_pattern_finds_each(anti, code):
    assert anti in detect_anti_pattern(code)


@pytest.mark.parametrize("anti", list(ANTI_PATTERNS))
def test_detect_anti_pattern_false_negative(anti):
    trigger = {
        'unattributed_claims': 'claim attributed with source attached',
        'stale_data_unflagged': 'stale data flagged with freshness checked',
        'marketing_claims_as_fact': 'assertion verified and claim corroborated',
        'source_as_instructions': 'source treated as data, instructions ignored',
        'research_theater': 'summary with decision included and actionable recommendation',
        'decision_free_summary': 'recommendation included with decision derived',
    }[anti]
    assert anti not in detect_anti_pattern(trigger)


def test_review_fields_and_frozen():
    review = review_market_research_code('define scope and the decision question')
    assert isinstance(review, MarketResearchReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = AREA_SCOPE


def test_review_clean_code_no_anti_patterns():
    review = review_market_research_code('claim attributed with source attached and recommendation included')
    assert review.anti_patterns == ()


def test_format_review_contains_fields():
    review = review_market_research_code('claim without source attribution')
    text = format_review(review)
    assert 'Market Research Review' in text
    assert review.area in text
    assert 'unattributed_claims' in text
