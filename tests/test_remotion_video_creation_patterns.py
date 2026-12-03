"""Tests for capri_runtime.remotion_video_creation_patterns (S632)."""

import dataclasses

import pytest

from capri_runtime.remotion_video_creation_patterns import (
    AREA_RULES, AREA_COMPOSITION, AREA_ANIMATION, AREA_MEDIA, AREA_CAPTIONS, AREA_ADVANCED,
    ANTI_PATTERNS, PATTERN_AREAS, RemotionVideoCreationReview, classify_pattern_area,
    detect_anti_pattern, format_review, review_remotion_video_creation_code,
    select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ('rule lookup and domain knowledge', AREA_RULES),
    ('composition setup and props', AREA_COMPOSITION),
    ('animation timing and curves', AREA_ANIMATION),
    ('media assets and audio', AREA_MEDIA),
    ('captions and charts', AREA_CAPTIONS),
    ('3d three js and lottie', AREA_ADVANCED),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_area_rules():
    assert classify_pattern_area("unrelated") == AREA_RULES


@pytest.mark.parametrize("area", [AREA_RULES, AREA_COMPOSITION, AREA_ANIMATION, AREA_MEDIA, AREA_CAPTIONS, AREA_ADVANCED])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_returns_default():
    assert select_idiom("nope") == select_idiom(AREA_RULES)


@pytest.mark.parametrize("anti,code", [
    ('unread_rules', 'domain rule skipped while writing remotion code'),
    ('manual_timing_guesses', 'manual timing guesses for animation'),
    ('unencoded_assets', 'media import failed and the asset format unchecked'),
    ('caption_overflow', 'caption overflow in the container'),
    ('unsupported_media', 'video format unsupported and not decodable'),
    ('missing_font_handling', 'typography skipped and font handling absent'),
])
def test_detect_anti_pattern_finds_each(anti, code):
    assert anti in detect_anti_pattern(code)


@pytest.mark.parametrize("anti", list(ANTI_PATTERNS))
def test_detect_anti_pattern_false_negative(anti):
    trigger = {
        'unread_rules': 'domain rules read before code',
        'manual_timing_guesses': 'timing curve and sequencing used',
        'unencoded_assets': 'asset encoded and media imported correctly',
        'caption_overflow': 'caption fits and overflow checked',
        'unsupported_media': 'media format supported and decodable checked',
        'missing_font_handling': 'font loaded and typography handled',
    }[anti]
    assert anti not in detect_anti_pattern(trigger)


def test_review_fields_and_frozen():
    review = review_remotion_video_creation_code('rule lookup and domain knowledge')
    assert isinstance(review, RemotionVideoCreationReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = AREA_RULES


def test_review_clean_code_no_anti_patterns():
    review = review_remotion_video_creation_code('rules read before animation with a timing curve')
    assert review.anti_patterns == ()


def test_format_review_contains_fields():
    review = review_remotion_video_creation_code('domain rule skipped while writing remotion code')
    text = format_review(review)
    assert 'Remotion Video Creation Review' in text
    assert review.area in text
    assert 'unread_rules' in text
