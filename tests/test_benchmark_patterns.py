"""Tests for capri_runtime.benchmark_patterns (S481)."""

import dataclasses

import pytest

from capri_runtime.benchmark_patterns import (
    AREA_PAGE, AREA_API, AREA_BUILD, AREA_COMPARE, AREA_TARGETS, AREA_CI,
    ANTI_PATTERNS, PATTERN_AREAS, BenchmarkReview,
    classify_pattern_area, detect_anti_pattern, format_review,
    review_benchmark_code, select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("page performance", AREA_PAGE),
    ("api performance", AREA_API),
    ("build performance", AREA_BUILD),
    ("before after", AREA_COMPARE),
    ("target thresholds", AREA_TARGETS),
    ("ci integration", AREA_CI),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_page():
    assert classify_pattern_area("unrelated") == AREA_PAGE


@pytest.mark.parametrize("area", [AREA_PAGE, AREA_API, AREA_BUILD, AREA_COMPARE, AREA_TARGETS, AREA_CI])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_detect_no_baseline():
    code = "measure the metric and run the benchmark\n"
    assert "no_baseline_stored" in detect_anti_pattern(code)


def test_detect_no_ci_gate():
    code = "benchmark compare on pull requests without a gate\n"
    assert "no_ci_gate" in detect_anti_pattern(code)


def test_detect_no_targets():
    code = "measure the latency metric for the benchmark\n"
    assert "no_target_thresholds" in detect_anti_pattern(code)


def test_detect_untracked():
    code = "save baseline json to .ecc/benchmarks without tracking\n"
    assert "untracked_baseline" in detect_anti_pattern(code)


def test_detect_clean():
    code = (
        "save baseline; measure lcp/cls/inp; hit endpoints 100x for p50/p95/p99; "
        "targets set; git-tracked .ecc/benchmarks; run compare on every pr\n"
    )
    assert detect_anti_pattern(code) == []


def test_review_and_format():
    review = review_benchmark_code("measure the metric and run the benchmark")
    assert isinstance(review, BenchmarkReview)
    assert review.idiom == select_idiom(review.area)
    out = format_review(review)
    assert "# Benchmark Review" in out


def test_review_dataclass_is_frozen():
    review = review_benchmark_code("x = 1")
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = "other"


def test_anti_pattern_names_are_keys():
    for name in detect_anti_pattern("x = 1"):
        assert name in ANTI_PATTERNS


def test_benchmark_patterns_page_performance_decision():
    import capri_runtime.benchmark_patterns as m
    r1 = m.benchmark_patterns_page_performance_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.benchmark_patterns_page_performance_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_benchmark_patterns_api_performance_decision():
    import capri_runtime.benchmark_patterns as m
    r1 = m.benchmark_patterns_api_performance_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.benchmark_patterns_api_performance_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_benchmark_patterns_build_performance_decision():
    import capri_runtime.benchmark_patterns as m
    r1 = m.benchmark_patterns_build_performance_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.benchmark_patterns_build_performance_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_benchmark_patterns_before_after_decision():
    import capri_runtime.benchmark_patterns as m
    r1 = m.benchmark_patterns_before_after_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.benchmark_patterns_before_after_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_benchmark_patterns_target_thresholds_decision():
    import capri_runtime.benchmark_patterns as m
    r1 = m.benchmark_patterns_target_thresholds_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.benchmark_patterns_target_thresholds_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_benchmark_patterns_ci_integration_decision():
    import capri_runtime.benchmark_patterns as m
    r1 = m.benchmark_patterns_ci_integration_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.benchmark_patterns_ci_integration_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_benchmark_patterns_anti_no_baseline_stored_decision():
    import capri_runtime.benchmark_patterns as m
    r1 = m.benchmark_patterns_anti_no_baseline_stored_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.benchmark_patterns_anti_no_baseline_stored_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_benchmark_patterns_anti_no_before_after_decision():
    import capri_runtime.benchmark_patterns as m
    r1 = m.benchmark_patterns_anti_no_before_after_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.benchmark_patterns_anti_no_before_after_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_benchmark_patterns_anti_no_percentiles_decision():
    import capri_runtime.benchmark_patterns as m
    r1 = m.benchmark_patterns_anti_no_percentiles_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.benchmark_patterns_anti_no_percentiles_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_benchmark_patterns_anti_no_ci_gate_decision():
    import capri_runtime.benchmark_patterns as m
    r1 = m.benchmark_patterns_anti_no_ci_gate_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.benchmark_patterns_anti_no_ci_gate_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_benchmark_patterns_anti_no_target_thresholds_decision():
    import capri_runtime.benchmark_patterns as m
    r1 = m.benchmark_patterns_anti_no_target_thresholds_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.benchmark_patterns_anti_no_target_thresholds_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_benchmark_patterns_anti_untracked_baseline_decision():
    import capri_runtime.benchmark_patterns as m
    r1 = m.benchmark_patterns_anti_untracked_baseline_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.benchmark_patterns_anti_untracked_baseline_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
