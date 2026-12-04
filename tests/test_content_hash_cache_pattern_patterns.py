"""Tests for capri_runtime.content_hash_cache_pattern_patterns (S576)."""

import dataclasses

import pytest

from capri_runtime.content_hash_cache_pattern_patterns import (
    ANTI_PATTERNS, PATTERN_AREAS, AREA_ENTRY, AREA_FLAG, AREA_HASH,
    AREA_KEY, AREA_SERVICE, AREA_STORAGE,
    ContentHashCachePatternReview, classify_pattern_area, detect_anti_pattern,
    format_review, review_content_hash_cache_pattern_code, select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("cache key path independent", AREA_KEY),
    ("sha256 hash computation", AREA_HASH),
    ("cache entry frozen dataclass", AREA_ENTRY),
    ("cache storage json file", AREA_STORAGE),
    ("service layer wrapper pure", AREA_SERVICE),
    ("cache flag cli option", AREA_FLAG),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_key():
    assert classify_pattern_area("unrelated") == AREA_KEY


@pytest.mark.parametrize("area", [AREA_ENTRY, AREA_FLAG, AREA_HASH, AREA_KEY, AREA_SERVICE, AREA_STORAGE])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_returns_default():
    assert select_idiom("nope") == select_idiom(AREA_KEY)


@pytest.mark.parametrize("anti,code", [
    ("path_based_key", "path based cache key"),
    ("whole_file_hash", "hash whole file in memory"),
    ("no_chunking", "large file no chunking"),
    ("no_corruption_handling", "corruption raises instead of miss"),
    ("no_service_layer", "cache logic mixed in function"),
    ("no_cache_flag", "cli with no cache flag"),
])
def test_detect_anti_pattern_finds_each(anti, code):
    assert anti in detect_anti_pattern(code)


@pytest.mark.parametrize("anti", list(ANTI_PATTERNS))
def test_detect_anti_pattern_false_negative(anti):
    trigger = {
        "path_based_key": "content hash as cache key",
        "whole_file_hash": "chunked hash with 64kb chunks",
        "no_chunking": "chunked read with chunk size",
        "no_corruption_handling": "corruption treated as cache miss",
        "no_service_layer": "pure function wrapped by service layer",
        "no_cache_flag": "--cache option added",
    }[anti]
    assert anti not in detect_anti_pattern(trigger)


def test_review_fields_and_frozen():
    review = review_content_hash_cache_pattern_code("cache key path independent")
    assert isinstance(review, ContentHashCachePatternReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = AREA_FLAG


def test_review_clean_code_no_anti_patterns():
    review = review_content_hash_cache_pattern_code("content hash as cache key")
    assert review.anti_patterns == ()


def test_format_review_contains_fields():
    review = review_content_hash_cache_pattern_code("path based cache key")
    text = format_review(review)
    assert "Content-Hash Cache Pattern Review" in text
    assert review.area in text
    assert "path_based_key" in text


def test_content_hash_cache_pattern_patterns_cache_key_decision():
    import capri_runtime.content_hash_cache_pattern_patterns as m
    r1 = m.content_hash_cache_pattern_patterns_cache_key_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.content_hash_cache_pattern_patterns_cache_key_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_content_hash_cache_pattern_patterns_hash_computation_decision():
    import capri_runtime.content_hash_cache_pattern_patterns as m
    r1 = m.content_hash_cache_pattern_patterns_hash_computation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.content_hash_cache_pattern_patterns_hash_computation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_content_hash_cache_pattern_patterns_cache_entry_decision():
    import capri_runtime.content_hash_cache_pattern_patterns as m
    r1 = m.content_hash_cache_pattern_patterns_cache_entry_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.content_hash_cache_pattern_patterns_cache_entry_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_content_hash_cache_pattern_patterns_cache_storage_decision():
    import capri_runtime.content_hash_cache_pattern_patterns as m
    r1 = m.content_hash_cache_pattern_patterns_cache_storage_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.content_hash_cache_pattern_patterns_cache_storage_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_content_hash_cache_pattern_patterns_service_layer_decision():
    import capri_runtime.content_hash_cache_pattern_patterns as m
    r1 = m.content_hash_cache_pattern_patterns_service_layer_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.content_hash_cache_pattern_patterns_service_layer_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_content_hash_cache_pattern_patterns_cache_flag_decision():
    import capri_runtime.content_hash_cache_pattern_patterns as m
    r1 = m.content_hash_cache_pattern_patterns_cache_flag_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.content_hash_cache_pattern_patterns_cache_flag_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_content_hash_cache_pattern_patterns_anti_path_based_key_decision():
    import capri_runtime.content_hash_cache_pattern_patterns as m
    r1 = m.content_hash_cache_pattern_patterns_anti_path_based_key_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.content_hash_cache_pattern_patterns_anti_path_based_key_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_content_hash_cache_pattern_patterns_anti_whole_file_hash_decision():
    import capri_runtime.content_hash_cache_pattern_patterns as m
    r1 = m.content_hash_cache_pattern_patterns_anti_whole_file_hash_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.content_hash_cache_pattern_patterns_anti_whole_file_hash_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_content_hash_cache_pattern_patterns_anti_no_chunking_decision():
    import capri_runtime.content_hash_cache_pattern_patterns as m
    r1 = m.content_hash_cache_pattern_patterns_anti_no_chunking_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.content_hash_cache_pattern_patterns_anti_no_chunking_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_content_hash_cache_pattern_patterns_anti_no_corruption_handling_decision():
    import capri_runtime.content_hash_cache_pattern_patterns as m
    r1 = m.content_hash_cache_pattern_patterns_anti_no_corruption_handling_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.content_hash_cache_pattern_patterns_anti_no_corruption_handling_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_content_hash_cache_pattern_patterns_anti_no_service_layer_decision():
    import capri_runtime.content_hash_cache_pattern_patterns as m
    r1 = m.content_hash_cache_pattern_patterns_anti_no_service_layer_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.content_hash_cache_pattern_patterns_anti_no_service_layer_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_content_hash_cache_pattern_patterns_anti_no_cache_flag_decision():
    import capri_runtime.content_hash_cache_pattern_patterns as m
    r1 = m.content_hash_cache_pattern_patterns_anti_no_cache_flag_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.content_hash_cache_pattern_patterns_anti_no_cache_flag_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
