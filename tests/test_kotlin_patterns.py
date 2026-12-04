"""Tests for the Kotlin patterns core (S383)."""

import dataclasses

import pytest

from capri_runtime.kotlin_patterns import (
    AREA_COLLECTIONS,
    AREA_COROUTINES,
    AREA_DATA_CLASSES,
    AREA_DELEGATION,
    AREA_DSL,
    AREA_ERRORS,
    AREA_EXPRESSION_BODIES,
    AREA_EXTENSIONS,
    AREA_IMMUTABILITY,
    AREA_NULL_SAFETY,
    AREA_SCOPE_FUNCTIONS,
    AREA_SEALED,
    AREA_SEQUENCES,
    ANTI_PATTERNS,
    IDIOMS,
    PATTERN_AREAS,
    KotlinReview,
    classify_pattern_area,
    detect_anti_pattern,
    format_review,
    review_kotlin_code,
    select_idiom,
)


class TestClassifyPatternArea:
    def test_null_safety(self):
        assert classify_pattern_area("null safety safe call elvis") == AREA_NULL_SAFETY

    def test_immutability(self):
        assert classify_pattern_area("immutability val over var copy") == AREA_IMMUTABILITY

    def test_expression_bodies(self):
        assert classify_pattern_area("expression body expression when") == AREA_EXPRESSION_BODIES

    def test_data_classes(self):
        assert classify_pattern_area("data class value class value object") == AREA_DATA_CLASSES

    def test_sealed(self):
        assert classify_pattern_area("sealed class sealed interface hierarchy") == AREA_SEALED

    def test_scope_functions(self):
        assert classify_pattern_area("scope function let apply also") == AREA_SCOPE_FUNCTIONS

    def test_extensions(self):
        assert classify_pattern_area("extension function collection extension") == AREA_EXTENSIONS

    def test_coroutines(self):
        assert classify_pattern_area("coroutine async await flow concurrency") == AREA_COROUTINES

    def test_delegation(self):
        assert classify_pattern_area("delegation by lazy interface delegation") == AREA_DELEGATION

    def test_dsl(self):
        assert classify_pattern_area("dsl builder dslmarker lambda receiver") == AREA_DSL

    def test_sequences(self):
        assert classify_pattern_area("sequence lazy evaluation yield") == AREA_SEQUENCES

    def test_error_handling(self):
        assert classify_pattern_area("error result type require check precondition") == AREA_ERRORS

    def test_collections(self):
        assert classify_pattern_area("collection groupBy associateBy partition") == AREA_COLLECTIONS

    def test_default_is_null_safety(self):
        assert classify_pattern_area("unrelated topic") == AREA_NULL_SAFETY

    def test_case_insensitive_and_trims(self):
        assert classify_pattern_area("  COROUTINE async  ") == AREA_COROUTINES


class TestIdioms:
    def test_every_area_has_idiom(self):
        assert set(IDIOMS) == set(PATTERN_AREAS)
        for area, idiom in IDIOMS.items():
            assert idiom

    def test_null_safety_idiom(self):
        assert "Elvis" in select_idiom(AREA_NULL_SAFETY)

    def test_coroutines_idiom(self):
        assert "coroutineScope" in select_idiom(AREA_COROUTINES)

    def test_unknown_area_falls_back(self):
        assert select_idiom("bogus") == IDIOMS[AREA_NULL_SAFETY]


class TestAntiPatterns:
    def test_registry_nonempty(self):
        assert len(ANTI_PATTERNS) >= 5

    def test_force_unwrap(self):
        assert "force_unwrap" in detect_anti_pattern("val n = user!!.name")

    def test_mutable_state(self):
        assert "mutable_state" in detect_anti_pattern("var currentUser: User? = null")

    def test_mutable_collection(self):
        assert "mutable_state" in detect_anti_pattern("val items = mutableListOf(1)")

    def test_global_scope(self):
        assert "global_scope" in detect_anti_pattern("GlobalScope.launch { }")

    def test_exception_control_flow(self):
        code = "try { find(id) } catch (e: Exception) { throw e }"
        assert "exception_control_flow" in detect_anti_pattern(code)

    def test_nested_scope(self):
        code = "user?.let { u -> u.address?.let { a -> a.city } }"
        assert "nested_scope" in detect_anti_pattern(code)

    def test_clean_code_has_none(self):
        assert detect_anti_pattern("val x: Int = 1\nreturn x") == []

    def test_multiple_detected(self):
        code = "val n = user!!.name\nGlobalScope.launch { }"
        found = detect_anti_pattern(code)
        assert {"force_unwrap", "global_scope"}.issubset(found)


class TestReview:
    def test_review_classifies_and_detects(self):
        code = "val n = user!!.name\nGlobalScope.launch { }"
        review = review_kotlin_code(code)
        # code has no null keyword; "launch" not a signal -> default null_safety
        assert review.area == AREA_NULL_SAFETY
        assert "force_unwrap" in review.anti_patterns
        assert "global_scope" in review.anti_patterns

    def test_review_clean_no_anti_patterns(self):
        review = review_kotlin_code("val x: Int = 1\nreturn x")
        assert review.anti_patterns == ()

    def test_review_frozen(self):
        review = review_kotlin_code("val x = 1")
        with pytest.raises(dataclasses.FrozenInstanceError):
            review.area = "changed"

    def test_idiom_present(self):
        review = review_kotlin_code("coroutine async await")
        assert review.idiom == select_idiom(review.area)


class TestFormatReview:
    def test_contains_sections(self):
        review = review_kotlin_code("val x: Int = 1")
        text = format_review(review)
        assert "Kotlin Pattern Review" in text
        assert "area:" in text
        assert "idiom:" in text

    def test_anti_patterns_none(self):
        text = format_review(review_kotlin_code("val x: Int = 1"))
        assert "anti-patterns: none" in text

    def test_anti_patterns_listed(self):
        text = format_review(review_kotlin_code("val n = user!!.name"))
        assert "force_unwrap" in text


def test_kotlin_null_safety_decision():
    import capri_runtime.kotlin_patterns as m
    assert m.kotlin_null_safety_decision(True)["safe"] is True
    assert m.kotlin_null_safety_decision(False)["safe"] is False


def test_kotlin_immutability_decision():
    import capri_runtime.kotlin_patterns as m
    assert m.kotlin_immutability_decision(True)["immutable"] is True
    assert m.kotlin_immutability_decision(False)["immutable"] is False


def test_kotlin_expression_body_decision():
    import capri_runtime.kotlin_patterns as m
    assert m.kotlin_expression_body_decision(True)["concise"] is True
    assert m.kotlin_expression_body_decision(False)["concise"] is False


def test_kotlin_data_class_decision():
    import capri_runtime.kotlin_patterns as m
    assert m.kotlin_data_class_decision(True)["value_object"] is True
    assert m.kotlin_data_class_decision(False)["value_object"] is False


def test_kotlin_sealed_decision():
    import capri_runtime.kotlin_patterns as m
    assert m.kotlin_sealed_decision(True)["sealed"] is True
    assert m.kotlin_sealed_decision(False)["sealed"] is False


def test_kotlin_scope_function_decision():
    import capri_runtime.kotlin_patterns as m
    assert m.kotlin_scope_function_decision(True)["chained"] is True
    assert m.kotlin_scope_function_decision(False)["chained"] is False


def test_kotlin_extension_decision():
    import capri_runtime.kotlin_patterns as m
    assert m.kotlin_extension_decision(True)["scoped"] is True
    assert m.kotlin_extension_decision(False)["scoped"] is False


def test_kotlin_coroutine_decision():
    import capri_runtime.kotlin_patterns as m
    assert m.kotlin_coroutine_decision(True)["structured"] is True
    assert m.kotlin_coroutine_decision(False)["structured"] is False


def test_kotlin_delegation_decision():
    import capri_runtime.kotlin_patterns as m
    assert m.kotlin_delegation_decision(True)["delegated"] is True
    assert m.kotlin_delegation_decision(False)["delegated"] is False


def test_kotlin_sequence_decision():
    import capri_runtime.kotlin_patterns as m
    assert m.kotlin_sequence_decision(True)["lazy"] is True
    assert m.kotlin_sequence_decision(False)["lazy"] is False


def test_kotlin_error_decision():
    import capri_runtime.kotlin_patterns as m
    assert m.kotlin_error_decision(True)["typed"] is True
    assert m.kotlin_error_decision(False)["typed"] is False


def test_kotlin_anti_force_unwrap_decision():
    import capri_runtime.kotlin_patterns as m
    assert m.kotlin_anti_force_unwrap_decision(True)["clean"] is True
    assert m.kotlin_anti_force_unwrap_decision(False)["clean"] is False
