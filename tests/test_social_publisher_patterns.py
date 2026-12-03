"""Tests for capri_runtime.social_publisher_patterns (S638)."""

import dataclasses

import pytest

from capri_runtime.social_publisher_patterns import (
    AREA_STRATEGY, AREA_ORGANIC, AREA_PAID, AREA_TRACK, AREA_SCHEDULE, AREA_GOVERNANCE,
    ANTI_PATTERNS, PATTERN_AREAS, SocialPublisherReview, classify_pattern_area,
    detect_anti_pattern, format_review, review_social_publisher_code,
    select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ('two channel strategy and channels', AREA_STRATEGY),
    ('organic cards and content', AREA_ORGANIC),
    ('paid boosts', AREA_PAID),
    ('utm tracking and links', AREA_TRACK),
    ('cadence scheduling and cross post', AREA_SCHEDULE),
    ('governance checklist and approval', AREA_GOVERNANCE),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_area_strategy():
    assert classify_pattern_area("unrelated") == AREA_STRATEGY


@pytest.mark.parametrize("area", [AREA_STRATEGY, AREA_ORGANIC, AREA_PAID, AREA_TRACK, AREA_SCHEDULE, AREA_GOVERNANCE])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_returns_default():
    assert select_idiom("nope") == select_idiom(AREA_STRATEGY)


@pytest.mark.parametrize("anti,code", [
    ('paid_only_post', 'separate paid only post for boost'),
    ('tracking_skipped', 'link tracking skipped without utm'),
    ('cross_posted_same_cadence', 'cross posted on the same cadence'),
    ('generic_hooks', 'generic hooks on every platform'),
    ('boost_without_organic', 'paid boost before any organic run'),
    ('no_governance_check', 'governance check skipped before publish'),
])
def test_detect_anti_pattern_finds_each(anti, code):
    assert anti in detect_anti_pattern(code)


@pytest.mark.parametrize("anti", list(ANTI_PATTERNS))
def test_detect_anti_pattern_false_negative(anti):
    trigger = {
        'paid_only_post': 'boost the same post url',
        'tracking_skipped': 'utm applied with tracking attached',
        'cross_posted_same_cadence': 'staggered with platform native cadence',
        'generic_hooks': 'platform native hook and custom hooks',
        'boost_without_organic': 'boost after organic runs first',
        'no_governance_check': 'governance checklist run with approval done',
    }[anti]
    assert anti not in detect_anti_pattern(trigger)


def test_review_fields_and_frozen():
    review = review_social_publisher_code('two channel strategy and channels')
    assert isinstance(review, SocialPublisherReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = AREA_STRATEGY


def test_review_clean_code_no_anti_patterns():
    review = review_social_publisher_code('boost the same post url after organic with utm applied')
    assert review.anti_patterns == ()


def test_format_review_contains_fields():
    review = review_social_publisher_code('separate paid only post for boost')
    text = format_review(review)
    assert 'Social Publisher Review' in text
    assert review.area in text
    assert 'paid_only_post' in text
