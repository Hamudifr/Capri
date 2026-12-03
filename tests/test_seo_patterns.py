"""Tests for capri_runtime.seo_patterns (S635)."""

import dataclasses

import pytest

from capri_runtime.seo_patterns import (
    AREA_RESEARCH, AREA_INTENT, AREA_STRUCTURE, AREA_OPTIMISE, AREA_VALIDATE, AREA_ANALYTICS,
    ANTI_PATTERNS, PATTERN_AREAS, SeoReview, classify_pattern_area,
    detect_anti_pattern, format_review, review_seo_code,
    select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ('keyword research and clusters', AREA_RESEARCH),
    ('intent mapping informational', AREA_INTENT),
    ('content structure and blueprint', AREA_STRUCTURE),
    ('on page optimisation and title', AREA_OPTIMISE),
    ('technical validation and schema', AREA_VALIDATE),
    ('analytics measurement and dashboard', AREA_ANALYTICS),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_area_research():
    assert classify_pattern_area("unrelated") == AREA_RESEARCH


@pytest.mark.parametrize("area", [AREA_RESEARCH, AREA_INTENT, AREA_STRUCTURE, AREA_OPTIMISE, AREA_VALIDATE, AREA_ANALYTICS])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_returns_default():
    assert select_idiom("nope") == select_idiom(AREA_RESEARCH)


@pytest.mark.parametrize("anti,code", [
    ('keyword_stuffing', 'keyword stuffing beyond the limit'),
    ('content_not_mapped_to_intent', 'intent mapping skipped in content production'),
    ('hashed_metrics', 'hashed metrics with labels discarded'),
    ('thin_content_padded', 'thin content padded to hit length'),
    ('schema_skipped', 'schema skipped before validation'),
    ('rank_chasing_priority', 'rank chasing as the priority strategy'),
])
def test_detect_anti_pattern_finds_each(anti, code):
    assert anti in detect_anti_pattern(code)


@pytest.mark.parametrize("anti", list(ANTI_PATTERNS))
def test_detect_anti_pattern_false_negative(anti):
    trigger = {
        'keyword_stuffing': 'natural keyword use with semantic usage',
        'content_not_mapped_to_intent': 'content mapped to search intent',
        'hashed_metrics': 'metric label preserved and metrics visible',
        'thin_content_padded': 'substantive content with substance prioritized',
        'schema_skipped': 'schema validated and structured data checked',
        'rank_chasing_priority': 'quality prioritized with intent first',
    }[anti]
    assert anti not in detect_anti_pattern(trigger)


def test_review_fields_and_frozen():
    review = review_seo_code('keyword research and clusters')
    assert isinstance(review, SeoReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = AREA_RESEARCH


def test_review_clean_code_no_anti_patterns():
    review = review_seo_code('keyword research with natural keyword use and schema validated')
    assert review.anti_patterns == ()


def test_format_review_contains_fields():
    review = review_seo_code('keyword stuffing beyond the limit')
    text = format_review(review)
    assert 'SEO Review' in text
    assert review.area in text
    assert 'keyword_stuffing' in text
