"""Tests for capri_runtime.golang_patterns (S379)."""

import dataclasses

import pytest

from capri_runtime.golang_patterns import (
    ANTI_PATTERNS,
    AREA_CONCURRENCY,
    AREA_ERRORS,
    AREA_INTERFACES,
    AREA_MEMORY,
    AREA_PACKAGE,
    AREA_READABILITY,
    AREA_STRUCTS,
    IDIOMS,
    PATTERN_AREAS,
    GoReview,
    classify_pattern_area,
    detect_anti_pattern,
    format_review,
    review_go_code,
    select_idiom,
)


class TestClassifyArea:
    def test_errors(self):
        assert classify_pattern_area("how to wrap errors with context") == AREA_ERRORS

    def test_concurrency(self):
        assert classify_pattern_area("goroutine channel and context coordination") == AREA_CONCURRENCY

    def test_interfaces(self):
        assert classify_pattern_area("interface design and type assertion") == AREA_INTERFACES

    def test_package(self):
        assert classify_pattern_area("package layout and naming") == AREA_PACKAGE

    def test_structs(self):
        assert classify_pattern_area("struct embedding and functional options") == AREA_STRUCTS

    def test_memory(self):
        assert classify_pattern_area("preallocate slice memory performance") == AREA_MEMORY

    def test_readability_default(self):
        assert classify_pattern_area("some unrelated thing") == AREA_READABILITY


class TestSelectIdiom:
    def test_errors(self):
        assert "Errors are values" in select_idiom(AREA_ERRORS)

    def test_concurrency(self):
        assert "channels" in select_idiom(AREA_CONCURRENCY)

    def test_interfaces(self):
        assert "Accept interfaces" in select_idiom(AREA_INTERFACES)

    def test_structs(self):
        assert "zero value" in select_idiom(AREA_STRUCTS)

    def test_unknown_area_defaults(self):
        assert select_idiom("bogus") == IDIOMS[AREA_READABILITY]


class TestDetectAntiPattern:
    def test_all_detected(self):
        code = (
            "func process() (result int, err error) {\n"
            "    return // naked\n"
            "}\n"
            "func GetUser(id string) *User {\n"
            "    panic(err)\n"
            "}\n"
            "type Request struct {\n"
            "    ctx context.Context\n"
            "}\n"
            "func (c Counter) Value() int { return c.n }\n"
        )
        found = detect_anti_pattern(code)
        assert "naked_returns" in found
        assert "panic_for_control_flow" in found
        assert "context_in_struct" in found
        assert "mixed_receivers" in found

    def test_clean(self):
        assert detect_anti_pattern("func f() int { return 1 }") == []


class TestReview:
    def test_review_detects(self):
        code = (
            "func process() (result int, err error) {\n"
            "    return // naked\n"
            "}\n"
            "func GetUser(id string) *User {\n"
            "    panic(err)\n"
            "}\n"
        )
        review = review_go_code(code)
        assert review.area == AREA_ERRORS
        assert "naked_returns" in review.anti_patterns
        assert "panic_for_control_flow" in review.anti_patterns
        assert review.idiom

    def test_clean_review(self):
        review = review_go_code("func f(x int) int {\n    return x\n}")
        assert review.anti_patterns == ()


class TestFormatReview:
    def test_structure(self):
        review = review_go_code("func f() {\n    panic(err)\n}")
        text = format_review(review)
        assert "Go Pattern Review" in text
        assert "panic_for_control_flow" in text

    def test_no_anti_patterns(self):
        review = review_go_code("x := 1")
        assert "anti-patterns: none" in format_review(review)


class TestTables:
    def test_tables_populated(self):
        assert len(PATTERN_AREAS) == 7
        assert len(IDIOMS) == 7
        assert len(ANTI_PATTERNS) == 4


class TestFrozen:
    def test_review_frozen(self):
        review = review_go_code("x := 1")
        with pytest.raises(dataclasses.FrozenInstanceError):
            review.area = "changed"


def test_golang_patterns_errors_decision():
    import capri_runtime.golang_patterns as m
    r1 = m.golang_patterns_errors_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.golang_patterns_errors_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_golang_patterns_concurrency_decision():
    import capri_runtime.golang_patterns as m
    r1 = m.golang_patterns_concurrency_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.golang_patterns_concurrency_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_golang_patterns_interfaces_decision():
    import capri_runtime.golang_patterns as m
    r1 = m.golang_patterns_interfaces_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.golang_patterns_interfaces_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_golang_patterns_package_decision():
    import capri_runtime.golang_patterns as m
    r1 = m.golang_patterns_package_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.golang_patterns_package_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_golang_patterns_structs_decision():
    import capri_runtime.golang_patterns as m
    r1 = m.golang_patterns_structs_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.golang_patterns_structs_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_golang_patterns_memory_decision():
    import capri_runtime.golang_patterns as m
    r1 = m.golang_patterns_memory_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.golang_patterns_memory_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_golang_patterns_readability_decision():
    import capri_runtime.golang_patterns as m
    r1 = m.golang_patterns_readability_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.golang_patterns_readability_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_golang_patterns_anti_naked_returns_decision():
    import capri_runtime.golang_patterns as m
    r1 = m.golang_patterns_anti_naked_returns_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.golang_patterns_anti_naked_returns_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_golang_patterns_anti_panic_for_control_flow_decision():
    import capri_runtime.golang_patterns as m
    r1 = m.golang_patterns_anti_panic_for_control_flow_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.golang_patterns_anti_panic_for_control_flow_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_golang_patterns_anti_context_in_struct_decision():
    import capri_runtime.golang_patterns as m
    r1 = m.golang_patterns_anti_context_in_struct_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.golang_patterns_anti_context_in_struct_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_golang_patterns_anti_mixed_receivers_decision():
    import capri_runtime.golang_patterns as m
    r1 = m.golang_patterns_anti_mixed_receivers_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.golang_patterns_anti_mixed_receivers_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_golang_patterns_area_classify_decision():
    import capri_runtime.golang_patterns as m
    r1 = m.golang_patterns_area_classify_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.golang_patterns_area_classify_decision("")
    assert isinstance(r2, dict) and "reason" in r2
