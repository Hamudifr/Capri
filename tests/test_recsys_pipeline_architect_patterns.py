"""Tests for capri_runtime.recsys_pipeline_architect_patterns (S631)."""

import dataclasses

import pytest

from capri_runtime.recsys_pipeline_architect_patterns import (
    AREA_STAGES, AREA_CLARIFY, AREA_SOURCES, AREA_FILTERS, AREA_SCORERS, AREA_SIDE_EFFECTS,
    ANTI_PATTERNS, PATTERN_AREAS, RecsysPipelineArchitectReview, classify_pattern_area,
    detect_anti_pattern, format_review, review_recsys_pipeline_architect_code,
    select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ('stage framework and pipeline order', AREA_STAGES),
    ('use case clarify context and runtime', AREA_CLARIFY),
    ('candidate sources in network', AREA_SOURCES),
    ('filter design dedup and eligibility', AREA_FILTERS),
    ('scorer chain combiner and diversity', AREA_SCORERS),
    ('side effects cache and emit', AREA_SIDE_EFFECTS),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_area_stages():
    assert classify_pattern_area("unrelated") == AREA_STAGES


@pytest.mark.parametrize("area", [AREA_STAGES, AREA_CLARIFY, AREA_SOURCES, AREA_FILTERS, AREA_SCORERS, AREA_SIDE_EFFECTS])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_returns_default():
    assert select_idiom("nope") == select_idiom(AREA_STAGES)


@pytest.mark.parametrize("anti,code", [
    ('score_before_filter', 'score before filter pipeline'),
    ('sync_side_effects', 'synchronous side effect blocks the response'),
    ('single_relevance_score', 'single relevance score when multiple objectives exist'),
    ('joint_scoring_default', 'joint scoring used by default'),
    ('pseudocode_scaffold', 'pseudocode as the scaffold'),
    ('silent_tradeoffs', 'tradeoff default silent in scoring'),
])
def test_detect_anti_pattern_finds_each(anti, code):
    assert anti in detect_anti_pattern(code)


@pytest.mark.parametrize("anti", list(ANTI_PATTERNS))
def test_detect_anti_pattern_false_negative(anti):
    trigger = {
        'score_before_filter': 'filter before scoring pipeline',
        'sync_side_effects': 'side effect async with fire and forget',
        'single_relevance_score': 'multi action score with combiner',
        'joint_scoring_default': 'isolated scoring by default',
        'pseudocode_scaffold': 'runnable scaffold that runs',
        'silent_tradeoffs': 'tradeoff surfaced and explained',
    }[anti]
    assert anti not in detect_anti_pattern(trigger)


def test_review_fields_and_frozen():
    review = review_recsys_pipeline_architect_code('stage framework and pipeline order')
    assert isinstance(review, RecsysPipelineArchitectReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = AREA_STAGES


def test_review_clean_code_no_anti_patterns():
    review = review_recsys_pipeline_architect_code('filter before scoring with async side effects and a combiner')
    assert review.anti_patterns == ()


def test_format_review_contains_fields():
    review = review_recsys_pipeline_architect_code('score before filter pipeline')
    text = format_review(review)
    assert 'Recsys Pipeline Architect Review' in text
    assert review.area in text
    assert 'score_before_filter' in text


def test_recsys_pipeline_architect_patterns_stage_framework_decision():
    import capri_runtime.recsys_pipeline_architect_patterns as m
    r1 = m.recsys_pipeline_architect_patterns_stage_framework_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.recsys_pipeline_architect_patterns_stage_framework_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_recsys_pipeline_architect_patterns_use_case_clarification_decision():
    import capri_runtime.recsys_pipeline_architect_patterns as m
    r1 = m.recsys_pipeline_architect_patterns_use_case_clarification_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.recsys_pipeline_architect_patterns_use_case_clarification_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_recsys_pipeline_architect_patterns_candidate_sources_decision():
    import capri_runtime.recsys_pipeline_architect_patterns as m
    r1 = m.recsys_pipeline_architect_patterns_candidate_sources_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.recsys_pipeline_architect_patterns_candidate_sources_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_recsys_pipeline_architect_patterns_filter_design_decision():
    import capri_runtime.recsys_pipeline_architect_patterns as m
    r1 = m.recsys_pipeline_architect_patterns_filter_design_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.recsys_pipeline_architect_patterns_filter_design_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_recsys_pipeline_architect_patterns_scorer_chain_decision():
    import capri_runtime.recsys_pipeline_architect_patterns as m
    r1 = m.recsys_pipeline_architect_patterns_scorer_chain_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.recsys_pipeline_architect_patterns_scorer_chain_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_recsys_pipeline_architect_patterns_side_effects_async_decision():
    import capri_runtime.recsys_pipeline_architect_patterns as m
    r1 = m.recsys_pipeline_architect_patterns_side_effects_async_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.recsys_pipeline_architect_patterns_side_effects_async_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_recsys_pipeline_architect_patterns_anti_score_before_filter_decision():
    import capri_runtime.recsys_pipeline_architect_patterns as m
    r1 = m.recsys_pipeline_architect_patterns_anti_score_before_filter_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.recsys_pipeline_architect_patterns_anti_score_before_filter_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_recsys_pipeline_architect_patterns_anti_sync_side_effects_decision():
    import capri_runtime.recsys_pipeline_architect_patterns as m
    r1 = m.recsys_pipeline_architect_patterns_anti_sync_side_effects_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.recsys_pipeline_architect_patterns_anti_sync_side_effects_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_recsys_pipeline_architect_patterns_anti_single_relevance_score_decision():
    import capri_runtime.recsys_pipeline_architect_patterns as m
    r1 = m.recsys_pipeline_architect_patterns_anti_single_relevance_score_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.recsys_pipeline_architect_patterns_anti_single_relevance_score_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_recsys_pipeline_architect_patterns_anti_joint_scoring_default_decision():
    import capri_runtime.recsys_pipeline_architect_patterns as m
    r1 = m.recsys_pipeline_architect_patterns_anti_joint_scoring_default_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.recsys_pipeline_architect_patterns_anti_joint_scoring_default_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_recsys_pipeline_architect_patterns_anti_pseudocode_scaffold_decision():
    import capri_runtime.recsys_pipeline_architect_patterns as m
    r1 = m.recsys_pipeline_architect_patterns_anti_pseudocode_scaffold_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.recsys_pipeline_architect_patterns_anti_pseudocode_scaffold_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_recsys_pipeline_architect_patterns_anti_silent_tradeoffs_decision():
    import capri_runtime.recsys_pipeline_architect_patterns as m
    r1 = m.recsys_pipeline_architect_patterns_anti_silent_tradeoffs_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.recsys_pipeline_architect_patterns_anti_silent_tradeoffs_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
