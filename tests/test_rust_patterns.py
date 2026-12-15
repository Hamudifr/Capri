"""Tests for capri_runtime.rust_patterns (S372: rust-patterns)."""

import dataclasses

import pytest

from capri_runtime.rust_patterns import (
    ANTI_PATTERNS,
    AREA_CONCURRENCY,
    AREA_ENUMS,
    AREA_ERROR,
    AREA_MODULE,
    AREA_OWNERSHIP,
    AREA_TRAITS,
    AREA_UNSAFE,
    IDIOMS,
    PATTERN_AREAS,
    RustReview,
    classify_pattern_area,
    detect_anti_pattern,
    format_review,
    review_rust_code,
    select_idiom,
)


class TestClassifyArea:
    def test_error(self):
        assert classify_pattern_area("how to handle errors with Result") == AREA_ERROR

    def test_concurrency(self):
        assert classify_pattern_area("Arc<Mutex<T>> shared state") == AREA_CONCURRENCY

    def test_enums(self):
        assert classify_pattern_area("enum and match variants") == AREA_ENUMS

    def test_traits(self):
        assert classify_pattern_area("trait and generic bounds") == AREA_TRAITS

    def test_module(self):
        assert classify_pattern_area("module and pub visibility") == AREA_MODULE

    def test_unsafe(self):
        assert classify_pattern_area("unsafe block safety") == AREA_UNSAFE

    def test_ownership(self):
        assert classify_pattern_area("borrow vs clone ownership") == AREA_OWNERSHIP

    def test_default_ownership(self):
        assert classify_pattern_area("some unrelated thing") == AREA_OWNERSHIP


class TestSelectIdiom:
    def test_ownership(self):
        assert "Borrow" in select_idiom(AREA_OWNERSHIP)

    def test_error(self):
        assert "unwrap" in select_idiom(AREA_ERROR)

    def test_enums(self):
        assert "unrepresentable" in select_idiom(AREA_ENUMS)

    def test_concurrency(self):
        assert "Arc" in select_idiom(AREA_CONCURRENCY)

    def test_unknown_area_defaults(self):
        assert select_idiom("bogus") == IDIOMS[AREA_OWNERSHIP]


class TestDetectAntiPattern:
    def test_unwrap_and_clone(self):
        code = 'let v = map.get("k").unwrap();\nlet d = data.clone();'
        found = detect_anti_pattern(code)
        assert "unwrap_in_production" in found
        assert "unnecessary_clone" in found

    def test_unsafe_with_safety_not_flagged(self):
        code = "// SAFETY: ptr is valid\nunsafe { &*ptr }"
        assert "unsafe_without_safety" not in detect_anti_pattern(code)

    def test_unsafe_without_safety_flagged(self):
        code = "unsafe { &*ptr }"
        assert "unsafe_without_safety" in detect_anti_pattern(code)

    def test_clean_code(self):
        assert detect_anti_pattern("let x = value;") == []

    def test_wildcard_match(self):
        assert "wildcard_match" in detect_anti_pattern("match x { _ => {} }")


class TestReview:
    def test_review_detects(self):
        code = 'let v = map.get("k").unwrap();\nlet d = data.clone();'
        review = review_rust_code(code)
        assert review.area == AREA_ERROR
        assert "unwrap_in_production" in review.anti_patterns
        assert "unnecessary_clone" in review.anti_patterns
        assert review.idiom

    def test_clean_review(self):
        review = review_rust_code("fn f(x: &i32) -> i32 { *x }")
        assert review.anti_patterns == ()


class TestFormatReview:
    def test_structure(self):
        review = review_rust_code('map.get("k").unwrap();')
        text = format_review(review)
        assert "Rust Pattern Review" in text
        assert "error_handling" in text
        assert "unwrap_in_production" in text

    def test_no_anti_patterns(self):
        review = review_rust_code("let x = 1;")
        assert "anti-patterns: none" in format_review(review)


class TestTables:
    def test_tables_populated(self):
        assert len(PATTERN_AREAS) == 7
        assert len(IDIOMS) == 7
        assert len(ANTI_PATTERNS) >= 6


class TestFrozen:
    def test_review_frozen(self):
        review = review_rust_code("let x = 1;")
        with pytest.raises(dataclasses.FrozenInstanceError):
            review.area = "changed"


def test_rust_patterns_ownership_decision():
    import capri_runtime.rust_patterns as m
    r1 = m.rust_patterns_ownership_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.rust_patterns_ownership_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_rust_patterns_error_handling_decision():
    import capri_runtime.rust_patterns as m
    r1 = m.rust_patterns_error_handling_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.rust_patterns_error_handling_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_rust_patterns_enums_decision():
    import capri_runtime.rust_patterns as m
    r1 = m.rust_patterns_enums_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.rust_patterns_enums_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_rust_patterns_traits_decision():
    import capri_runtime.rust_patterns as m
    r1 = m.rust_patterns_traits_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.rust_patterns_traits_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_rust_patterns_concurrency_decision():
    import capri_runtime.rust_patterns as m
    r1 = m.rust_patterns_concurrency_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.rust_patterns_concurrency_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_rust_patterns_module_system_decision():
    import capri_runtime.rust_patterns as m
    r1 = m.rust_patterns_module_system_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.rust_patterns_module_system_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_rust_patterns_unsafe_decision():
    import capri_runtime.rust_patterns as m
    r1 = m.rust_patterns_unsafe_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.rust_patterns_unsafe_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_rust_patterns_anti_unwrap_in_production_decision():
    import capri_runtime.rust_patterns as m
    r1 = m.rust_patterns_anti_unwrap_in_production_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.rust_patterns_anti_unwrap_in_production_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_rust_patterns_anti_wildcard_match_decision():
    import capri_runtime.rust_patterns as m
    r1 = m.rust_patterns_anti_wildcard_match_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.rust_patterns_anti_wildcard_match_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_rust_patterns_anti_unnecessary_clone_decision():
    import capri_runtime.rust_patterns as m
    r1 = m.rust_patterns_anti_unnecessary_clone_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.rust_patterns_anti_unnecessary_clone_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_rust_patterns_anti_string_when_str_suffices_decision():
    import capri_runtime.rust_patterns as m
    r1 = m.rust_patterns_anti_string_when_str_suffices_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.rust_patterns_anti_string_when_str_suffices_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_rust_patterns_anti_box_dyn_error_in_library_decision():
    import capri_runtime.rust_patterns as m
    r1 = m.rust_patterns_anti_box_dyn_error_in_library_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.rust_patterns_anti_box_dyn_error_in_library_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_rust_patterns_anti_ignored_must_use_decision():
    import capri_runtime.rust_patterns as m
    r1 = m.rust_patterns_anti_ignored_must_use_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.rust_patterns_anti_ignored_must_use_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_rust_patterns_anti_blocking_in_async_decision():
    import capri_runtime.rust_patterns as m
    r1 = m.rust_patterns_anti_blocking_in_async_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.rust_patterns_anti_blocking_in_async_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_rust_patterns_anti_unsafe_without_safety_decision():
    import capri_runtime.rust_patterns as m
    r1 = m.rust_patterns_anti_unsafe_without_safety_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.rust_patterns_anti_unsafe_without_safety_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
