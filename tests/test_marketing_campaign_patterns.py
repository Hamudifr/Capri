"""Tests for capri_runtime.marketing_campaign_patterns (S621)."""

import dataclasses

import pytest

from capri_runtime.marketing_campaign_patterns import (
    AREA_AUDIENCE, AREA_POSITIONING, AREA_CONTENT, AREA_VOICE, AREA_QUALITY, AREA_BANS,
    ANTI_PATTERNS, PATTERN_AREAS, MarketingCampaignReview, classify_pattern_area,
    detect_anti_pattern, format_review, review_marketing_campaign_code,
    select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ('define audience and competitor jobs to be done', AREA_AUDIENCE),
    ('positioning angle and benefit statement', AREA_POSITIONING),
    ('landing email and social calendar', AREA_CONTENT),
    ('voice tone and consistency', AREA_VOICE),
    ('quality gate and 5 second cta audit', AREA_QUALITY),
    ('banned superlative and urgency rules', AREA_BANS),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_area_audience():
    assert classify_pattern_area("unrelated") == AREA_AUDIENCE


@pytest.mark.parametrize("area", [AREA_AUDIENCE, AREA_POSITIONING, AREA_CONTENT, AREA_VOICE, AREA_QUALITY, AREA_BANS])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_returns_default():
    assert select_idiom("nope") == select_idiom(AREA_AUDIENCE)


@pytest.mark.parametrize("anti,code", [
    ('copy_before_positioning', 'copy written first, before positioning'),
    ('generic_cta', 'generic cta with learn more'),
    ('banned_superlatives', 'game changing superlative kept in copy'),
    ('fake_urgency', 'fake urgency with an invented deadline'),
    ('cross_channel_duplication', 'same copy pasted everywhere on every platform'),
    ('hollow_social_proof', 'thousands trust us proof without specifics'),
])
def test_detect_anti_pattern_finds_each(anti, code):
    assert anti in detect_anti_pattern(code)


@pytest.mark.parametrize("anti", list(ANTI_PATTERNS))
def test_detect_anti_pattern_false_negative(anti):
    trigger = {
        'copy_before_positioning': 'positioning locked and angle approved first',
        'generic_cta': 'specific cta earned by the audience',
        'banned_superlatives': 'superlative deleted and banned word removed',
        'fake_urgency': 'real deadline with urgency backed',
        'cross_channel_duplication': 'native copy per platform with specific copy',
        'hollow_social_proof': 'specific proof with customer detail',
    }[anti]
    assert anti not in detect_anti_pattern(trigger)


def test_review_fields_and_frozen():
    review = review_marketing_campaign_code('define audience and competitor jobs to be done')
    assert isinstance(review, MarketingCampaignReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = AREA_AUDIENCE


def test_review_clean_code_no_anti_patterns():
    review = review_marketing_campaign_code('positioning locked with specific cta earned')
    assert review.anti_patterns == ()


def test_format_review_contains_fields():
    review = review_marketing_campaign_code('copy written first, before positioning')
    text = format_review(review)
    assert 'Marketing Campaign Review' in text
    assert review.area in text
    assert 'copy_before_positioning' in text


def test_marketing_campaign_patterns_audience_research_decision():
    import capri_runtime.marketing_campaign_patterns as m
    r1 = m.marketing_campaign_patterns_audience_research_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.marketing_campaign_patterns_audience_research_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_marketing_campaign_patterns_positioning_first_decision():
    import capri_runtime.marketing_campaign_patterns as m
    r1 = m.marketing_campaign_patterns_positioning_first_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.marketing_campaign_patterns_positioning_first_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_marketing_campaign_patterns_content_production_decision():
    import capri_runtime.marketing_campaign_patterns as m
    r1 = m.marketing_campaign_patterns_content_production_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.marketing_campaign_patterns_content_production_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_marketing_campaign_patterns_voice_consistency_decision():
    import capri_runtime.marketing_campaign_patterns as m
    r1 = m.marketing_campaign_patterns_voice_consistency_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.marketing_campaign_patterns_voice_consistency_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_marketing_campaign_patterns_copy_quality_gate_decision():
    import capri_runtime.marketing_campaign_patterns as m
    r1 = m.marketing_campaign_patterns_copy_quality_gate_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.marketing_campaign_patterns_copy_quality_gate_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_marketing_campaign_patterns_hard_bans_removal_decision():
    import capri_runtime.marketing_campaign_patterns as m
    r1 = m.marketing_campaign_patterns_hard_bans_removal_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.marketing_campaign_patterns_hard_bans_removal_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_marketing_campaign_patterns_anti_copy_before_positioning_decision():
    import capri_runtime.marketing_campaign_patterns as m
    r1 = m.marketing_campaign_patterns_anti_copy_before_positioning_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.marketing_campaign_patterns_anti_copy_before_positioning_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_marketing_campaign_patterns_anti_generic_cta_decision():
    import capri_runtime.marketing_campaign_patterns as m
    r1 = m.marketing_campaign_patterns_anti_generic_cta_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.marketing_campaign_patterns_anti_generic_cta_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_marketing_campaign_patterns_anti_banned_superlatives_decision():
    import capri_runtime.marketing_campaign_patterns as m
    r1 = m.marketing_campaign_patterns_anti_banned_superlatives_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.marketing_campaign_patterns_anti_banned_superlatives_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_marketing_campaign_patterns_anti_fake_urgency_decision():
    import capri_runtime.marketing_campaign_patterns as m
    r1 = m.marketing_campaign_patterns_anti_fake_urgency_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.marketing_campaign_patterns_anti_fake_urgency_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_marketing_campaign_patterns_anti_cross_channel_duplication_decision():
    import capri_runtime.marketing_campaign_patterns as m
    r1 = m.marketing_campaign_patterns_anti_cross_channel_duplication_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.marketing_campaign_patterns_anti_cross_channel_duplication_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_marketing_campaign_patterns_anti_hollow_social_proof_decision():
    import capri_runtime.marketing_campaign_patterns as m
    r1 = m.marketing_campaign_patterns_anti_hollow_social_proof_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.marketing_campaign_patterns_anti_hollow_social_proof_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
