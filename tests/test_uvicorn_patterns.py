"""Tests for the uvicorn patterns core (S820)."""

import pytest


def test_pattern_areas_shape():
    from capri_runtime.uvicorn_patterns import PATTERN_AREAS
    assert isinstance(PATTERN_AREAS, dict) and len(PATTERN_AREAS) >= 5


def test_anti_pattern_shape():
    from capri_runtime.uvicorn_patterns import ANTI_PATTERNS
    assert isinstance(ANTI_PATTERNS, dict) and len(ANTI_PATTERNS) >= 4


def test_classify_and_select():
    from capri_runtime.uvicorn_patterns import classify_pattern_area, select_idiom, PATTERN_AREAS, IDIOMS
    area = classify_pattern_area("a sample concern")
    assert area in PATTERN_AREAS
    assert select_idiom(area) in IDIOMS.values()


def test_detect_anti_pattern_fires():
    from capri_runtime.uvicorn_patterns import detect_anti_pattern
    assert detect_anti_pattern("the anti-pattern is absent and guarded") == []


def test_detect_anti_pattern_functional():
    from capri_runtime.uvicorn_patterns import detect_anti_pattern
    cases = {
        "blocking_in_async": ("the handler makes a blocking call in async request handling on the socket", "the handler uses an await used in async handling on the socket"),
        "missing_lifespan": ("the app is deployed app served without a lifespan handler in production", "the app ships with a lifespan handler present for startup"),
        "unbounded_workers": ("the config sets worker processes sized without a bound for the app", "the config sets workers bounded to a count for the app"),
        "no_timeout": ("the server runs serving without a timeout on the app", "the server sets a timeout set on requests for the app"),
        "unvalidated_config": ("the server loads server configuration accepted without validation from the file", "the server loads a config validated on load from the file"),
        "middleware_order": ("the app has middleware ordered incorrectly across the stack", "the app keeps middleware ordered correctly across the stack"),
    }
    for name, (negative, guarded) in cases.items():
        assert name in detect_anti_pattern(negative), name
        assert name not in detect_anti_pattern(guarded), name


def test_uvicorn_config_decision():
    import capri_runtime.uvicorn_patterns as m
    r1 = m.uvicorn_config_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.uvicorn_config_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_uvicorn_lifecycle_decision():
    import capri_runtime.uvicorn_patterns as m
    r1 = m.uvicorn_lifecycle_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.uvicorn_lifecycle_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_uvicorn_protocols_decision():
    import capri_runtime.uvicorn_patterns as m
    r1 = m.uvicorn_protocols_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.uvicorn_protocols_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_uvicorn_middleware_decision():
    import capri_runtime.uvicorn_patterns as m
    r1 = m.uvicorn_middleware_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.uvicorn_middleware_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_uvicorn_lifespan_decision():
    import capri_runtime.uvicorn_patterns as m
    r1 = m.uvicorn_lifespan_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.uvicorn_lifespan_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_uvicorn_loops_decision():
    import capri_runtime.uvicorn_patterns as m
    r1 = m.uvicorn_loops_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.uvicorn_loops_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_uvicorn_workers_decision():
    import capri_runtime.uvicorn_patterns as m
    r1 = m.uvicorn_workers_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.uvicorn_workers_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_uvicorn_anti_blocking_in_async_decision():
    import capri_runtime.uvicorn_patterns as m
    r1 = m.uvicorn_anti_blocking_in_async_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.uvicorn_anti_blocking_in_async_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_uvicorn_anti_missing_lifespan_decision():
    import capri_runtime.uvicorn_patterns as m
    r1 = m.uvicorn_anti_missing_lifespan_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.uvicorn_anti_missing_lifespan_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_uvicorn_anti_unbounded_workers_decision():
    import capri_runtime.uvicorn_patterns as m
    r1 = m.uvicorn_anti_unbounded_workers_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.uvicorn_anti_unbounded_workers_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_uvicorn_anti_no_timeout_decision():
    import capri_runtime.uvicorn_patterns as m
    r1 = m.uvicorn_anti_no_timeout_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.uvicorn_anti_no_timeout_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_uvicorn_anti_unvalidated_config_decision():
    import capri_runtime.uvicorn_patterns as m
    r1 = m.uvicorn_anti_unvalidated_config_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.uvicorn_anti_unvalidated_config_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_uvicorn_anti_middleware_order_decision():
    import capri_runtime.uvicorn_patterns as m
    r1 = m.uvicorn_anti_middleware_order_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.uvicorn_anti_middleware_order_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_plan_and_format():
    from capri_runtime.uvicorn_patterns import plan_server, format_plan, PATTERN_AREAS
    plan = plan_server("a server concern", config="explicit", lifecycle="serve", protocol="http", middleware="ordered", lifespan="on", loop="auto", worker="bounded")
    assert plan.area in PATTERN_AREAS
    assert isinstance(format_plan(plan), str) and "uvicorn Server Plan" in format_plan(plan)
