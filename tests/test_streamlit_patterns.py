"""Tests for the streamlit patterns core (S816)."""

import pytest


def test_pattern_areas_shape():
    from capri_runtime.streamlit_patterns import PATTERN_AREAS
    assert isinstance(PATTERN_AREAS, dict) and len(PATTERN_AREAS) >= 5


def test_anti_pattern_shape():
    from capri_runtime.streamlit_patterns import ANTI_PATTERNS
    assert isinstance(ANTI_PATTERNS, dict) and len(ANTI_PATTERNS) >= 4


def test_classify_and_select():
    from capri_runtime.streamlit_patterns import classify_pattern_area, select_idiom, PATTERN_AREAS, IDIOMS
    area = classify_pattern_area("a sample concern")
    assert area in PATTERN_AREAS
    assert select_idiom(area) in IDIOMS.values()


def test_detect_anti_pattern_fires():
    from capri_runtime.streamlit_patterns import detect_anti_pattern
    assert detect_anti_pattern("the anti-pattern is absent and guarded") == []


def test_detect_anti_pattern_functional():
    from capri_runtime.streamlit_patterns import detect_anti_pattern
    cases = {
        "state_in_global": ("the app stores mutable state in globals across reruns", "the app keeps state in session_state across reruns"),
        "cache_without_invalidation": ("the app adds a cache without invalidation and serves stale data", "the app adds a cache with a ttl for refresh"),
        "blocking_in_fragment": ("the fragment runs a blocking call in a fragment loop", "the fragment uses async so it never blocks"),
        "untyped_widget": ("the app creates a widget without a type or key", "the app creates a widget keyed by an id"),
        "untested_app": ("the app ships untested app with no coverage", "the app ships with apptest present for coverage"),
        "unbounded_rerun": ("the script reruns in a loop without a stop condition", "the script keeps the rerun bounded by a condition"),
    }
    for name, (negative, guarded) in cases.items():
        assert name in detect_anti_pattern(negative), name
        assert name not in detect_anti_pattern(guarded), name


def test_streamlit_rerun_model_decision():
    import capri_runtime.streamlit_patterns as m
    r1 = m.streamlit_rerun_model_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.streamlit_rerun_model_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_streamlit_state_decision():
    import capri_runtime.streamlit_patterns as m
    r1 = m.streamlit_state_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.streamlit_state_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_streamlit_caching_decision():
    import capri_runtime.streamlit_patterns as m
    r1 = m.streamlit_caching_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.streamlit_caching_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_streamlit_components_decision():
    import capri_runtime.streamlit_patterns as m
    r1 = m.streamlit_components_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.streamlit_components_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_streamlit_theming_decision():
    import capri_runtime.streamlit_patterns as m
    r1 = m.streamlit_theming_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.streamlit_theming_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_streamlit_sign_in_decision():
    import capri_runtime.streamlit_patterns as m
    r1 = m.streamlit_sign_in_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.streamlit_sign_in_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_streamlit_app_testing_decision():
    import capri_runtime.streamlit_patterns as m
    r1 = m.streamlit_app_testing_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.streamlit_app_testing_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_streamlit_anti_state_in_global_decision():
    import capri_runtime.streamlit_patterns as m
    r1 = m.streamlit_anti_state_in_global_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.streamlit_anti_state_in_global_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_streamlit_anti_cache_without_invalidation_decision():
    import capri_runtime.streamlit_patterns as m
    r1 = m.streamlit_anti_cache_without_invalidation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.streamlit_anti_cache_without_invalidation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_streamlit_anti_blocking_in_fragment_decision():
    import capri_runtime.streamlit_patterns as m
    r1 = m.streamlit_anti_blocking_in_fragment_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.streamlit_anti_blocking_in_fragment_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_streamlit_anti_untyped_widget_decision():
    import capri_runtime.streamlit_patterns as m
    r1 = m.streamlit_anti_untyped_widget_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.streamlit_anti_untyped_widget_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_streamlit_anti_untested_app_decision():
    import capri_runtime.streamlit_patterns as m
    r1 = m.streamlit_anti_untested_app_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.streamlit_anti_untested_app_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_streamlit_anti_unbounded_rerun_decision():
    import capri_runtime.streamlit_patterns as m
    r1 = m.streamlit_anti_unbounded_rerun_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.streamlit_anti_unbounded_rerun_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_plan_and_format():
    from capri_runtime.streamlit_patterns import plan_app, format_plan, PATTERN_AREAS
    plan = plan_app("a dashboard app", rerun="fragment", state="session", cache="data", component="chart", theme="brand", auth="login", test="widget")
    assert plan.area in PATTERN_AREAS
    assert isinstance(format_plan(plan), str) and "Streamlit App Plan" in format_plan(plan)
