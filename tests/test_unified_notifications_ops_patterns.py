"""Tests for capri_runtime.unified_notifications_ops_patterns (S531)."""

import dataclasses

import pytest

from capri_runtime.unified_notifications_ops_patterns import (
    AREA_SEVERITY, AREA_ROUTING, AREA_DEDUP, AREA_SUPPRESSION, AREA_QUIET, AREA_AUDIT,
    ANTI_PATTERNS, PATTERN_AREAS, UnifiedNotificationsOpsReview, classify_pattern_area,
    detect_anti_pattern, format_review, review_unified_notifications_ops_code,
    select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("severity model classified", AREA_SEVERITY),
    ("routing rules channel", AREA_ROUTING),
    ("deduplication group repeats", AREA_DEDUP),
    ("suppression noisy", AREA_SUPPRESSION),
    ("quiet hours non urgent", AREA_QUIET),
    ("auditability recorded", AREA_AUDIT),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_severity():
    assert classify_pattern_area("unrelated") == AREA_SEVERITY


@pytest.mark.parametrize("area", [AREA_SEVERITY, AREA_ROUTING, AREA_DEDUP, AREA_SUPPRESSION, AREA_QUIET, AREA_AUDIT])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_falls_back():
    assert select_idiom("bogus") == select_idiom(AREA_SEVERITY)


@pytest.mark.parametrize("name", sorted(ANTI_PATTERNS))
def test_anti_patterns_have_descriptions(name):
    assert isinstance(ANTI_PATTERNS[name], str) and ANTI_PATTERNS[name]


def test_detect_no_anti_pattern():
    assert detect_anti_pattern("severity model, routing rules, dedup, suppression, quiet hours, audit") == []


def test_detect_one_severity():
    assert "one_severity" in detect_anti_pattern("severity level with one severity and all info")


def test_detect_no_routing():
    assert "no_routing" in detect_anti_pattern("channel and routing with no routing and routing omitted")


def test_detect_no_dedup():
    assert "no_dedup" in detect_anti_pattern("repeat with no dedup and dedup omitted")


def test_detect_no_suppression():
    assert "no_suppression" in detect_anti_pattern("noise with no suppress and suppression omitted")


def test_detect_no_quiet_hours():
    assert "no_quiet_hours" in detect_anti_pattern("quiet hours ignored, no quiet hours and quiet omitted")


def test_detect_dedup_overlong():
    assert "dedup_overlong" in detect_anti_pattern("dedup window with dedup overlong and no window bound")


def test_detect_no_audit():
    assert "no_audit" in detect_anti_pattern("audit and record with no audit and audit omitted")


def test_detect_no_fallback():
    assert "no_fallback" in detect_anti_pattern("fallback and degrade with no fallback and fallback omitted")


def test_review_is_frozen_dataclass():
    review = review_unified_notifications_ops_code("severity model")
    assert isinstance(review, UnifiedNotificationsOpsReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = "x"
    assert review.area == AREA_SEVERITY
    assert isinstance(review.anti_patterns, tuple)


def test_review_anti_patterns_detected():
    review = review_unified_notifications_ops_code("one severity and no routing")
    assert "one_severity" in review.anti_patterns
    assert "no_routing" in review.anti_patterns


def test_format_review_renders():
    review = review_unified_notifications_ops_code("severity model")
    text = format_review(review)
    assert "Unified Notifications Ops" in text
    assert review.area in text
    assert review.idiom in text


def test_format_review_with_anti_patterns():
    review = review_unified_notifications_ops_code("repeat with no dedup")
    text = format_review(review)
    assert "no_dedup" in text
