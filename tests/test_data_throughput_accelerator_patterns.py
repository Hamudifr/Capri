"""Tests for capri_runtime.data_throughput_accelerator_patterns (S581)."""

import dataclasses

import pytest

from capri_runtime.data_throughput_accelerator_patterns import (
    ANTI_PATTERNS, PATTERN_AREAS, AREA_ACCOUNTING, AREA_BENCHMARK,
    AREA_BOTTLENECK, AREA_CODIFY, AREA_FASTPATH, AREA_GUARDRAILS,
    DataThroughputAcceleratorReview, classify_pattern_area, detect_anti_pattern,
    format_review, review_data_throughput_accelerator_code, select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("isolate the pipeline bottleneck", AREA_BOTTLENECK),
    ("design a fast path with batching", AREA_FASTPATH),
    ("compare variants with a sample benchmark", AREA_BENCHMARK),
    ("prove correctness with an accounting block", AREA_ACCOUNTING),
    ("apply throughput guardrails for raw data", AREA_GUARDRAILS),
    ("codify the winning path into a job", AREA_CODIFY),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_bottleneck():
    assert classify_pattern_area("unrelated") == AREA_BOTTLENECK


@pytest.mark.parametrize("area", [AREA_ACCOUNTING, AREA_BENCHMARK, AREA_BOTTLENECK, AREA_CODIFY, AREA_FASTPATH, AREA_GUARDRAILS])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_returns_default():
    assert select_idiom("nope") == select_idiom(AREA_BOTTLENECK)


@pytest.mark.parametrize("anti,code", [
    ("no_bottleneck_isolation", "speed up the pipeline without profiling"),
    ("missing_accounting", "claim the pipeline complete without accounting"),
    ("destructive_speed", "delete raw data to look faster"),
    ("silent_file_skip", "failed file skipped silently"),
    ("mixed_tail_backfill", "tail freshness mixed with backfill status"),
    ("no_codify", "fast path not repeatable for the team"),
])
def test_detect_anti_pattern_finds_each(anti, code):
    assert anti in detect_anti_pattern(code)


@pytest.mark.parametrize("anti", list(ANTI_PATTERNS))
def test_detect_anti_pattern_false_negative(anti):
    trigger = {
        "no_bottleneck_isolation": "bottleneck isolated by profiling before optimizing",
        "missing_accounting": "accounting block produced and counts verified",
        "destructive_speed": "raw data preserved for audit",
        "silent_file_skip": "failed file reported and logged",
        "mixed_tail_backfill": "tail separated from backfill status",
        "no_codify": "path codified into a scheduled job",
    }[anti]
    assert anti not in detect_anti_pattern(trigger)


def test_review_fields_and_frozen():
    review = review_data_throughput_accelerator_code("isolate the pipeline bottleneck")
    assert isinstance(review, DataThroughputAcceleratorReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = AREA_CODIFY


def test_review_clean_code_no_anti_patterns():
    review = review_data_throughput_accelerator_code("bottleneck isolated by profiling before optimizing")
    assert review.anti_patterns == ()


def test_format_review_contains_fields():
    review = review_data_throughput_accelerator_code("delete raw data to look faster")
    text = format_review(review)
    assert "Data Throughput Accelerator Review" in text
    assert review.area in text
    assert "destructive_speed" in text


def test_data_throughput_accelerator_patterns_bottleneck_isolation_decision():
    import capri_runtime.data_throughput_accelerator_patterns as m
    r1 = m.data_throughput_accelerator_patterns_bottleneck_isolation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.data_throughput_accelerator_patterns_bottleneck_isolation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_data_throughput_accelerator_patterns_fast_path_decision():
    import capri_runtime.data_throughput_accelerator_patterns as m
    r1 = m.data_throughput_accelerator_patterns_fast_path_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.data_throughput_accelerator_patterns_fast_path_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_data_throughput_accelerator_patterns_benchmarking_decision():
    import capri_runtime.data_throughput_accelerator_patterns as m
    r1 = m.data_throughput_accelerator_patterns_benchmarking_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.data_throughput_accelerator_patterns_benchmarking_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_data_throughput_accelerator_patterns_accounting_decision():
    import capri_runtime.data_throughput_accelerator_patterns as m
    r1 = m.data_throughput_accelerator_patterns_accounting_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.data_throughput_accelerator_patterns_accounting_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_data_throughput_accelerator_patterns_guardrails_decision():
    import capri_runtime.data_throughput_accelerator_patterns as m
    r1 = m.data_throughput_accelerator_patterns_guardrails_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.data_throughput_accelerator_patterns_guardrails_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_data_throughput_accelerator_patterns_codify_decision():
    import capri_runtime.data_throughput_accelerator_patterns as m
    r1 = m.data_throughput_accelerator_patterns_codify_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.data_throughput_accelerator_patterns_codify_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_data_throughput_accelerator_patterns_anti_no_bottleneck_isolation_decision():
    import capri_runtime.data_throughput_accelerator_patterns as m
    r1 = m.data_throughput_accelerator_patterns_anti_no_bottleneck_isolation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.data_throughput_accelerator_patterns_anti_no_bottleneck_isolation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_data_throughput_accelerator_patterns_anti_missing_accounting_decision():
    import capri_runtime.data_throughput_accelerator_patterns as m
    r1 = m.data_throughput_accelerator_patterns_anti_missing_accounting_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.data_throughput_accelerator_patterns_anti_missing_accounting_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_data_throughput_accelerator_patterns_anti_destructive_speed_decision():
    import capri_runtime.data_throughput_accelerator_patterns as m
    r1 = m.data_throughput_accelerator_patterns_anti_destructive_speed_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.data_throughput_accelerator_patterns_anti_destructive_speed_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_data_throughput_accelerator_patterns_anti_silent_file_skip_decision():
    import capri_runtime.data_throughput_accelerator_patterns as m
    r1 = m.data_throughput_accelerator_patterns_anti_silent_file_skip_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.data_throughput_accelerator_patterns_anti_silent_file_skip_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_data_throughput_accelerator_patterns_anti_mixed_tail_backfill_decision():
    import capri_runtime.data_throughput_accelerator_patterns as m
    r1 = m.data_throughput_accelerator_patterns_anti_mixed_tail_backfill_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.data_throughput_accelerator_patterns_anti_mixed_tail_backfill_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_data_throughput_accelerator_patterns_anti_no_codify_decision():
    import capri_runtime.data_throughput_accelerator_patterns as m
    r1 = m.data_throughput_accelerator_patterns_anti_no_codify_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.data_throughput_accelerator_patterns_anti_no_codify_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
