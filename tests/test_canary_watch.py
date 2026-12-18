"""Tests for capri_runtime.canary_watch (S321)."""
import pytest

from capri_runtime.canary_watch import (
    CanaryCheck, CanaryRule, CanaryWatchError, CheckLevel, RuleOp,
    evaluate_check, watch_canary, DEFAULT_RULES,
)


def ck(name, value, baseline=None):
    return CanaryCheck(name, value, baseline)


# --- healthy / rollup ---------------------------------------------------

def test_all_healthy():
    r = watch_canary((
        ck("http_status", 200),
        ck("console_errors", 0),
        ck("lcp_seconds", 1.8, 1.6),
        ck("cls", 0.01),
        ck("api_latency_ms", 145, 120),
        ck("api_status", 200),
        ck("static_asset_errors", 0),
        ck("sse_heartbeat_ms", 80, 100),
    ))
    assert r.status == CheckLevel.HEALTHY
    assert r.is_healthy
    assert r.critical_checks == ()
    assert r.warning_checks == ()


def test_critical_http_status():
    r = watch_canary((ck("http_status", 500),))
    assert r.status == CheckLevel.CRITICAL
    assert r.critical_checks[0].check.name == "http_status"


def test_critical_console_errors():
    r = watch_canary((ck("console_errors", 6),))
    assert r.status == CheckLevel.CRITICAL


def test_warning_console_errors():
    r = watch_canary((ck("console_errors", 1),))
    assert r.status == CheckLevel.WARNING


def test_warning_lcp_delta():
    r = watch_canary((ck("lcp_seconds", 2.2, 1.6),))
    assert r.status == CheckLevel.WARNING
    assert abs(r.warning_checks[0].check.delta - 0.6) < 1e-9


def test_critical_lcp_absolute():
    r = watch_canary((ck("lcp_seconds", 5.0),))
    assert r.status == CheckLevel.CRITICAL


def test_warning_cls():
    r = watch_canary((ck("cls", 0.2),))
    assert r.status == CheckLevel.WARNING


def test_warning_api_latency_ratio():
    r = watch_canary((ck("api_latency_ms", 300, 120),))
    assert r.status == CheckLevel.WARNING


def test_critical_api_status():
    r = watch_canary((ck("api_status", 503),))
    assert r.status == CheckLevel.CRITICAL


def test_critical_static_asset_errors():
    r = watch_canary((ck("static_asset_errors", 1),))
    assert r.status == CheckLevel.CRITICAL


def test_critical_sse_not_connected():
    r = watch_canary((ck("sse_heartbeat_ms", None),))
    assert r.status == CheckLevel.CRITICAL


def test_warning_sse_heartbeat_ratio():
    r = watch_canary((ck("sse_heartbeat_ms", 300, 100),))
    assert r.status == CheckLevel.WARNING


def test_mixed_critical_dominates_warning():
    r = watch_canary((ck("http_status", 200), ck("cls", 0.2),
                      ck("api_status", 500)))
    assert r.status == CheckLevel.CRITICAL
    assert len(r.critical_checks) == 1
    assert len(r.warning_checks) == 1


# --- evaluate_check / rules --------------------------------------------

def test_unknown_check_is_healthy():
    res = evaluate_check(ck("unknown_check", 1.0), DEFAULT_RULES)
    assert res.level == CheckLevel.HEALTHY
    assert res.rule is None


def test_evaluate_check_returns_matching_rule():
    res = evaluate_check(ck("http_status", 500), DEFAULT_RULES)
    assert res.level == CheckLevel.CRITICAL
    assert res.rule is not None and res.rule.check == "http_status"


def test_custom_rules():
    rule = CanaryRule("latency", CheckLevel.CRITICAL, RuleOp.GT, 100.0)
    r = watch_canary((ck("latency", 150.0),), rules=(rule,))
    assert r.status == CheckLevel.CRITICAL


def test_delta_property_none_when_no_baseline():
    c = ck("x", 5.0)
    assert c.delta is None
    c2 = ck("y", 5.0, 3.0)
    assert c2.delta == pytest.approx(2.0)


def test_default_rules_present():
    names = {r.check for r in DEFAULT_RULES}
    assert {"http_status", "console_errors", "lcp_seconds", "cls",
            "api_latency_ms", "api_status", "static_asset_errors",
            "sse_heartbeat_ms"} <= names


# --- errors ------------------------------------------------------------

def test_bad_check():
    with pytest.raises(CanaryWatchError):
        CanaryCheck("", 1.0)
    with pytest.raises(CanaryWatchError):
        CanaryCheck("x", "high")
    with pytest.raises(CanaryWatchError):
        CanaryCheck("x", 1.0, "high")


def test_bad_rule():
    with pytest.raises(CanaryWatchError):
        CanaryRule("x", "bogus", RuleOp.GT, 1.0)
    with pytest.raises(CanaryWatchError):
        CanaryRule("x", CheckLevel.WARNING, "bogus", 1.0)
    with pytest.raises(CanaryWatchError):
        CanaryRule("x", CheckLevel.WARNING, RuleOp.GT, "high")


def test_bad_watch_input():
    with pytest.raises(CanaryWatchError):
        watch_canary(())
    with pytest.raises(CanaryWatchError):
        watch_canary("nope")
    with pytest.raises(CanaryWatchError):
        watch_canary(("not-a-check",))


def test_report_invalid_status():
    from capri_runtime.canary_watch import CanaryReport, CheckResult
    with pytest.raises(CanaryWatchError):
        CanaryReport("bogus", ())
    with pytest.raises(CanaryWatchError):
        CanaryReport(CheckLevel.HEALTHY, ("not-a-result",))
