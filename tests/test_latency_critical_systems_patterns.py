"""Tests for latency_critical_systems_patterns."""

import pytest

from capri_runtime import latency_critical_systems_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_METRICS, m.AREA_HOTPATH, m.AREA_QUEUES,
        m.AREA_CACHES, m.AREA_READBACK, m.AREA_PROFILING,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_METRICS", "AREA_HOTPATH", "AREA_QUEUES",
        "AREA_CACHES", "AREA_READBACK", "AREA_PROFILING",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('Latency metrics track p50, p95, p99, throughput, and freshness age.') == m.AREA_METRICS
    assert m.classify_pattern_area('Hot path mapping identifies and optimizes critical code paths.') == m.AREA_HOTPATH
    assert m.classify_pattern_area('Queue depth monitors backlog, consumer lag, and throughput.') == m.AREA_QUEUES
    assert m.classify_pattern_area('Cache strategy optimizes cache hit ratios and freshness.') == m.AREA_CACHES
    assert m.classify_pattern_area('Live readbacks verify latency claims with real traffic.') == m.AREA_READBACK
    assert m.classify_pattern_area('Profiling identifies CPU, memory, and I/O bottlenecks.') == m.AREA_PROFILING


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_METRICS) == m.IDIOMS[m.AREA_METRICS]
    assert m.select_idiom(m.AREA_HOTPATH) == m.IDIOMS[m.AREA_HOTPATH]
    assert m.select_idiom(m.AREA_QUEUES) == m.IDIOMS[m.AREA_QUEUES]
    assert m.select_idiom(m.AREA_CACHES) == m.IDIOMS[m.AREA_CACHES]
    assert m.select_idiom(m.AREA_READBACK) == m.IDIOMS[m.AREA_READBACK]
    assert m.select_idiom(m.AREA_PROFILING) == m.IDIOMS[m.AREA_PROFILING]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('latency tracked using only average metrics', ['avg_only_metrics'])),
        (('optimization performed without hot path mapping', ['no_hotpath_map'])),
        (('queues growing without depth monitoring or bounds', ['unbounded_queues'])),
        (('stale cache data served without freshness checks', ['stale_cache'])),
        (('latency claims made without live readback verification', ['no_readback'])),
        (('bottlenecks identified by guessing instead of profiling', ['guess_profiling'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == list(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('Latency is tracked with p50/p95/p99 metrics, hot paths are mapped and optimized, queue depth is monitored, cache freshness is checked, claims are verified with live readbacks, and bottlenecks are profiled.') == []


def test_review_is_frozen_dataclass():
    review = m.review_latency_critical_systems_code('Latency is tracked with p50/p95/p99 metrics, hot paths are mapped and optimized, queue depth is monitored, cache freshness is checked, claims are verified with live readbacks, and bottlenecks are profiled.')
    assert review.area == m.classify_pattern_area('Latency is tracked with p50/p95/p99 metrics, hot paths are mapped and optimized, queue depth is monitored, cache freshness is checked, claims are verified with live readbacks, and bottlenecks are profiled.')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_latency_critical_systems_code('Latency is tracked with p50/p95/p99 metrics, hot paths are mapped and optimized, queue depth is monitored, cache freshness is checked, claims are verified with live readbacks, and bottlenecks are profiled.')
    out = m.format_review(review)
    assert "# Latency-Critical Systems Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['latency tracked using only average metrics', 'optimization performed without hot path mapping', 'queues growing without depth monitoring or bounds', 'stale cache data served without freshness checks', 'latency claims made without live readback verification', 'bottlenecks identified by guessing instead of profiling'])
    review = m.review_latency_critical_systems_code(code)
    assert set(review.anti_patterns) == {'unbounded_queues', 'stale_cache', 'avg_only_metrics', 'no_readback', 'guess_profiling', 'no_hotpath_map'}


def test_latency_critical_systems_patterns_latency_metrics_decision():
    import capri_runtime.latency_critical_systems_patterns as m
    r1 = m.latency_critical_systems_patterns_latency_metrics_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.latency_critical_systems_patterns_latency_metrics_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_latency_critical_systems_patterns_hot_path_mapping_decision():
    import capri_runtime.latency_critical_systems_patterns as m
    r1 = m.latency_critical_systems_patterns_hot_path_mapping_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.latency_critical_systems_patterns_hot_path_mapping_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_latency_critical_systems_patterns_queue_depth_decision():
    import capri_runtime.latency_critical_systems_patterns as m
    r1 = m.latency_critical_systems_patterns_queue_depth_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.latency_critical_systems_patterns_queue_depth_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_latency_critical_systems_patterns_cache_strategy_decision():
    import capri_runtime.latency_critical_systems_patterns as m
    r1 = m.latency_critical_systems_patterns_cache_strategy_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.latency_critical_systems_patterns_cache_strategy_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_latency_critical_systems_patterns_live_readbacks_decision():
    import capri_runtime.latency_critical_systems_patterns as m
    r1 = m.latency_critical_systems_patterns_live_readbacks_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.latency_critical_systems_patterns_live_readbacks_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_latency_critical_systems_patterns_profiling_decision():
    import capri_runtime.latency_critical_systems_patterns as m
    r1 = m.latency_critical_systems_patterns_profiling_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.latency_critical_systems_patterns_profiling_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_latency_critical_systems_patterns_anti_avg_only_metrics_decision():
    import capri_runtime.latency_critical_systems_patterns as m
    r1 = m.latency_critical_systems_patterns_anti_avg_only_metrics_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.latency_critical_systems_patterns_anti_avg_only_metrics_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_latency_critical_systems_patterns_anti_no_hotpath_map_decision():
    import capri_runtime.latency_critical_systems_patterns as m
    r1 = m.latency_critical_systems_patterns_anti_no_hotpath_map_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.latency_critical_systems_patterns_anti_no_hotpath_map_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_latency_critical_systems_patterns_anti_unbounded_queues_decision():
    import capri_runtime.latency_critical_systems_patterns as m
    r1 = m.latency_critical_systems_patterns_anti_unbounded_queues_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.latency_critical_systems_patterns_anti_unbounded_queues_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_latency_critical_systems_patterns_anti_stale_cache_decision():
    import capri_runtime.latency_critical_systems_patterns as m
    r1 = m.latency_critical_systems_patterns_anti_stale_cache_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.latency_critical_systems_patterns_anti_stale_cache_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_latency_critical_systems_patterns_anti_no_readback_decision():
    import capri_runtime.latency_critical_systems_patterns as m
    r1 = m.latency_critical_systems_patterns_anti_no_readback_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.latency_critical_systems_patterns_anti_no_readback_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_latency_critical_systems_patterns_anti_guess_profiling_decision():
    import capri_runtime.latency_critical_systems_patterns as m
    r1 = m.latency_critical_systems_patterns_anti_guess_profiling_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.latency_critical_systems_patterns_anti_guess_profiling_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
