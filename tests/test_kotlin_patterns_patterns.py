"""Tests for kotlin_patterns_patterns."""

import pytest

from capri_runtime import kotlin_patterns_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_COROUTINES, m.AREA_NULL_SAFETY, m.AREA_DSL,
        m.AREA_COLLECTIONS, m.AREA_PROPERTIES, m.AREA_FUNCTIONAL,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_COROUTINES", "AREA_NULL_SAFETY", "AREA_DSL",
        "AREA_COLLECTIONS", "AREA_PROPERTIES", "AREA_FUNCTIONAL",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('Coroutines use suspend functions with structured concurrency and flow.') == m.AREA_COROUTINES
    assert m.classify_pattern_area('Null safety applies safe calls and elvis operator for nullable types.') == m.AREA_NULL_SAFETY
    assert m.classify_pattern_area('DSL builders build type-safe DSLs with receiver lambdas and builder patterns.') == m.AREA_DSL
    assert m.classify_pattern_area('Collections use sequence for lazy functional operations.') == m.AREA_COLLECTIONS
    assert m.classify_pattern_area('Properties use lazy and delegated properties for efficient initialization.') == m.AREA_PROPERTIES
    assert m.classify_pattern_area('Functional style prefers immutable data and higher-order functions.') == m.AREA_FUNCTIONAL


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_COROUTINES) == m.IDIOMS[m.AREA_COROUTINES]
    assert m.select_idiom(m.AREA_NULL_SAFETY) == m.IDIOMS[m.AREA_NULL_SAFETY]
    assert m.select_idiom(m.AREA_DSL) == m.IDIOMS[m.AREA_DSL]
    assert m.select_idiom(m.AREA_COLLECTIONS) == m.IDIOMS[m.AREA_COLLECTIONS]
    assert m.select_idiom(m.AREA_PROPERTIES) == m.IDIOMS[m.AREA_PROPERTIES]
    assert m.select_idiom(m.AREA_FUNCTIONAL) == m.IDIOMS[m.AREA_FUNCTIONAL]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('scope functions nested deeply making code hard to read', ['nested_scope_functions'])),
        (('nullable types force-unwrapped with !! operator', ['force_unwrapping'])),
        (('blocking calls used inside suspend functions', ['blocking_in_suspend'])),
        (('mutable collections used in functional transformation chains', ['mutable_collections'])),
        (('lazy initialization implemented manually instead of lazy delegate', ['manual_lazy'])),
        (('coroutine cancellation ignored in suspend functions', ['ignoring_cancellation'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == list(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('Kotlin uses suspend functions for coroutines, safe calls for null safety, receiver lambdas for DSLs, sequence for collections, lazy delegates for properties, and immutable data for functional style.') == []


def test_review_is_frozen_dataclass():
    review = m.review_kotlin_patterns_code('Kotlin uses suspend functions for coroutines, safe calls for null safety, receiver lambdas for DSLs, sequence for collections, lazy delegates for properties, and immutable data for functional style.')
    assert review.area == m.classify_pattern_area('Kotlin uses suspend functions for coroutines, safe calls for null safety, receiver lambdas for DSLs, sequence for collections, lazy delegates for properties, and immutable data for functional style.')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_kotlin_patterns_code('Kotlin uses suspend functions for coroutines, safe calls for null safety, receiver lambdas for DSLs, sequence for collections, lazy delegates for properties, and immutable data for functional style.')
    out = m.format_review(review)
    assert "# Kotlin Patterns Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['scope functions nested deeply making code hard to read', 'nullable types force-unwrapped with !! operator', 'blocking calls used inside suspend functions', 'mutable collections used in functional transformation chains', 'lazy initialization implemented manually instead of lazy delegate', 'coroutine cancellation ignored in suspend functions'])
    review = m.review_kotlin_patterns_code(code)
    assert set(review.anti_patterns) == {'blocking_in_suspend', 'ignoring_cancellation', 'mutable_collections', 'nested_scope_functions', 'manual_lazy', 'force_unwrapping'}


def test_kotlin_patterns_patterns_coroutines_decision():
    import capri_runtime.kotlin_patterns_patterns as m
    r1 = m.kotlin_patterns_patterns_coroutines_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.kotlin_patterns_patterns_coroutines_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_kotlin_patterns_patterns_null_safety_decision():
    import capri_runtime.kotlin_patterns_patterns as m
    r1 = m.kotlin_patterns_patterns_null_safety_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.kotlin_patterns_patterns_null_safety_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_kotlin_patterns_patterns_dsl_builders_decision():
    import capri_runtime.kotlin_patterns_patterns as m
    r1 = m.kotlin_patterns_patterns_dsl_builders_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.kotlin_patterns_patterns_dsl_builders_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_kotlin_patterns_patterns_collections_decision():
    import capri_runtime.kotlin_patterns_patterns as m
    r1 = m.kotlin_patterns_patterns_collections_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.kotlin_patterns_patterns_collections_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_kotlin_patterns_patterns_properties_decision():
    import capri_runtime.kotlin_patterns_patterns as m
    r1 = m.kotlin_patterns_patterns_properties_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.kotlin_patterns_patterns_properties_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_kotlin_patterns_patterns_functional_style_decision():
    import capri_runtime.kotlin_patterns_patterns as m
    r1 = m.kotlin_patterns_patterns_functional_style_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.kotlin_patterns_patterns_functional_style_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_kotlin_patterns_patterns_anti_nested_scope_functions_decision():
    import capri_runtime.kotlin_patterns_patterns as m
    r1 = m.kotlin_patterns_patterns_anti_nested_scope_functions_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.kotlin_patterns_patterns_anti_nested_scope_functions_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_kotlin_patterns_patterns_anti_force_unwrapping_decision():
    import capri_runtime.kotlin_patterns_patterns as m
    r1 = m.kotlin_patterns_patterns_anti_force_unwrapping_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.kotlin_patterns_patterns_anti_force_unwrapping_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_kotlin_patterns_patterns_anti_blocking_in_suspend_decision():
    import capri_runtime.kotlin_patterns_patterns as m
    r1 = m.kotlin_patterns_patterns_anti_blocking_in_suspend_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.kotlin_patterns_patterns_anti_blocking_in_suspend_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_kotlin_patterns_patterns_anti_mutable_collections_decision():
    import capri_runtime.kotlin_patterns_patterns as m
    r1 = m.kotlin_patterns_patterns_anti_mutable_collections_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.kotlin_patterns_patterns_anti_mutable_collections_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_kotlin_patterns_patterns_anti_manual_lazy_decision():
    import capri_runtime.kotlin_patterns_patterns as m
    r1 = m.kotlin_patterns_patterns_anti_manual_lazy_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.kotlin_patterns_patterns_anti_manual_lazy_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_kotlin_patterns_patterns_anti_ignoring_cancellation_decision():
    import capri_runtime.kotlin_patterns_patterns as m
    r1 = m.kotlin_patterns_patterns_anti_ignoring_cancellation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.kotlin_patterns_patterns_anti_ignoring_cancellation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
