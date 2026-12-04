"""Tests for the httpx patterns core (S819)."""

import pytest


def test_pattern_areas_shape():
    from capri_runtime.httpx_patterns import PATTERN_AREAS
    assert isinstance(PATTERN_AREAS, dict) and len(PATTERN_AREAS) >= 5


def test_anti_pattern_shape():
    from capri_runtime.httpx_patterns import ANTI_PATTERNS
    assert isinstance(ANTI_PATTERNS, dict) and len(ANTI_PATTERNS) >= 4


def test_classify_and_select():
    from capri_runtime.httpx_patterns import classify_pattern_area, select_idiom, PATTERN_AREAS, IDIOMS
    area = classify_pattern_area("a sample concern")
    assert area in PATTERN_AREAS
    assert select_idiom(area) in IDIOMS.values()


def test_detect_anti_pattern_fires():
    from capri_runtime.httpx_patterns import detect_anti_pattern
    assert detect_anti_pattern("the anti-pattern is absent and guarded") == []


def test_detect_anti_pattern_functional():
    from capri_runtime.httpx_patterns import detect_anti_pattern
    cases = {
        "client_not_reused": ("the app builds a client created per request on every call", "the app keeps one client reused across requests"),
        "unclosed_response": ("the code leaves a response not closed after the call", "the code keeps the response closed after use for every call"),
        "missing_timeout": ("the app issues a request sent without a timeout to the server", "the app sets a timeout on the request before sending"),
        "no_limits": ("the app ships a client configured without concurrency limits by default", "the app keeps the client configured with limits for concurrency"),
        "unvalidated_ssl": ("the client sets tls verification disabled for the endpoint", "the client keeps tls verification enabled on the endpoint"),
        "blocking_in_async": ("the coroutine makes a blocking call in async code on the socket", "the coroutine uses a non-blocking call used on the socket"),
    }
    for name, (negative, guarded) in cases.items():
        assert name in detect_anti_pattern(negative), name
        assert name not in detect_anti_pattern(guarded), name


def test_httpx_client_decision():
    import capri_runtime.httpx_patterns as m
    r1 = m.httpx_client_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.httpx_client_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_httpx_transports_decision():
    import capri_runtime.httpx_patterns as m
    r1 = m.httpx_transports_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.httpx_transports_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_httpx_requests_decision():
    import capri_runtime.httpx_patterns as m
    r1 = m.httpx_requests_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.httpx_requests_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_httpx_responses_decision():
    import capri_runtime.httpx_patterns as m
    r1 = m.httpx_responses_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.httpx_responses_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_httpx_auth_decision():
    import capri_runtime.httpx_patterns as m
    r1 = m.httpx_auth_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.httpx_auth_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_httpx_content_decision():
    import capri_runtime.httpx_patterns as m
    r1 = m.httpx_content_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.httpx_content_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_httpx_config_decision():
    import capri_runtime.httpx_patterns as m
    r1 = m.httpx_config_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.httpx_config_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_httpx_anti_client_not_reused_decision():
    import capri_runtime.httpx_patterns as m
    r1 = m.httpx_anti_client_not_reused_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.httpx_anti_client_not_reused_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_httpx_anti_unclosed_response_decision():
    import capri_runtime.httpx_patterns as m
    r1 = m.httpx_anti_unclosed_response_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.httpx_anti_unclosed_response_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_httpx_anti_missing_timeout_decision():
    import capri_runtime.httpx_patterns as m
    r1 = m.httpx_anti_missing_timeout_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.httpx_anti_missing_timeout_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_httpx_anti_no_limits_decision():
    import capri_runtime.httpx_patterns as m
    r1 = m.httpx_anti_no_limits_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.httpx_anti_no_limits_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_httpx_anti_unvalidated_ssl_decision():
    import capri_runtime.httpx_patterns as m
    r1 = m.httpx_anti_unvalidated_ssl_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.httpx_anti_unvalidated_ssl_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_httpx_anti_blocking_in_async_decision():
    import capri_runtime.httpx_patterns as m
    r1 = m.httpx_anti_blocking_in_async_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.httpx_anti_blocking_in_async_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_plan_and_format():
    from capri_runtime.httpx_patterns import plan_client, format_plan, PATTERN_AREAS
    plan = plan_client("a client concern", client="async", transport="http2", request="post", response="json", auth="bearer", content="multipart", config="limits")
    assert plan.area in PATTERN_AREAS
    assert isinstance(format_plan(plan), str) and "httpx Client Plan" in format_plan(plan)
