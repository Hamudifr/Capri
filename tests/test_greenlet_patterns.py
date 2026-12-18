"""Tests for the greenlet patterns core (S820)."""

import pytest


def test_pattern_areas_shape():
    from capri_runtime.greenlet_patterns import PATTERN_AREAS
    assert isinstance(PATTERN_AREAS, dict) and len(PATTERN_AREAS) >= 5


def test_anti_pattern_shape():
    from capri_runtime.greenlet_patterns import ANTI_PATTERNS
    assert isinstance(ANTI_PATTERNS, dict) and len(ANTI_PATTERNS) >= 4


def test_classify_and_select():
    from capri_runtime.greenlet_patterns import classify_pattern_area, select_idiom, PATTERN_AREAS, IDIOMS
    area = classify_pattern_area("a sample concern")
    assert area in PATTERN_AREAS
    assert select_idiom(area) in IDIOMS.values()


def test_detect_anti_pattern_fires():
    from capri_runtime.greenlet_patterns import detect_anti_pattern
    assert detect_anti_pattern("the anti-pattern is absent and guarded") == []


def test_detect_anti_pattern_functional():
    from capri_runtime.greenlet_patterns import detect_anti_pattern
    cases = {
        "unswitched_blocking": ("the routine runs a greenlet blocking without switching on io", "the routine ensures the greenlet switches to the hub before blocking on io"),
        "greenlet_leak": ("the pool keeps a greenlet retained beyond its use across calls", "the pool drops the greenlet released after use for each call"),
        "reentrant_switch": ("the code issues a reentrant switch on the active greenlet", "the code performs a switch to a suspended greenlet safely"),
        "missing_hub": ("the coroutine performs switches without a hub return to the root", "the coroutine ensures switches return to the hub after each step"),
        "swallowed_error": ("the routine allows errors in a greenlet swallowed by a broad handler", "the routine ensures errors propagated in greenlet to the hub"),
        "unbalanced_switch": ("the code makes a switch not paired with a return on the stack", "the code keeps a switch paired with a return on the stack"),
    }
    for name, (negative, guarded) in cases.items():
        assert name in detect_anti_pattern(negative), name
        assert name not in detect_anti_pattern(guarded), name


def test_greenlet_creation_decision():
    import capri_runtime.greenlet_patterns as m
    r1 = m.greenlet_creation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.greenlet_creation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_greenlet_switching_decision():
    import capri_runtime.greenlet_patterns as m
    r1 = m.greenlet_switching_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.greenlet_switching_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_greenlet_scheduling_decision():
    import capri_runtime.greenlet_patterns as m
    r1 = m.greenlet_scheduling_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.greenlet_scheduling_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_greenlet_thread_locals_decision():
    import capri_runtime.greenlet_patterns as m
    r1 = m.greenlet_thread_locals_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.greenlet_thread_locals_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_greenlet_errors_decision():
    import capri_runtime.greenlet_patterns as m
    r1 = m.greenlet_errors_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.greenlet_errors_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_greenlet_hub_decision():
    import capri_runtime.greenlet_patterns as m
    r1 = m.greenlet_hub_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.greenlet_hub_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_greenlet_composition_decision():
    import capri_runtime.greenlet_patterns as m
    r1 = m.greenlet_composition_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.greenlet_composition_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_greenlet_anti_unswitched_blocking_decision():
    import capri_runtime.greenlet_patterns as m
    r1 = m.greenlet_anti_unswitched_blocking_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.greenlet_anti_unswitched_blocking_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_greenlet_anti_greenlet_leak_decision():
    import capri_runtime.greenlet_patterns as m
    r1 = m.greenlet_anti_greenlet_leak_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.greenlet_anti_greenlet_leak_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_greenlet_anti_reentrant_switch_decision():
    import capri_runtime.greenlet_patterns as m
    r1 = m.greenlet_anti_reentrant_switch_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.greenlet_anti_reentrant_switch_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_greenlet_anti_missing_hub_decision():
    import capri_runtime.greenlet_patterns as m
    r1 = m.greenlet_anti_missing_hub_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.greenlet_anti_missing_hub_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_greenlet_anti_swallowed_error_decision():
    import capri_runtime.greenlet_patterns as m
    r1 = m.greenlet_anti_swallowed_error_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.greenlet_anti_swallowed_error_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_greenlet_anti_unbalanced_switch_decision():
    import capri_runtime.greenlet_patterns as m
    r1 = m.greenlet_anti_unbalanced_switch_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.greenlet_anti_unbalanced_switch_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_plan_and_format():
    from capri_runtime.greenlet_patterns import plan_coroutines, format_plan, PATTERN_AREAS
    plan = plan_coroutines("a coroutines concern", creation="explicit", switch="to_hub", schedule="cooperative", threadlocal="greenlet_local", error="propagate", hub="root", composition="pipeline")
    assert plan.area in PATTERN_AREAS
    assert isinstance(format_plan(plan), str) and "greenlet Coroutines Plan" in format_plan(plan)
