"""Tests for rust_patterns_patterns."""

import pytest

from capri_runtime import rust_patterns_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_OWNERSHIP, m.AREA_ERRORS, m.AREA_ENUMS,
        m.AREA_TRAITS, m.AREA_CONCURRENCY, m.AREA_API,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_OWNERSHIP", "AREA_ERRORS", "AREA_ENUMS",
        "AREA_TRAITS", "AREA_CONCURRENCY", "AREA_API",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('Ownership and borrowing passes references with the borrow checker.') == m.AREA_OWNERSHIP
    assert m.classify_pattern_area('Error handling propagates results with thiserror and anyhow.') == m.AREA_ERRORS
    assert m.classify_pattern_area('Enums and patterns use exhaustive matching for illegal states.') == m.AREA_ENUMS
    assert m.classify_pattern_area('Traits and generics design traits for zero cost abstraction.') == m.AREA_TRAITS
    assert m.classify_pattern_area('Safe concurrency shares Arc and Mutex with async await.') == m.AREA_CONCURRENCY
    assert m.classify_pattern_area('Pub surface keeps a minimal pub surface with crate layout.') == m.AREA_API


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_OWNERSHIP) == m.IDIOMS[m.AREA_OWNERSHIP]
    assert m.select_idiom(m.AREA_ERRORS) == m.IDIOMS[m.AREA_ERRORS]
    assert m.select_idiom(m.AREA_ENUMS) == m.IDIOMS[m.AREA_ENUMS]
    assert m.select_idiom(m.AREA_TRAITS) == m.IDIOMS[m.AREA_TRAITS]
    assert m.select_idiom(m.AREA_CONCURRENCY) == m.IDIOMS[m.AREA_CONCURRENCY]
    assert m.select_idiom(m.AREA_API) == m.IDIOMS[m.AREA_API]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('unnecessary cloning used to appease the borrow checker', ['unnecessary_clone'])),
        (('unwrap called in production code paths', ['unwrap_in_production'])),
        (('panics used instead of result based error handling', ['panic_errors'])),
        (('non exhaustive pattern matching leaving variants unhandled', ['non_exhaustive_match'])),
        (('shared mutable state used without arc or mutex protection', ['shared_mutex_abuse'])),
        (('public api exposed beyond the minimal domain surface', ['leaky_pub_surface'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == list(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('Pass references when possible and take ownership only when needed; Propagate errors with Result and question marks and never unwrap in production; Use enums and exhaustive matching to make illegal states unrepresentable; Design traits for zero-cost abstraction and use generics where they fit; Share with Arc and Mutex pass messages through channels and use async await; Keep the pub surface minimal and organized by domain') == []


def test_review_is_frozen_dataclass():
    review = m.review_rust_patterns_code('Pass references when possible and take ownership only when needed; Propagate errors with Result and question marks and never unwrap in production; Use enums and exhaustive matching to make illegal states unrepresentable; Design traits for zero-cost abstraction and use generics where they fit; Share with Arc and Mutex pass messages through channels and use async await; Keep the pub surface minimal and organized by domain')
    assert review.area == m.classify_pattern_area('Pass references when possible and take ownership only when needed; Propagate errors with Result and question marks and never unwrap in production; Use enums and exhaustive matching to make illegal states unrepresentable; Design traits for zero-cost abstraction and use generics where they fit; Share with Arc and Mutex pass messages through channels and use async await; Keep the pub surface minimal and organized by domain')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_rust_patterns_code('Pass references when possible and take ownership only when needed; Propagate errors with Result and question marks and never unwrap in production; Use enums and exhaustive matching to make illegal states unrepresentable; Design traits for zero-cost abstraction and use generics where they fit; Share with Arc and Mutex pass messages through channels and use async await; Keep the pub surface minimal and organized by domain')
    out = m.format_review(review)
    assert "# Rust Patterns Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['unnecessary cloning used to appease the borrow checker', 'unwrap called in production code paths', 'panics used instead of result based error handling', 'non exhaustive pattern matching leaving variants unhandled', 'shared mutable state used without arc or mutex protection', 'public api exposed beyond the minimal domain surface'])
    review = m.review_rust_patterns_code(code)
    assert set(review.anti_patterns) == {'non_exhaustive_match', 'unnecessary_clone', 'shared_mutex_abuse', 'unwrap_in_production', 'panic_errors', 'leaky_pub_surface'}


def test_rust_patterns_patterns_ownership_borrowing_decision():
    import capri_runtime.rust_patterns_patterns as m
    r1 = m.rust_patterns_patterns_ownership_borrowing_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.rust_patterns_patterns_ownership_borrowing_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_rust_patterns_patterns_error_handling_decision():
    import capri_runtime.rust_patterns_patterns as m
    r1 = m.rust_patterns_patterns_error_handling_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.rust_patterns_patterns_error_handling_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_rust_patterns_patterns_enums_patterns_decision():
    import capri_runtime.rust_patterns_patterns as m
    r1 = m.rust_patterns_patterns_enums_patterns_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.rust_patterns_patterns_enums_patterns_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_rust_patterns_patterns_traits_generics_decision():
    import capri_runtime.rust_patterns_patterns as m
    r1 = m.rust_patterns_patterns_traits_generics_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.rust_patterns_patterns_traits_generics_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_rust_patterns_patterns_safe_concurrency_decision():
    import capri_runtime.rust_patterns_patterns as m
    r1 = m.rust_patterns_patterns_safe_concurrency_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.rust_patterns_patterns_safe_concurrency_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_rust_patterns_patterns_pub_surface_decision():
    import capri_runtime.rust_patterns_patterns as m
    r1 = m.rust_patterns_patterns_pub_surface_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.rust_patterns_patterns_pub_surface_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_rust_patterns_patterns_anti_unnecessary_clone_decision():
    import capri_runtime.rust_patterns_patterns as m
    r1 = m.rust_patterns_patterns_anti_unnecessary_clone_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.rust_patterns_patterns_anti_unnecessary_clone_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_rust_patterns_patterns_anti_unwrap_in_production_decision():
    import capri_runtime.rust_patterns_patterns as m
    r1 = m.rust_patterns_patterns_anti_unwrap_in_production_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.rust_patterns_patterns_anti_unwrap_in_production_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_rust_patterns_patterns_anti_panic_errors_decision():
    import capri_runtime.rust_patterns_patterns as m
    r1 = m.rust_patterns_patterns_anti_panic_errors_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.rust_patterns_patterns_anti_panic_errors_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_rust_patterns_patterns_anti_non_exhaustive_match_decision():
    import capri_runtime.rust_patterns_patterns as m
    r1 = m.rust_patterns_patterns_anti_non_exhaustive_match_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.rust_patterns_patterns_anti_non_exhaustive_match_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_rust_patterns_patterns_anti_shared_mutex_abuse_decision():
    import capri_runtime.rust_patterns_patterns as m
    r1 = m.rust_patterns_patterns_anti_shared_mutex_abuse_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.rust_patterns_patterns_anti_shared_mutex_abuse_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_rust_patterns_patterns_anti_leaky_pub_surface_decision():
    import capri_runtime.rust_patterns_patterns as m
    r1 = m.rust_patterns_patterns_anti_leaky_pub_surface_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.rust_patterns_patterns_anti_leaky_pub_surface_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
