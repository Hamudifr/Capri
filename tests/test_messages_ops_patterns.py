"""Tests for capri_runtime.messages_ops_patterns (S530)."""

import dataclasses

import pytest

from capri_runtime.messages_ops_patterns import (
    AREA_SEARCH, AREA_EVIDENCE, AREA_RETRIEVE, AREA_RESOLVE, AREA_FRESH, AREA_ATTRIBUTION,
    ANTI_PATTERNS, PATTERN_AREAS, MessagesOpsReview, classify_pattern_area,
    detect_anti_pattern, format_review, review_messages_ops_code,
    select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("live search never cached", AREA_SEARCH),
    ("source evidence snippet", AREA_EVIDENCE),
    ("retrieve fetch specific message", AREA_RETRIEVE),
    ("resolve resolution unresolved", AREA_RESOLVE),
    ("fresh retrieval stale", AREA_FRESH),
    ("attribution account trigger", AREA_ATTRIBUTION),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_search():
    assert classify_pattern_area("unrelated") == AREA_SEARCH


@pytest.mark.parametrize("area", [AREA_SEARCH, AREA_EVIDENCE, AREA_RETRIEVE, AREA_RESOLVE, AREA_FRESH, AREA_ATTRIBUTION])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_falls_back():
    assert select_idiom("bogus") == select_idiom(AREA_SEARCH)


@pytest.mark.parametrize("name", sorted(ANTI_PATTERNS))
def test_anti_patterns_have_descriptions(name):
    assert isinstance(ANTI_PATTERNS[name], str) and ANTI_PATTERNS[name]


def test_detect_no_anti_pattern():
    assert detect_anti_pattern("live search, source evidence, retrieve the message, fresh retrieval") == []


def test_detect_guessed_content():
    assert "guessed_content" in detect_anti_pattern("guess the message content and invent the message")


def test_detect_no_source():
    assert "no_source" in detect_anti_pattern("message report with no source and source omitted")


def test_detect_stale_capture():
    assert "stale_capture" in detect_anti_pattern("message with a stale capture and cached copy")


def test_detect_auto_reply():
    assert "auto_reply" in detect_anti_pattern("thread with auto reply and reply without reading")


def test_detect_snippet_only():
    assert "snippet_only" in detect_anti_pattern("retrieve with snippet only and metadata only")


def test_detect_missing_dedup():
    assert "missing_dedup" in detect_anti_pattern("thread with missing dedup and ignore the duplicate")


def test_detect_missing_resolution():
    assert "missing_resolution" in detect_anti_pattern("unresolved with missing resolution and no resolution check")


def test_detect_no_update():
    assert "no_update" in detect_anti_pattern("message with no update and skip the update")


def test_review_is_frozen_dataclass():
    review = review_messages_ops_code("live search")
    assert isinstance(review, MessagesOpsReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = "x"
    assert review.area == AREA_SEARCH
    assert isinstance(review.anti_patterns, tuple)


def test_review_anti_patterns_detected():
    review = review_messages_ops_code("guess the message content and stale capture")
    assert "guessed_content" in review.anti_patterns
    assert "stale_capture" in review.anti_patterns


def test_format_review_renders():
    review = review_messages_ops_code("live search")
    text = format_review(review)
    assert "Messages Ops" in text
    assert review.area in text
    assert review.idiom in text


def test_format_review_with_anti_patterns():
    review = review_messages_ops_code("message report with no source")
    text = format_review(review)
    assert "no_source" in text


def test_messages_ops_patterns_live_search_decision():
    import capri_runtime.messages_ops_patterns as m
    r1 = m.messages_ops_patterns_live_search_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.messages_ops_patterns_live_search_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_messages_ops_patterns_source_evidence_decision():
    import capri_runtime.messages_ops_patterns as m
    r1 = m.messages_ops_patterns_source_evidence_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.messages_ops_patterns_source_evidence_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_messages_ops_patterns_retrieve_decision():
    import capri_runtime.messages_ops_patterns as m
    r1 = m.messages_ops_patterns_retrieve_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.messages_ops_patterns_retrieve_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_messages_ops_patterns_resolve_decision():
    import capri_runtime.messages_ops_patterns as m
    r1 = m.messages_ops_patterns_resolve_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.messages_ops_patterns_resolve_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_messages_ops_patterns_fresh_retrieval_decision():
    import capri_runtime.messages_ops_patterns as m
    r1 = m.messages_ops_patterns_fresh_retrieval_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.messages_ops_patterns_fresh_retrieval_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_messages_ops_patterns_attribution_decision():
    import capri_runtime.messages_ops_patterns as m
    r1 = m.messages_ops_patterns_attribution_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.messages_ops_patterns_attribution_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_messages_ops_patterns_anti_guessed_content_decision():
    import capri_runtime.messages_ops_patterns as m
    r1 = m.messages_ops_patterns_anti_guessed_content_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.messages_ops_patterns_anti_guessed_content_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_messages_ops_patterns_anti_no_source_decision():
    import capri_runtime.messages_ops_patterns as m
    r1 = m.messages_ops_patterns_anti_no_source_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.messages_ops_patterns_anti_no_source_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_messages_ops_patterns_anti_stale_capture_decision():
    import capri_runtime.messages_ops_patterns as m
    r1 = m.messages_ops_patterns_anti_stale_capture_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.messages_ops_patterns_anti_stale_capture_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_messages_ops_patterns_anti_auto_reply_decision():
    import capri_runtime.messages_ops_patterns as m
    r1 = m.messages_ops_patterns_anti_auto_reply_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.messages_ops_patterns_anti_auto_reply_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_messages_ops_patterns_anti_snippet_only_decision():
    import capri_runtime.messages_ops_patterns as m
    r1 = m.messages_ops_patterns_anti_snippet_only_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.messages_ops_patterns_anti_snippet_only_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_messages_ops_patterns_anti_missing_dedup_decision():
    import capri_runtime.messages_ops_patterns as m
    r1 = m.messages_ops_patterns_anti_missing_dedup_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.messages_ops_patterns_anti_missing_dedup_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_messages_ops_patterns_anti_missing_resolution_decision():
    import capri_runtime.messages_ops_patterns as m
    r1 = m.messages_ops_patterns_anti_missing_resolution_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.messages_ops_patterns_anti_missing_resolution_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_messages_ops_patterns_anti_no_update_decision():
    import capri_runtime.messages_ops_patterns as m
    r1 = m.messages_ops_patterns_anti_no_update_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.messages_ops_patterns_anti_no_update_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
