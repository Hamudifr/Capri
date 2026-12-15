"""Tests for the requests patterns core (S818)."""

import pytest


def test_pattern_areas_shape():
    from capri_runtime.requests_patterns import PATTERN_AREAS
    assert isinstance(PATTERN_AREAS, dict) and len(PATTERN_AREAS) >= 5


def test_anti_pattern_shape():
    from capri_runtime.requests_patterns import ANTI_PATTERNS
    assert isinstance(ANTI_PATTERNS, dict) and len(ANTI_PATTERNS) >= 4


def test_classify_and_select():
    from capri_runtime.requests_patterns import classify_pattern_area, select_idiom, PATTERN_AREAS, IDIOMS
    area = classify_pattern_area("a sample concern")
    assert area in PATTERN_AREAS
    assert select_idiom(area) in IDIOMS.values()


def test_detect_anti_pattern_fires():
    from capri_runtime.requests_patterns import detect_anti_pattern
    assert detect_anti_pattern("the anti-pattern is absent and guarded") == []


def test_detect_anti_pattern_functional():
    from capri_runtime.requests_patterns import detect_anti_pattern
    cases = {
        "session_not_reused": ("the client builds a session created per request on every call", "the client keeps one session reused across requests"),
        "unclosed_response": ("the code leaves a response not closed after the call", "the code keeps the response closed after use for every call"),
        "unvalidated_ssl": ("the client sets tls verification disabled for the endpoint", "the client keeps tls verification enabled on the endpoint"),
        "missing_timeout": ("the client issues a request sent without a timeout", "the client sets a timeout on the request before sending"),
        "bare_except": ("the handler lets request errors swallowed by a bare except crash", "the handler uses typed request exceptions for every failure"),
        "unbounded_redirect": ("the client follows redirects followed without a bound on the session", "the client sets a redirect bound set on the session"),
    }
    for name, (negative, guarded) in cases.items():
        assert name in detect_anti_pattern(negative), name
        assert name not in detect_anti_pattern(guarded), name


def test_requests_sessions_decision():
    import capri_runtime.requests_patterns as m
    r1 = m.requests_sessions_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.requests_sessions_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_requests_requests_decision():
    import capri_runtime.requests_patterns as m
    r1 = m.requests_requests_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.requests_requests_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_requests_responses_decision():
    import capri_runtime.requests_patterns as m
    r1 = m.requests_responses_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.requests_responses_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_requests_adapters_decision():
    import capri_runtime.requests_patterns as m
    r1 = m.requests_adapters_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.requests_adapters_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_requests_auth_decision():
    import capri_runtime.requests_patterns as m
    r1 = m.requests_auth_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.requests_auth_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_requests_cookies_decision():
    import capri_runtime.requests_patterns as m
    r1 = m.requests_cookies_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.requests_cookies_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_requests_errors_decision():
    import capri_runtime.requests_patterns as m
    r1 = m.requests_errors_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.requests_errors_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_requests_anti_session_not_reused_decision():
    import capri_runtime.requests_patterns as m
    r1 = m.requests_anti_session_not_reused_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.requests_anti_session_not_reused_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_requests_anti_unclosed_response_decision():
    import capri_runtime.requests_patterns as m
    r1 = m.requests_anti_unclosed_response_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.requests_anti_unclosed_response_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_requests_anti_unvalidated_ssl_decision():
    import capri_runtime.requests_patterns as m
    r1 = m.requests_anti_unvalidated_ssl_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.requests_anti_unvalidated_ssl_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_requests_anti_missing_timeout_decision():
    import capri_runtime.requests_patterns as m
    r1 = m.requests_anti_missing_timeout_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.requests_anti_missing_timeout_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_requests_anti_bare_except_decision():
    import capri_runtime.requests_patterns as m
    r1 = m.requests_anti_bare_except_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.requests_anti_bare_except_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_requests_anti_unbounded_redirect_decision():
    import capri_runtime.requests_patterns as m
    r1 = m.requests_anti_unbounded_redirect_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.requests_anti_unbounded_redirect_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_plan_and_format():
    from capri_runtime.requests_patterns import plan_http, format_plan, PATTERN_AREAS
    plan = plan_http("an http client", session="shared", method="post", response="json", adapter="retry", auth="basic", cookie="jar", error="typed")
    assert plan.area in PATTERN_AREAS
    assert isinstance(format_plan(plan), str) and "requests HTTP Plan" in format_plan(plan)
