"""Tests for golang_patterns_patterns."""

import pytest

from capri_runtime import golang_patterns_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_ERRORS, m.AREA_STRUCTURE, m.AREA_CONCURRENCY,
        m.AREA_INTERFACES, m.AREA_TESTING, m.AREA_PERFORMANCE,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_ERRORS", "AREA_STRUCTURE", "AREA_CONCURRENCY",
        "AREA_INTERFACES", "AREA_TESTING", "AREA_PERFORMANCE",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('Error handling returns errors explicitly and wraps them with context.') == m.AREA_ERRORS
    assert m.classify_pattern_area('Idiomatic structure uses named returns and small focused functions for control flow.') == m.AREA_STRUCTURE
    assert m.classify_pattern_area('Concurrency uses goroutines with WaitGroups and context cancellation.') == m.AREA_CONCURRENCY
    assert m.classify_pattern_area('Interfaces define small consumer-specific interfaces for type safety.') == m.AREA_INTERFACES
    assert m.classify_pattern_area('Testing writes table-driven tests for coverage and test helpers.') == m.AREA_TESTING
    assert m.classify_pattern_area('Performance profiles allocations and benchmarks before optimizing.') == m.AREA_PERFORMANCE


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_ERRORS) == m.IDIOMS[m.AREA_ERRORS]
    assert m.select_idiom(m.AREA_STRUCTURE) == m.IDIOMS[m.AREA_STRUCTURE]
    assert m.select_idiom(m.AREA_CONCURRENCY) == m.IDIOMS[m.AREA_CONCURRENCY]
    assert m.select_idiom(m.AREA_INTERFACES) == m.IDIOMS[m.AREA_INTERFACES]
    assert m.select_idiom(m.AREA_TESTING) == m.IDIOMS[m.AREA_TESTING]
    assert m.select_idiom(m.AREA_PERFORMANCE) == m.IDIOMS[m.AREA_PERFORMANCE]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('naked returns used in long functions with unclear control flow', ['naked_returns'])),
        (('panic used for control flow instead of returning errors', ['panic_control_flow'])),
        (('goroutines started without context cancellation or bounds', ['unchecked_goroutine'])),
        (('empty interface used instead of specific typed interfaces', ['empty_interface'])),
        (('error returns ignored without checking', ['missing_error_check'])),
        (('global mutable state used across the application', ['global_state'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == list(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('Go code returns errors explicitly, uses named returns and small functions, goroutines are bounded with context, and tests are table-driven.') == []


def test_review_is_frozen_dataclass():
    review = m.review_golang_patterns_code('Go code returns errors explicitly, uses named returns and small functions, goroutines are bounded with context, and tests are table-driven.')
    assert review.area == m.classify_pattern_area('Go code returns errors explicitly, uses named returns and small functions, goroutines are bounded with context, and tests are table-driven.')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_golang_patterns_code('Go code returns errors explicitly, uses named returns and small functions, goroutines are bounded with context, and tests are table-driven.')
    out = m.format_review(review)
    assert "# Go Patterns Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['naked returns used in long functions with unclear control flow', 'panic used for control flow instead of returning errors', 'goroutines started without context cancellation or bounds', 'empty interface used instead of specific typed interfaces', 'error returns ignored without checking', 'global mutable state used across the application'])
    review = m.review_golang_patterns_code(code)
    assert set(review.anti_patterns) == {'global_state', 'unchecked_goroutine', 'empty_interface', 'panic_control_flow', 'naked_returns', 'missing_error_check'}


def test_golang_patterns_patterns_error_handling_decision():
    import capri_runtime.golang_patterns_patterns as m
    r1 = m.golang_patterns_patterns_error_handling_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.golang_patterns_patterns_error_handling_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_golang_patterns_patterns_idiomatic_structure_decision():
    import capri_runtime.golang_patterns_patterns as m
    r1 = m.golang_patterns_patterns_idiomatic_structure_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.golang_patterns_patterns_idiomatic_structure_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_golang_patterns_patterns_concurrency_decision():
    import capri_runtime.golang_patterns_patterns as m
    r1 = m.golang_patterns_patterns_concurrency_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.golang_patterns_patterns_concurrency_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_golang_patterns_patterns_interfaces_decision():
    import capri_runtime.golang_patterns_patterns as m
    r1 = m.golang_patterns_patterns_interfaces_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.golang_patterns_patterns_interfaces_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_golang_patterns_patterns_testing_decision():
    import capri_runtime.golang_patterns_patterns as m
    r1 = m.golang_patterns_patterns_testing_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.golang_patterns_patterns_testing_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_golang_patterns_patterns_performance_decision():
    import capri_runtime.golang_patterns_patterns as m
    r1 = m.golang_patterns_patterns_performance_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.golang_patterns_patterns_performance_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_golang_patterns_patterns_anti_naked_returns_decision():
    import capri_runtime.golang_patterns_patterns as m
    r1 = m.golang_patterns_patterns_anti_naked_returns_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.golang_patterns_patterns_anti_naked_returns_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_golang_patterns_patterns_anti_panic_control_flow_decision():
    import capri_runtime.golang_patterns_patterns as m
    r1 = m.golang_patterns_patterns_anti_panic_control_flow_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.golang_patterns_patterns_anti_panic_control_flow_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_golang_patterns_patterns_anti_unchecked_goroutine_decision():
    import capri_runtime.golang_patterns_patterns as m
    r1 = m.golang_patterns_patterns_anti_unchecked_goroutine_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.golang_patterns_patterns_anti_unchecked_goroutine_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_golang_patterns_patterns_anti_empty_interface_decision():
    import capri_runtime.golang_patterns_patterns as m
    r1 = m.golang_patterns_patterns_anti_empty_interface_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.golang_patterns_patterns_anti_empty_interface_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_golang_patterns_patterns_anti_missing_error_check_decision():
    import capri_runtime.golang_patterns_patterns as m
    r1 = m.golang_patterns_patterns_anti_missing_error_check_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.golang_patterns_patterns_anti_missing_error_check_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_golang_patterns_patterns_anti_global_state_decision():
    import capri_runtime.golang_patterns_patterns as m
    r1 = m.golang_patterns_patterns_anti_global_state_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.golang_patterns_patterns_anti_global_state_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
