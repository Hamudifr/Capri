"""Tests for capri_runtime.latency_critical_systems (S346)."""
import pytest

from capri_runtime.latency_critical_systems import (
    LatencyError,
    percentile,
    latency_stats,
    freshness_age,
    check_freshness,
    queue_status,
    slo_check,
    latency_report,
)

VALS = [10, 20, 30, 40, 50, 60, 70, 80, 90, 100]


# --- percentile -----------------------------------------------------

def test_percentile_interpolation():
    assert abs(percentile(VALS, 50) - 55.0) < 1e-9
    assert abs(percentile(VALS, 95) - 95.5) < 1e-9
    assert abs(percentile(VALS, 99) - 99.1) < 1e-9


def test_percentile_bounds():
    assert percentile(VALS, 0) == 10.0
    assert percentile(VALS, 100) == 100.0


def test_percentile_single():
    assert percentile([50], 95) == 50.0


def test_percentile_two():
    assert abs(percentile([10, 20], 50) - 15.0) < 1e-9


def test_percentile_empty():
    with pytest.raises(LatencyError):
        percentile([], 50)


def test_percentile_out_of_range():
    with pytest.raises(LatencyError):
        percentile([1, 2], 150)
    with pytest.raises(LatencyError):
        percentile([1, 2], -5)


# --- latency stats --------------------------------------------------

def test_latency_stats():
    st = latency_stats(VALS)
    assert st.count == 10
    assert st.minimum == 10
    assert st.maximum == 100
    assert abs(st.mean - 55.0) < 1e-9
    assert abs(st.p50 - 55.0) < 1e-9
    assert abs(st.p95 - 95.5) < 1e-9
    assert abs(st.p99 - 99.1) < 1e-9


def test_latency_stats_empty():
    with pytest.raises(LatencyError):
        latency_stats([])


def test_latency_stats_negative():
    with pytest.raises(LatencyError):
        latency_stats([1, -2, 3])


# --- freshness ------------------------------------------------------

def test_freshness_age():
    assert freshness_age(100, 130) == 30


def test_check_freshness():
    assert check_freshness(30, 50) is True
    assert check_freshness(60, 50) is False
    assert check_freshness(50, 50) is True  # exactly at budget


def test_check_freshness_bad_budget():
    with pytest.raises(LatencyError):
        check_freshness(1, -1)


# --- queue ----------------------------------------------------------

def test_queue_ok():
    assert queue_status(10, 100).status == "ok"


def test_queue_warning():
    assert queue_status(70, 100).status == "warning"


def test_queue_critical():
    assert queue_status(100, 100).status == "critical"
    assert queue_status(150, 100).status == "critical"


def test_queue_depth_and_watermark():
    q = queue_status(70, 100)
    assert q.depth == 70 and q.high_watermark == 100


def test_queue_bad_depth():
    with pytest.raises(LatencyError):
        queue_status(-1, 100)


def test_queue_bad_watermark():
    with pytest.raises(LatencyError):
        queue_status(5, 0)


# --- SLO ------------------------------------------------------------

def test_slo_met():
    r = slo_check(95, 100)
    assert r.met and r.margin == 5


def test_slo_breach():
    r = slo_check(110, 100)
    assert not r.met and r.margin == -10


def test_slo_at_budget():
    r = slo_check(100, 100)
    assert r.met and r.margin == 0


def test_slo_bad():
    with pytest.raises(LatencyError):
        slo_check(-1, 100)
    with pytest.raises(LatencyError):
        slo_check(100, -1)


# --- combined report ------------------------------------------------

def test_report_healthy():
    rep = latency_report(VALS, 100, 30, 50, 10, 100)
    assert rep.healthy
    assert rep.slo.met and rep.freshness_ok
    assert rep.queue.status == "ok"


def test_report_slo_breach():
    rep = latency_report(VALS, 90, 30, 50, 10, 100)
    assert not rep.healthy
    assert not rep.slo.met


def test_report_stale():
    rep = latency_report(VALS, 100, 60, 50, 10, 100)
    assert not rep.healthy
    assert not rep.freshness_ok


def test_report_queue_critical():
    rep = latency_report(VALS, 100, 30, 50, 100, 100)
    assert not rep.healthy
    assert rep.queue.status == "critical"


def test_report_warning_still_healthy():
    # A warning queue is not critical, so the report stays healthy.
    rep = latency_report(VALS, 100, 30, 50, 70, 100)
    assert rep.queue.status == "warning"
    assert rep.healthy
