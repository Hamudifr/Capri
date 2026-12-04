"""Tests for capri_runtime.social_graph_ranker_patterns (S637)."""

import dataclasses

import pytest

from capri_runtime.social_graph_ranker_patterns import (
    AREA_FIELDS, AREA_SEED, AREA_CRAWL, AREA_WEIGHTS, AREA_SCORE, AREA_GUARDRAILS,
    ANTI_PATTERNS, PATTERN_AREAS, SocialGraphRankerReview, classify_pattern_area,
    detect_anti_pattern, format_review, review_social_graph_ranker_code,
    select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ('field definition and schema', AREA_FIELDS),
    ('start the crawl from a seed entity', AREA_SEED),
    ('crawling walk and frontier', AREA_CRAWL),
    ('weight math and normalisation', AREA_WEIGHTS),
    ('score computation algorithm', AREA_SCORE),
    ('operational guardrails and loop cap', AREA_GUARDRAILS),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_area_fields():
    assert classify_pattern_area("unrelated") == AREA_FIELDS


@pytest.mark.parametrize("area", [AREA_FIELDS, AREA_SEED, AREA_CRAWL, AREA_WEIGHTS, AREA_SCORE, AREA_GUARDRAILS])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_returns_default():
    assert select_idiom("nope") == select_idiom(AREA_FIELDS)


@pytest.mark.parametrize("anti,code", [
    ('missing_field_types', 'node edge field types missing'),
    ('crawl_without_seed', 'crawl without a seed entity'),
    ('unbounded_crawl', 'crawl unbounded without concurrency cap'),
    ('unnormalized_weights', 'weight not normalised for the sum'),
    ('absolute_scores', 'absolute edge scores cached forever'),
    ('unlogged_evidence', 'source tracking skipped and edge provenance absent'),
])
def test_detect_anti_pattern_finds_each(anti, code):
    assert anti in detect_anti_pattern(code)


@pytest.mark.parametrize("anti", list(ANTI_PATTERNS))
def test_detect_anti_pattern_false_negative(anti):
    trigger = {
        'missing_field_types': 'fields typed and schema defined',
        'crawl_without_seed': 'crawl from a selected seed',
        'unbounded_crawl': 'concurrency capped with loop detected',
        'unnormalized_weights': 'weights normalised with sum checked',
        'absolute_scores': 'edge scores recomputed on demand',
        'unlogged_evidence': 'evidence logged with provenance tracked',
    }[anti]
    assert anti not in detect_anti_pattern(trigger)


def test_review_fields_and_frozen():
    review = review_social_graph_ranker_code('field definition and schema')
    assert isinstance(review, SocialGraphRankerReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = AREA_FIELDS


def test_review_clean_code_no_anti_patterns():
    review = review_social_graph_ranker_code('fields typed with crawl from seed and weights normalised')
    assert review.anti_patterns == ()


def test_format_review_contains_fields():
    review = review_social_graph_ranker_code('node edge field types missing')
    text = format_review(review)
    assert 'Social Graph Ranker Review' in text
    assert review.area in text
    assert 'missing_field_types' in text


def test_social_graph_ranker_patterns_field_definition_decision():
    import capri_runtime.social_graph_ranker_patterns as m
    r1 = m.social_graph_ranker_patterns_field_definition_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.social_graph_ranker_patterns_field_definition_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_social_graph_ranker_patterns_seed_node_selection_decision():
    import capri_runtime.social_graph_ranker_patterns as m
    r1 = m.social_graph_ranker_patterns_seed_node_selection_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.social_graph_ranker_patterns_seed_node_selection_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_social_graph_ranker_patterns_crawling_walk_decision():
    import capri_runtime.social_graph_ranker_patterns as m
    r1 = m.social_graph_ranker_patterns_crawling_walk_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.social_graph_ranker_patterns_crawling_walk_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_social_graph_ranker_patterns_weight_math_decision():
    import capri_runtime.social_graph_ranker_patterns as m
    r1 = m.social_graph_ranker_patterns_weight_math_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.social_graph_ranker_patterns_weight_math_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_social_graph_ranker_patterns_score_computation_decision():
    import capri_runtime.social_graph_ranker_patterns as m
    r1 = m.social_graph_ranker_patterns_score_computation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.social_graph_ranker_patterns_score_computation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_social_graph_ranker_patterns_operational_guardrails_decision():
    import capri_runtime.social_graph_ranker_patterns as m
    r1 = m.social_graph_ranker_patterns_operational_guardrails_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.social_graph_ranker_patterns_operational_guardrails_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_social_graph_ranker_patterns_anti_missing_field_types_decision():
    import capri_runtime.social_graph_ranker_patterns as m
    r1 = m.social_graph_ranker_patterns_anti_missing_field_types_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.social_graph_ranker_patterns_anti_missing_field_types_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_social_graph_ranker_patterns_anti_crawl_without_seed_decision():
    import capri_runtime.social_graph_ranker_patterns as m
    r1 = m.social_graph_ranker_patterns_anti_crawl_without_seed_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.social_graph_ranker_patterns_anti_crawl_without_seed_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_social_graph_ranker_patterns_anti_unbounded_crawl_decision():
    import capri_runtime.social_graph_ranker_patterns as m
    r1 = m.social_graph_ranker_patterns_anti_unbounded_crawl_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.social_graph_ranker_patterns_anti_unbounded_crawl_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_social_graph_ranker_patterns_anti_unnormalized_weights_decision():
    import capri_runtime.social_graph_ranker_patterns as m
    r1 = m.social_graph_ranker_patterns_anti_unnormalized_weights_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.social_graph_ranker_patterns_anti_unnormalized_weights_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_social_graph_ranker_patterns_anti_absolute_scores_decision():
    import capri_runtime.social_graph_ranker_patterns as m
    r1 = m.social_graph_ranker_patterns_anti_absolute_scores_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.social_graph_ranker_patterns_anti_absolute_scores_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_social_graph_ranker_patterns_anti_unlogged_evidence_decision():
    import capri_runtime.social_graph_ranker_patterns as m
    r1 = m.social_graph_ranker_patterns_anti_unlogged_evidence_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.social_graph_ranker_patterns_anti_unlogged_evidence_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
