"""Tests for capri_runtime.short_video_distribution_patterns (S636)."""

import dataclasses

import pytest

from capri_runtime.short_video_distribution_patterns import (
    AREA_TIER, AREA_SPEC, AREA_CALENDAR, AREA_CLIP, AREA_ACCOUNT, AREA_EVAL,
    ANTI_PATTERNS, PATTERN_AREAS, ShortVideoDistributionReview, classify_pattern_area,
    detect_anti_pattern, format_review, review_short_video_distribution_code,
    select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ('channel tier ranking and effort', AREA_TIER),
    ('one spec and one master', AREA_SPEC),
    ('interaction calendar crowdsource', AREA_CALENDAR),
    ('vertical formats and clip ratios', AREA_CLIP),
    ('account strategy and persona', AREA_ACCOUNT),
    ('feedback eval and loop', AREA_EVAL),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_area_tier():
    assert classify_pattern_area("unrelated") == AREA_TIER


@pytest.mark.parametrize("area", [AREA_TIER, AREA_SPEC, AREA_CALENDAR, AREA_CLIP, AREA_ACCOUNT, AREA_EVAL])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_returns_default():
    assert select_idiom("nope") == select_idiom(AREA_TIER)


@pytest.mark.parametrize("anti,code", [
    ('one_spec_per_channel_rewritten', 'spec rewritten per channel platform'),
    ('no_crowdsourced_interaction', 'crowdsourced interaction skipped for feedback'),
    ('per_format_shoots', 'separate shoots per format aspect'),
    ('same_post_all_accounts', 'same post reused across all accounts'),
    ('tier_ignored', 'tier ignored, equal effort all channels'),
    ('no_feedback_loop', 'post launch feedback ignored, evaluation missing'),
])
def test_detect_anti_pattern_finds_each(anti, code):
    assert anti in detect_anti_pattern(code)


@pytest.mark.parametrize("anti", list(ANTI_PATTERNS))
def test_detect_anti_pattern_false_negative(anti):
    trigger = {
        'one_spec_per_channel_rewritten': 'one spec one master shared across channels',
        'no_crowdsourced_interaction': 'crowdsourced interaction scheduled with feedback',
        'per_format_shoots': 'single master clipped from the tallest aspect ratio',
        'same_post_all_accounts': 'distinct personas with platform native posts',
        'tier_ignored': 'tier routed with matched effort',
        'no_feedback_loop': 'results fed back through the feedback loop',
    }[anti]
    assert anti not in detect_anti_pattern(trigger)


def test_review_fields_and_frozen():
    review = review_short_video_distribution_code('channel tier ranking and effort')
    assert isinstance(review, ShortVideoDistributionReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = AREA_TIER


def test_review_clean_code_no_anti_patterns():
    review = review_short_video_distribution_code('one spec one master shared with tier routed')
    assert review.anti_patterns == ()


def test_format_review_contains_fields():
    review = review_short_video_distribution_code('spec rewritten per channel platform')
    text = format_review(review)
    assert 'Short-Video Distribution Review' in text
    assert review.area in text
    assert 'one_spec_per_channel_rewritten' in text


def test_short_video_distribution_patterns_channel_tier_routing_decision():
    import capri_runtime.short_video_distribution_patterns as m
    r1 = m.short_video_distribution_patterns_channel_tier_routing_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.short_video_distribution_patterns_channel_tier_routing_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_short_video_distribution_patterns_one_spec_one_master_decision():
    import capri_runtime.short_video_distribution_patterns as m
    r1 = m.short_video_distribution_patterns_one_spec_one_master_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.short_video_distribution_patterns_one_spec_one_master_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_short_video_distribution_patterns_interaction_calendar_decision():
    import capri_runtime.short_video_distribution_patterns as m
    r1 = m.short_video_distribution_patterns_interaction_calendar_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.short_video_distribution_patterns_interaction_calendar_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_short_video_distribution_patterns_format_clipping_decision():
    import capri_runtime.short_video_distribution_patterns as m
    r1 = m.short_video_distribution_patterns_format_clipping_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.short_video_distribution_patterns_format_clipping_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_short_video_distribution_patterns_account_strategy_decision():
    import capri_runtime.short_video_distribution_patterns as m
    r1 = m.short_video_distribution_patterns_account_strategy_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.short_video_distribution_patterns_account_strategy_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_short_video_distribution_patterns_feedback_evaluation_decision():
    import capri_runtime.short_video_distribution_patterns as m
    r1 = m.short_video_distribution_patterns_feedback_evaluation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.short_video_distribution_patterns_feedback_evaluation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_short_video_distribution_patterns_anti_one_spec_per_channel_rewritten_decision():
    import capri_runtime.short_video_distribution_patterns as m
    r1 = m.short_video_distribution_patterns_anti_one_spec_per_channel_rewritten_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.short_video_distribution_patterns_anti_one_spec_per_channel_rewritten_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_short_video_distribution_patterns_anti_no_crowdsourced_interaction_decision():
    import capri_runtime.short_video_distribution_patterns as m
    r1 = m.short_video_distribution_patterns_anti_no_crowdsourced_interaction_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.short_video_distribution_patterns_anti_no_crowdsourced_interaction_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_short_video_distribution_patterns_anti_per_format_shoots_decision():
    import capri_runtime.short_video_distribution_patterns as m
    r1 = m.short_video_distribution_patterns_anti_per_format_shoots_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.short_video_distribution_patterns_anti_per_format_shoots_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_short_video_distribution_patterns_anti_same_post_all_accounts_decision():
    import capri_runtime.short_video_distribution_patterns as m
    r1 = m.short_video_distribution_patterns_anti_same_post_all_accounts_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.short_video_distribution_patterns_anti_same_post_all_accounts_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_short_video_distribution_patterns_anti_tier_ignored_decision():
    import capri_runtime.short_video_distribution_patterns as m
    r1 = m.short_video_distribution_patterns_anti_tier_ignored_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.short_video_distribution_patterns_anti_tier_ignored_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_short_video_distribution_patterns_anti_no_feedback_loop_decision():
    import capri_runtime.short_video_distribution_patterns as m
    r1 = m.short_video_distribution_patterns_anti_no_feedback_loop_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.short_video_distribution_patterns_anti_no_feedback_loop_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
