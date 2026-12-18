"""Tests for canary_watch_patterns."""

import pytest

from capri_runtime import canary_watch_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_STATUS, m.AREA_CONSOLE, m.AREA_NETWORK,
        m.AREA_PERFORMANCE, m.AREA_ASSETS, m.AREA_STREAM,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_STATUS", "AREA_CONSOLE", "AREA_NETWORK",
        "AREA_PERFORMANCE", "AREA_ASSETS", "AREA_STREAM",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('watch http status codes against the baseline') == m.AREA_STATUS
    assert m.classify_pattern_area('count console errors after the deploy') == m.AREA_CONSOLE
    assert m.classify_pattern_area('check api and network failures in the watch') == m.AREA_NETWORK
    assert m.classify_pattern_area('measure lcp and cls against thresholds') == m.AREA_PERFORMANCE
    assert m.classify_pattern_area('verify content and asset loading in the watch') == m.AREA_ASSETS
    assert m.classify_pattern_area('check sse heartbeat latency during the watch') == m.AREA_STREAM


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_STATUS) == m.IDIOMS[m.AREA_STATUS]
    assert m.select_idiom(m.AREA_CONSOLE) == m.IDIOMS[m.AREA_CONSOLE]
    assert m.select_idiom(m.AREA_NETWORK) == m.IDIOMS[m.AREA_NETWORK]
    assert m.select_idiom(m.AREA_PERFORMANCE) == m.IDIOMS[m.AREA_PERFORMANCE]
    assert m.select_idiom(m.AREA_ASSETS) == m.IDIOMS[m.AREA_ASSETS]
    assert m.select_idiom(m.AREA_STREAM) == m.IDIOMS[m.AREA_STREAM]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('deploy results reported without comparing to a baseline', ['no_baseline_compare'])),
        (('console errors ignored during the post-deploy check', ['silent_console_errors'])),
        (('static asset failures ignored during the watch', ['asset_status_ignored'])),
        (('sse stream heartbeats ignored during the watch', ['sse_heartbeat_ignored'])),
        (('performance regressions ignored during the watch', ['perf_regression_ignored'])),
        (('the watch loop runs without a duration bound', ['watch_never_stops'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == list(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('The watch compares http status, console errors, and performance against the baseline within a bounded interval and duration.') == []


def test_review_is_frozen_dataclass():
    review = m.review_canary_watch_code('The watch compares http status, console errors, and performance against the baseline within a bounded interval and duration.')
    assert review.area == m.classify_pattern_area('The watch compares http status, console errors, and performance against the baseline within a bounded interval and duration.')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_canary_watch_code('The watch compares http status, console errors, and performance against the baseline within a bounded interval and duration.')
    out = m.format_review(review)
    assert "# Canary Watch Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['deploy results reported without comparing to a baseline', 'console errors ignored during the post-deploy check', 'static asset failures ignored during the watch', 'sse stream heartbeats ignored during the watch', 'performance regressions ignored during the watch', 'the watch loop runs without a duration bound'])
    review = m.review_canary_watch_code(code)
    assert set(review.anti_patterns) == {'perf_regression_ignored', 'sse_heartbeat_ignored', 'no_baseline_compare', 'asset_status_ignored', 'watch_never_stops', 'silent_console_errors'}


def test_canary_watch_patterns_http_status_decision():
    import capri_runtime.canary_watch_patterns as m
    r1 = m.canary_watch_patterns_http_status_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.canary_watch_patterns_http_status_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_canary_watch_patterns_console_errors_decision():
    import capri_runtime.canary_watch_patterns as m
    r1 = m.canary_watch_patterns_console_errors_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.canary_watch_patterns_console_errors_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_canary_watch_patterns_network_health_decision():
    import capri_runtime.canary_watch_patterns as m
    r1 = m.canary_watch_patterns_network_health_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.canary_watch_patterns_network_health_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_canary_watch_patterns_performance_decision():
    import capri_runtime.canary_watch_patterns as m
    r1 = m.canary_watch_patterns_performance_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.canary_watch_patterns_performance_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_canary_watch_patterns_static_assets_decision():
    import capri_runtime.canary_watch_patterns as m
    r1 = m.canary_watch_patterns_static_assets_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.canary_watch_patterns_static_assets_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_canary_watch_patterns_sse_heartbeat_decision():
    import capri_runtime.canary_watch_patterns as m
    r1 = m.canary_watch_patterns_sse_heartbeat_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.canary_watch_patterns_sse_heartbeat_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_canary_watch_patterns_anti_no_baseline_compare_decision():
    import capri_runtime.canary_watch_patterns as m
    r1 = m.canary_watch_patterns_anti_no_baseline_compare_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.canary_watch_patterns_anti_no_baseline_compare_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_canary_watch_patterns_anti_silent_console_errors_decision():
    import capri_runtime.canary_watch_patterns as m
    r1 = m.canary_watch_patterns_anti_silent_console_errors_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.canary_watch_patterns_anti_silent_console_errors_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_canary_watch_patterns_anti_asset_status_ignored_decision():
    import capri_runtime.canary_watch_patterns as m
    r1 = m.canary_watch_patterns_anti_asset_status_ignored_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.canary_watch_patterns_anti_asset_status_ignored_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_canary_watch_patterns_anti_sse_heartbeat_ignored_decision():
    import capri_runtime.canary_watch_patterns as m
    r1 = m.canary_watch_patterns_anti_sse_heartbeat_ignored_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.canary_watch_patterns_anti_sse_heartbeat_ignored_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_canary_watch_patterns_anti_perf_regression_ignored_decision():
    import capri_runtime.canary_watch_patterns as m
    r1 = m.canary_watch_patterns_anti_perf_regression_ignored_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.canary_watch_patterns_anti_perf_regression_ignored_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_canary_watch_patterns_anti_watch_never_stops_decision():
    import capri_runtime.canary_watch_patterns as m
    r1 = m.canary_watch_patterns_anti_watch_never_stops_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.canary_watch_patterns_anti_watch_never_stops_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
