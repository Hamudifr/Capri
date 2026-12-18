"""Tests for the TypeScript patterns core (S382)."""

import dataclasses

import pytest

from capri_runtime.typescript_patterns import (
    AREA_ASYNC,
    AREA_DEPENDENCIES,
    AREA_ERRORS,
    AREA_MODULES,
    AREA_NARROWING,
    AREA_NULL,
    AREA_PERFORMANCE,
    AREA_STRICTNESS,
    AREA_TYPE_DESIGN,
    AREA_TYPE_TESTING,
    ANTI_PATTERNS,
    IDIOMS,
    PATTERN_AREAS,
    TypeScriptReview,
    classify_pattern_area,
    detect_anti_pattern,
    format_review,
    review_typescript_code,
    select_idiom,
)


class TestClassifyPatternArea:
    def test_strictness(self):
        assert classify_pattern_area("strict mode and tsconfig") == AREA_STRICTNESS

    def test_type_design(self):
        assert classify_pattern_area("discriminated union and generics") == AREA_TYPE_DESIGN

    def test_narrowing(self):
        assert classify_pattern_area("type predicate narrowing") == AREA_NARROWING

    def test_error_handling(self):
        assert classify_pattern_area("result type and error cause") == AREA_ERRORS

    def test_async(self):
        assert classify_pattern_area("async await and promise concurrency") == AREA_ASYNC

    def test_modules(self):
        assert classify_pattern_area("module boundaries and exports") == AREA_MODULES

    def test_dependencies(self):
        assert classify_pattern_area("zod dependency runtime validation") == AREA_DEPENDENCIES

    def test_performance(self):
        assert classify_pattern_area("memoize cache performance") == AREA_PERFORMANCE

    def test_type_testing(self):
        assert classify_pattern_area("expectTypeOf satisfies type test") == AREA_TYPE_TESTING

    def test_null_undefined(self):
        assert classify_pattern_area("undefined null optional chaining") == AREA_NULL

    def test_default_is_type_design(self):
        assert classify_pattern_area("unrelated topic") == AREA_TYPE_DESIGN

    def test_case_insensitive_and_trims(self):
        assert classify_pattern_area("  STRICTNESS compiler  ") == AREA_STRICTNESS


class TestIdioms:
    def test_every_area_has_idiom(self):
        assert set(IDIOMS) == set(PATTERN_AREAS)
        for area, idiom in IDIOMS.items():
            assert idiom

    def test_strictness_idiom(self):
        assert "Strict mode" in select_idiom(AREA_STRICTNESS)

    def test_async_idiom(self):
        assert "allSettled" in select_idiom(AREA_ASYNC)

    def test_unknown_area_falls_back(self):
        assert select_idiom("bogus") == IDIOMS[AREA_TYPE_DESIGN]


class TestAntiPatterns:
    def test_registry_nonempty(self):
        assert len(ANTI_PATTERNS) >= 5

    def test_detects_any(self):
        assert "any_as_speed_hack" in detect_anti_pattern("const x = v as any;")

    def test_detects_enum(self):
        assert "enum_usage" in detect_anti_pattern("enum Status { Open }")

    def test_detects_silent_catch(self):
        assert "silent_catch" in detect_anti_pattern("try { f(); } catch {}")

    def test_detects_promise_chains(self):
        assert "promise_chains" in detect_anti_pattern("fetch(u).then(r => r)")

    def test_detects_barrel_exports(self):
        assert "barrel_exports" in detect_anti_pattern("export * from './m';")

    def test_clean_code_has_none(self):
        assert detect_anti_pattern("const x: number = 1;\nreturn x;") == []

    def test_multiple_detected(self):
        code = "enum S { A }\ntry { f() } catch {}\nconst v = x as any;"
        found = detect_anti_pattern(code)
        assert {"enum_usage", "silent_catch", "any_as_speed_hack"}.issubset(found)


class TestReview:
    def test_review_classifies_and_detects(self):
        code = "enum S { A }\ntry { f() } catch {}"
        review = review_typescript_code(code)
        assert review.area == AREA_ERRORS  # catch signal wins
        assert "enum_usage" in review.anti_patterns
        assert "silent_catch" in review.anti_patterns

    def test_review_clean_no_anti_patterns(self):
        review = review_typescript_code("const x: number = 1;\nreturn x;")
        assert review.anti_patterns == ()

    def test_review_frozen(self):
        review = review_typescript_code("x = 1")
        with pytest.raises(dataclasses.FrozenInstanceError):
            review.area = "changed"

    def test_idiom_present(self):
        review = review_typescript_code("strict mode")
        assert review.idiom == select_idiom(review.area)


class TestFormatReview:
    def test_contains_sections(self):
        review = review_typescript_code("const x: number = 1;")
        text = format_review(review)
        assert "TypeScript Pattern Review" in text
        assert "area:" in text
        assert "idiom:" in text

    def test_anti_patterns_none(self):
        text = format_review(review_typescript_code("const x: number = 1;"))
        assert "anti-patterns: none" in text

    def test_anti_patterns_listed(self):
        text = format_review(review_typescript_code("const v = x as any;"))
        assert "any_as_speed_hack" in text


def test_typescript_patterns_strictness_decision():
    import capri_runtime.typescript_patterns as m
    r1 = m.typescript_patterns_strictness_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.typescript_patterns_strictness_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_typescript_patterns_type_design_decision():
    import capri_runtime.typescript_patterns as m
    r1 = m.typescript_patterns_type_design_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.typescript_patterns_type_design_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_typescript_patterns_narrowing_decision():
    import capri_runtime.typescript_patterns as m
    r1 = m.typescript_patterns_narrowing_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.typescript_patterns_narrowing_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_typescript_patterns_error_handling_decision():
    import capri_runtime.typescript_patterns as m
    r1 = m.typescript_patterns_error_handling_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.typescript_patterns_error_handling_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_typescript_patterns_async__decision():
    import capri_runtime.typescript_patterns as m
    r1 = m.typescript_patterns_async__decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.typescript_patterns_async__decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_typescript_patterns_modules_decision():
    import capri_runtime.typescript_patterns as m
    r1 = m.typescript_patterns_modules_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.typescript_patterns_modules_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_typescript_patterns_dependencies_decision():
    import capri_runtime.typescript_patterns as m
    r1 = m.typescript_patterns_dependencies_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.typescript_patterns_dependencies_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_typescript_patterns_performance_decision():
    import capri_runtime.typescript_patterns as m
    r1 = m.typescript_patterns_performance_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.typescript_patterns_performance_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_typescript_patterns_type_testing_decision():
    import capri_runtime.typescript_patterns as m
    r1 = m.typescript_patterns_type_testing_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.typescript_patterns_type_testing_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_typescript_patterns_null_undefined_decision():
    import capri_runtime.typescript_patterns as m
    r1 = m.typescript_patterns_null_undefined_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.typescript_patterns_null_undefined_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_typescript_patterns_anti_any_as_speed_hack_decision():
    import capri_runtime.typescript_patterns as m
    r1 = m.typescript_patterns_anti_any_as_speed_hack_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.typescript_patterns_anti_any_as_speed_hack_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_typescript_patterns_anti_enum_usage_decision():
    import capri_runtime.typescript_patterns as m
    r1 = m.typescript_patterns_anti_enum_usage_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.typescript_patterns_anti_enum_usage_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_typescript_patterns_anti_silent_catch_decision():
    import capri_runtime.typescript_patterns as m
    r1 = m.typescript_patterns_anti_silent_catch_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.typescript_patterns_anti_silent_catch_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_typescript_patterns_anti_promise_chains_decision():
    import capri_runtime.typescript_patterns as m
    r1 = m.typescript_patterns_anti_promise_chains_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.typescript_patterns_anti_promise_chains_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_typescript_patterns_anti_barrel_exports_decision():
    import capri_runtime.typescript_patterns as m
    r1 = m.typescript_patterns_anti_barrel_exports_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.typescript_patterns_anti_barrel_exports_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
