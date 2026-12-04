"""Tests for typescript_patterns_patterns."""

import pytest

from capri_runtime import typescript_patterns_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_STRICT, m.AREA_NARROWING, m.AREA_TYPES,
        m.AREA_ASYNC, m.AREA_ERRORS, m.AREA_PERFORMANCE,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_STRICT", "AREA_NARROWING", "AREA_TYPES",
        "AREA_ASYNC", "AREA_ERRORS", "AREA_PERFORMANCE",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('Strict mode keeps the strict compiler baseline with no implicit any.') == m.AREA_STRICT
    assert m.classify_pattern_area('Narrowing safety validates at the boundary and narrows with unknown and type predicates.') == m.AREA_NARROWING
    assert m.classify_pattern_area('Type design uses interfaces, discriminated unions, brands, and generics.') == m.AREA_TYPES
    assert m.classify_pattern_area('Async patterns fan out with Promise.allSettled and bound concurrency.') == m.AREA_ASYNC
    assert m.classify_pattern_area('Error handling fails at the boundary and preserves error context with Result types.') == m.AREA_ERRORS
    assert m.classify_pattern_area('Type performance memoizes idempotent work and asserts types at the type level.') == m.AREA_PERFORMANCE


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_STRICT) == m.IDIOMS[m.AREA_STRICT]
    assert m.select_idiom(m.AREA_NARROWING) == m.IDIOMS[m.AREA_NARROWING]
    assert m.select_idiom(m.AREA_TYPES) == m.IDIOMS[m.AREA_TYPES]
    assert m.select_idiom(m.AREA_ASYNC) == m.IDIOMS[m.AREA_ASYNC]
    assert m.select_idiom(m.AREA_ERRORS) == m.IDIOMS[m.AREA_ERRORS]
    assert m.select_idiom(m.AREA_PERFORMANCE) == m.IDIOMS[m.AREA_PERFORMANCE]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('any used as a speed hack to silence the compiler', ['any_speed'])),
        (('cast that bypasses a validation check that was never performed', ['lying_cast'])),
        (('async fan-out with no concurrency bound', ['unbounded_concurrency'])),
        (('catch block that silently swallows the error', ['silent_catch'])),
        (('single interface modeling several unrelated shapes', ['god_type'])),
        (('option object where every field is optional', ['all_optional'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == list(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('Keep strict mode as the baseline and treat any as a bug not a tool; Validate at the boundary and narrow with unknown plus type predicates; Design types with discriminated unions and generics that model caller dependencies; Fan out with Promise.allSettled and bound concurrency with limits; Fail at the boundary and preserve error context with Result types; Memoize idempotent work and assert types at the type level') == []


def test_review_is_frozen_dataclass():
    review = m.review_typescript_patterns_code('Keep strict mode as the baseline and treat any as a bug not a tool; Validate at the boundary and narrow with unknown plus type predicates; Design types with discriminated unions and generics that model caller dependencies; Fan out with Promise.allSettled and bound concurrency with limits; Fail at the boundary and preserve error context with Result types; Memoize idempotent work and assert types at the type level')
    assert review.area == m.classify_pattern_area('Keep strict mode as the baseline and treat any as a bug not a tool; Validate at the boundary and narrow with unknown plus type predicates; Design types with discriminated unions and generics that model caller dependencies; Fan out with Promise.allSettled and bound concurrency with limits; Fail at the boundary and preserve error context with Result types; Memoize idempotent work and assert types at the type level')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_typescript_patterns_code('Keep strict mode as the baseline and treat any as a bug not a tool; Validate at the boundary and narrow with unknown plus type predicates; Design types with discriminated unions and generics that model caller dependencies; Fan out with Promise.allSettled and bound concurrency with limits; Fail at the boundary and preserve error context with Result types; Memoize idempotent work and assert types at the type level')
    out = m.format_review(review)
    assert "# TypeScript Patterns Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['any used as a speed hack to silence the compiler', 'cast that bypasses a validation check that was never performed', 'async fan-out with no concurrency bound', 'catch block that silently swallows the error', 'single interface modeling several unrelated shapes', 'option object where every field is optional'])
    review = m.review_typescript_patterns_code(code)
    assert set(review.anti_patterns) == {'all_optional', 'lying_cast', 'god_type', 'any_speed', 'unbounded_concurrency', 'silent_catch'}


def test_typescript_patterns_patterns_strict_mode_decision():
    import capri_runtime.typescript_patterns_patterns as m
    r1 = m.typescript_patterns_patterns_strict_mode_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.typescript_patterns_patterns_strict_mode_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_typescript_patterns_patterns_narrowing_safety_decision():
    import capri_runtime.typescript_patterns_patterns as m
    r1 = m.typescript_patterns_patterns_narrowing_safety_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.typescript_patterns_patterns_narrowing_safety_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_typescript_patterns_patterns_type_design_decision():
    import capri_runtime.typescript_patterns_patterns as m
    r1 = m.typescript_patterns_patterns_type_design_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.typescript_patterns_patterns_type_design_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_typescript_patterns_patterns_async_patterns_decision():
    import capri_runtime.typescript_patterns_patterns as m
    r1 = m.typescript_patterns_patterns_async_patterns_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.typescript_patterns_patterns_async_patterns_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_typescript_patterns_patterns_error_handling_decision():
    import capri_runtime.typescript_patterns_patterns as m
    r1 = m.typescript_patterns_patterns_error_handling_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.typescript_patterns_patterns_error_handling_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_typescript_patterns_patterns_type_performance_decision():
    import capri_runtime.typescript_patterns_patterns as m
    r1 = m.typescript_patterns_patterns_type_performance_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.typescript_patterns_patterns_type_performance_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_typescript_patterns_patterns_anti_any_speed_decision():
    import capri_runtime.typescript_patterns_patterns as m
    r1 = m.typescript_patterns_patterns_anti_any_speed_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.typescript_patterns_patterns_anti_any_speed_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_typescript_patterns_patterns_anti_lying_cast_decision():
    import capri_runtime.typescript_patterns_patterns as m
    r1 = m.typescript_patterns_patterns_anti_lying_cast_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.typescript_patterns_patterns_anti_lying_cast_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_typescript_patterns_patterns_anti_unbounded_concurrency_decision():
    import capri_runtime.typescript_patterns_patterns as m
    r1 = m.typescript_patterns_patterns_anti_unbounded_concurrency_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.typescript_patterns_patterns_anti_unbounded_concurrency_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_typescript_patterns_patterns_anti_silent_catch_decision():
    import capri_runtime.typescript_patterns_patterns as m
    r1 = m.typescript_patterns_patterns_anti_silent_catch_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.typescript_patterns_patterns_anti_silent_catch_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_typescript_patterns_patterns_anti_god_type_decision():
    import capri_runtime.typescript_patterns_patterns as m
    r1 = m.typescript_patterns_patterns_anti_god_type_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.typescript_patterns_patterns_anti_god_type_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_typescript_patterns_patterns_anti_all_optional_decision():
    import capri_runtime.typescript_patterns_patterns as m
    r1 = m.typescript_patterns_patterns_anti_all_optional_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.typescript_patterns_patterns_anti_all_optional_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
