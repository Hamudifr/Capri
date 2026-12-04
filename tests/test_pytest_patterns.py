"""Tests for the pytest patterns core (S818)."""

import pytest


def test_pattern_areas_shape():
    from capri_runtime.pytest_patterns import PATTERN_AREAS
    assert isinstance(PATTERN_AREAS, dict) and len(PATTERN_AREAS) >= 5


def test_anti_pattern_shape():
    from capri_runtime.pytest_patterns import ANTI_PATTERNS
    assert isinstance(ANTI_PATTERNS, dict) and len(ANTI_PATTERNS) >= 4


def test_classify_and_select():
    from capri_runtime.pytest_patterns import classify_pattern_area, select_idiom, PATTERN_AREAS, IDIOMS
    area = classify_pattern_area("a sample concern")
    assert area in PATTERN_AREAS
    assert select_idiom(area) in IDIOMS.values()


def test_detect_anti_pattern_fires():
    from capri_runtime.pytest_patterns import detect_anti_pattern
    assert detect_anti_pattern("the anti-pattern is absent and guarded") == []


def test_detect_anti_pattern_functional():
    from capri_runtime.pytest_patterns import detect_anti_pattern
    cases = {
        "fixture_scope_misuse": ("the suite uses a fixture scope too wide for a single test", "the suite keeps the fixture scoped to function per test"),
        "fixture_with_side_effects": ("the fixture has side effects on teardown and mutates state", "the fixture is pure setup with no side effects"),
        "module_level_state": ("the suite stores state stored at module level across tests", "the suite keeps test state isolated in fixtures"),
        "broad_except_in_test": ("the test swallows exceptions with a broad except", "the test handles errors with specific exception caught"),
        "missing_assertion": ("the case is a test with no assertion on the output", "the case is a test asserts an outcome on the output"),
        "unused_fixture": ("the suite keeps a fixture defined but unused across modules", "the suite ensures every fixture is requested by the tests"),
    }
    for name, (negative, guarded) in cases.items():
        assert name in detect_anti_pattern(negative), name
        assert name not in detect_anti_pattern(guarded), name


def test_pytest_fixtures_decision():
    import capri_runtime.pytest_patterns as m
    r1 = m.pytest_fixtures_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.pytest_fixtures_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_pytest_parametrization_decision():
    import capri_runtime.pytest_patterns as m
    r1 = m.pytest_parametrization_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.pytest_parametrization_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_pytest_markers_decision():
    import capri_runtime.pytest_patterns as m
    r1 = m.pytest_markers_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.pytest_markers_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_pytest_configuration_decision():
    import capri_runtime.pytest_patterns as m
    r1 = m.pytest_configuration_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.pytest_configuration_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_pytest_plugins_decision():
    import capri_runtime.pytest_patterns as m
    r1 = m.pytest_plugins_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.pytest_plugins_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_pytest_assertions_decision():
    import capri_runtime.pytest_patterns as m
    r1 = m.pytest_assertions_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.pytest_assertions_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_pytest_reporting_decision():
    import capri_runtime.pytest_patterns as m
    r1 = m.pytest_reporting_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.pytest_reporting_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_pytest_anti_fixture_scope_decision():
    import capri_runtime.pytest_patterns as m
    r1 = m.pytest_anti_fixture_scope_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.pytest_anti_fixture_scope_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_pytest_anti_fixture_with_side_effects_decision():
    import capri_runtime.pytest_patterns as m
    r1 = m.pytest_anti_fixture_with_side_effects_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.pytest_anti_fixture_with_side_effects_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_pytest_anti_module_level_state_decision():
    import capri_runtime.pytest_patterns as m
    r1 = m.pytest_anti_module_level_state_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.pytest_anti_module_level_state_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_pytest_anti_broad_except_decision():
    import capri_runtime.pytest_patterns as m
    r1 = m.pytest_anti_broad_except_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.pytest_anti_broad_except_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_pytest_anti_missing_assertion_decision():
    import capri_runtime.pytest_patterns as m
    r1 = m.pytest_anti_missing_assertion_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.pytest_anti_missing_assertion_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_pytest_anti_unused_fixture_decision():
    import capri_runtime.pytest_patterns as m
    r1 = m.pytest_anti_unused_fixture_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.pytest_anti_unused_fixture_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_plan_and_format():
    from capri_runtime.pytest_patterns import plan_testing, format_plan, PATTERN_AREAS
    plan = plan_testing("a test concern", scope="function", param="list", marker="skip", config="ini", plugin="conftest", assert_kind="approx", report="junit")
    assert plan.area in PATTERN_AREAS
    assert isinstance(format_plan(plan), str) and "pytest Testing Plan" in format_plan(plan)
