"""Tests for the urllib3 patterns core (S819)."""

import pytest


def test_pattern_areas_shape():
    from capri_runtime.urllib3_patterns import PATTERN_AREAS
    assert isinstance(PATTERN_AREAS, dict) and len(PATTERN_AREAS) >= 5


def test_anti_pattern_shape():
    from capri_runtime.urllib3_patterns import ANTI_PATTERNS
    assert isinstance(ANTI_PATTERNS, dict) and len(ANTI_PATTERNS) >= 4


def test_classify_and_select():
    from capri_runtime.urllib3_patterns import classify_pattern_area, select_idiom, PATTERN_AREAS, IDIOMS
    area = classify_pattern_area("a sample concern")
    assert area in PATTERN_AREAS
    assert select_idiom(area) in IDIOMS.values()


def test_detect_anti_pattern_fires():
    from capri_runtime.urllib3_patterns import detect_anti_pattern
    assert detect_anti_pattern("the anti-pattern is absent and guarded") == []


def test_detect_anti_pattern_functional():
    from capri_runtime.urllib3_patterns import detect_anti_pattern
    cases = {
        "connection_leak": ("the code leaves a connection not returned to its pool after the call", "the code ensures the connection returned to the pool promptly"),
        "pool_exhaustion": ("the app configures a pool sized below the demand for traffic", "the app sizes a pool sized to the demand for traffic"),
        "unbounded_retry": ("the client retries with retries retried without a bound on failure", "the client sets a retry bounded with a limit"),
        "ssl_verification_off": ("the transport leaves tls certificate verification disabled on the socket", "the transport keeps tls verification enabled on the socket"),
        "missing_timeout": ("the code issues a request sent without a timeout to the host", "the code sets a timeout on the request before sending"),
        "header_injection": ("the client passes untrusted input placed into headers on the request", "the client ensures the headers validated before sending"),
    }
    for name, (negative, guarded) in cases.items():
        assert name in detect_anti_pattern(negative), name
        assert name not in detect_anti_pattern(guarded), name


def test_urllib3_connections_decision():
    import capri_runtime.urllib3_patterns as m
    r1 = m.urllib3_connections_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.urllib3_connections_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_urllib3_pools_decision():
    import capri_runtime.urllib3_patterns as m
    r1 = m.urllib3_pools_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.urllib3_pools_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_urllib3_pool_manager_decision():
    import capri_runtime.urllib3_patterns as m
    r1 = m.urllib3_pool_manager_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.urllib3_pool_manager_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_urllib3_requests_decision():
    import capri_runtime.urllib3_patterns as m
    r1 = m.urllib3_requests_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.urllib3_requests_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_urllib3_responses_decision():
    import capri_runtime.urllib3_patterns as m
    r1 = m.urllib3_responses_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.urllib3_responses_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_urllib3_ssl_decision():
    import capri_runtime.urllib3_patterns as m
    r1 = m.urllib3_ssl_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.urllib3_ssl_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_urllib3_retries_decision():
    import capri_runtime.urllib3_patterns as m
    r1 = m.urllib3_retries_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.urllib3_retries_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_urllib3_anti_connection_leak_decision():
    import capri_runtime.urllib3_patterns as m
    r1 = m.urllib3_anti_connection_leak_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.urllib3_anti_connection_leak_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_urllib3_anti_pool_exhaustion_decision():
    import capri_runtime.urllib3_patterns as m
    r1 = m.urllib3_anti_pool_exhaustion_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.urllib3_anti_pool_exhaustion_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_urllib3_anti_unbounded_retry_decision():
    import capri_runtime.urllib3_patterns as m
    r1 = m.urllib3_anti_unbounded_retry_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.urllib3_anti_unbounded_retry_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_urllib3_anti_ssl_verification_off_decision():
    import capri_runtime.urllib3_patterns as m
    r1 = m.urllib3_anti_ssl_verification_off_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.urllib3_anti_ssl_verification_off_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_urllib3_anti_missing_timeout_decision():
    import capri_runtime.urllib3_patterns as m
    r1 = m.urllib3_anti_missing_timeout_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.urllib3_anti_missing_timeout_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_urllib3_anti_header_injection_decision():
    import capri_runtime.urllib3_patterns as m
    r1 = m.urllib3_anti_header_injection_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.urllib3_anti_header_injection_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_plan_and_format():
    from capri_runtime.urllib3_patterns import plan_transport, format_plan, PATTERN_AREAS
    plan = plan_transport("a transport concern", connection="pooled", pool="sized", manager="pool", request="get", response="read", ssl="verified", retry="bounded")
    assert plan.area in PATTERN_AREAS
    assert isinstance(format_plan(plan), str) and "urllib3 Transport Plan" in format_plan(plan)
