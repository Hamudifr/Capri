"""Tests for capri_runtime.clickhouse_io_patterns (S573)."""

import dataclasses

import pytest

from capri_runtime.clickhouse_io_patterns import (
    ANTI_PATTERNS, PATTERN_AREAS, AREA_INSERT, AREA_MV, AREA_MONITOR,
    AREA_PIPELINE, AREA_QUERY, AREA_SCHEMA,
    ClickhouseIoReview, classify_pattern_area, detect_anti_pattern, format_review,
    review_clickhouse_io_code, select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("schema partition design", AREA_SCHEMA),
    ("insert bulk batch", AREA_INSERT),
    ("materialized view aggregation", AREA_MV),
    ("query optimization select join", AREA_QUERY),
    ("monitor table stats and merges", AREA_MONITOR),
    ("etl cdc pipeline", AREA_PIPELINE),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_schema():
    assert classify_pattern_area("unrelated") == AREA_SCHEMA


@pytest.mark.parametrize("area", [AREA_INSERT, AREA_MV, AREA_MONITOR, AREA_PIPELINE, AREA_QUERY, AREA_SCHEMA])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_returns_default():
    assert select_idiom("nope") == select_idiom(AREA_SCHEMA)


@pytest.mark.parametrize("anti,code", [
    ("select_star", "select * used in query"),
    ("final_used", "query with final used"),
    ("small_frequent_inserts", "small frequent inserts"),
    ("wrong_partition_key", "partition by id wrong key"),
    ("no_ordering_key", "no ordering key set"),
    ("too_many_joins", "too many joins in analytics"),
])
def test_detect_anti_pattern_finds_each(anti, code):
    assert anti in detect_anti_pattern(code)


@pytest.mark.parametrize("anti", list(ANTI_PATTERNS))
def test_detect_anti_pattern_false_negative(anti):
    trigger = {
        "select_star": "explicit columns specified in query",
        "final_used": "data merged before query",
        "small_frequent_inserts": "batch insert used for writes",
        "wrong_partition_key": "partition by date time",
        "no_ordering_key": "ordering key set in table",
        "too_many_joins": "join minimized by denormalize",
    }[anti]
    assert anti not in detect_anti_pattern(trigger)


def test_review_fields_and_frozen():
    review = review_clickhouse_io_code("schema partition design")
    assert isinstance(review, ClickhouseIoReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = AREA_PIPELINE


def test_review_clean_code_no_anti_patterns():
    review = review_clickhouse_io_code("explicit columns specified in query")
    assert review.anti_patterns == ()


def test_format_review_contains_fields():
    review = review_clickhouse_io_code("small frequent inserts")
    text = format_review(review)
    assert "ClickHouse IO Review" in text
    assert review.area in text
    assert "small_frequent_inserts" in text
