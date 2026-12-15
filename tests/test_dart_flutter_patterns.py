"""Tests for the Dart / Flutter patterns core (S387)."""

import dataclasses

import pytest

from capri_runtime.dart_flutter_patterns import (
    AREA_ASYNC,
    AREA_ERRORS,
    AREA_IMMUTABLE,
    AREA_NAVIGATION,
    AREA_NETWORKING,
    AREA_NULL,
    AREA_STATE,
    AREA_TESTING,
    AREA_WIDGET,
    ANTI_PATTERNS,
    IDIOMS,
    PATTERN_AREAS,
    DartReview,
    classify_pattern_area,
    detect_anti_pattern,
    format_review,
    review_dart_code,
    select_idiom,
)


class TestClassifyPatternArea:
    def test_null_safety(self):
        assert classify_pattern_area("null safety safe call nullable") == AREA_NULL

    def test_immutable(self):
        assert classify_pattern_area("immutable sealed freezed copywith") == AREA_IMMUTABLE

    def test_async(self):
        assert classify_pattern_area("async await future.wait mounted") == AREA_ASYNC

    def test_widget(self):
        assert classify_pattern_area("widget architecture const propagation") == AREA_WIDGET

    def test_state(self):
        assert classify_pattern_area("state management cubit riverpod provider") == AREA_STATE

    def test_navigation(self):
        assert classify_pattern_area("navigation gorouter redirect auth guard") == AREA_NAVIGATION

    def test_networking(self):
        assert classify_pattern_area("networking dio interceptor token refresh") == AREA_NETWORKING

    def test_error_handling(self):
        assert classify_pattern_area("error handling errorwidget global error") == AREA_ERRORS

    def test_testing(self):
        assert classify_pattern_area("testing unit test bloctest testwidgets fake") == AREA_TESTING

    def test_bloctest_not_state(self):
        # "bloctest" must not be misclassified as state_management via "bloc".
        assert classify_pattern_area("bloctest") == AREA_TESTING

    def test_errorwidget_not_widget(self):
        # "errorwidget" must not be misclassified as widget_architecture.
        assert classify_pattern_area("errorwidget") == AREA_ERRORS

    def test_default_is_null(self):
        assert classify_pattern_area("unrelated topic") == AREA_NULL

    def test_case_insensitive_and_trims(self):
        assert classify_pattern_area("  NAVIGATION gorouter  ") == AREA_NAVIGATION


class TestIdioms:
    def test_every_area_has_idiom(self):
        assert set(IDIOMS) == set(PATTERN_AREAS)
        for area, idiom in IDIOMS.items():
            assert idiom

    def test_null_idiom(self):
        assert "pattern matching" in select_idiom(AREA_NULL)

    def test_navigation_idiom(self):
        assert "GoRouter" in select_idiom(AREA_NAVIGATION)

    def test_networking_idiom(self):
        assert "Dio" in select_idiom(AREA_NETWORKING)

    def test_unknown_area_falls_back(self):
        assert select_idiom("bogus") == IDIOMS[AREA_NULL]


class TestAntiPatterns:
    def test_registry_nonempty(self):
        assert len(ANTI_PATTERNS) >= 5

    def test_bang_operator(self):
        assert "bang_operator" in detect_anti_pattern("final name = user!.name;")

    def test_late_overuse(self):
        assert "late_overuse" in detect_anti_pattern("late String userId;")

    def test_late_final_not_flagged(self):
        assert "late_overuse" not in detect_anti_pattern("late final AnimationController _controller;")

    def test_context_after_await(self):
        code = "await auth.login();\ncontext.go('/home');"
        assert "context_after_await" in detect_anti_pattern(code)

    def test_context_with_mounted_not_flagged(self):
        code = "await auth.login();\nif (!mounted) return;\ncontext.go('/home');"
        assert "context_after_await" not in detect_anti_pattern(code)

    def test_widget_as_method(self):
        assert "widget_as_method" in detect_anti_pattern("Widget _buildHeader() { return Container(); }")

    def test_unscoped_rebuilds(self):
        code = "class Page extends ConsumerWidget {\n  Widget build(ctx, ref) { return ref.watch(p); }\n}"
        assert "unscoped_rebuilds" in detect_anti_pattern(code)

    def test_clean_code_has_none(self):
        code = "final name = user?.name ?? 'Unknown';\nconst Padding(child: Text('x'));"
        assert detect_anti_pattern(code) == []

    def test_multiple_detected(self):
        code = "final n = user!.name;\nlate String id;"
        found = detect_anti_pattern(code)
        assert {"bang_operator", "late_overuse"}.issubset(found)


class TestReview:
    def test_review_classifies_and_detects(self):
        code = "final name = user!.name;\nlate String id;"
        review = review_dart_code(code)
        assert review.area == AREA_NULL
        assert "bang_operator" in review.anti_patterns
        assert "late_overuse" in review.anti_patterns

    def test_review_navigation_area(self):
        review = review_dart_code("final router = GoRouter(redirect: (ctx, state) => '/login');")
        assert review.area == AREA_NAVIGATION

    def test_review_clean_no_anti_patterns(self):
        review = review_dart_code("final name = user?.name ?? 'Unknown';")
        assert review.anti_patterns == ()

    def test_review_frozen(self):
        review = review_dart_code("final x = 1;")
        with pytest.raises(dataclasses.FrozenInstanceError):
            review.area = "changed"

    def test_idiom_present(self):
        review = review_dart_code("navigation gorouter redirect")
        assert review.idiom == select_idiom(review.area)


class TestFormatReview:
    def test_contains_sections(self):
        review = review_dart_code("final x = 1;")
        text = format_review(review)
        assert "Dart/Flutter Pattern Review" in text
        assert "area:" in text
        assert "idiom:" in text

    def test_anti_patterns_none(self):
        text = format_review(review_dart_code("final x = 1;"))
        assert "anti-patterns: none" in text

    def test_anti_patterns_listed(self):
        text = format_review(review_dart_code("final name = user!.name;"))
        assert "bang_operator" in text


def test_dart_flutter_patterns_null_safety_decision():
    import capri_runtime.dart_flutter_patterns as m
    r1 = m.dart_flutter_patterns_null_safety_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.dart_flutter_patterns_null_safety_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_dart_flutter_patterns_immutable_state_decision():
    import capri_runtime.dart_flutter_patterns as m
    r1 = m.dart_flutter_patterns_immutable_state_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.dart_flutter_patterns_immutable_state_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_dart_flutter_patterns_async_composition_decision():
    import capri_runtime.dart_flutter_patterns as m
    r1 = m.dart_flutter_patterns_async_composition_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.dart_flutter_patterns_async_composition_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_dart_flutter_patterns_widget_architecture_decision():
    import capri_runtime.dart_flutter_patterns as m
    r1 = m.dart_flutter_patterns_widget_architecture_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.dart_flutter_patterns_widget_architecture_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_dart_flutter_patterns_state_management_decision():
    import capri_runtime.dart_flutter_patterns as m
    r1 = m.dart_flutter_patterns_state_management_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.dart_flutter_patterns_state_management_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_dart_flutter_patterns_navigation_decision():
    import capri_runtime.dart_flutter_patterns as m
    r1 = m.dart_flutter_patterns_navigation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.dart_flutter_patterns_navigation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_dart_flutter_patterns_networking_decision():
    import capri_runtime.dart_flutter_patterns as m
    r1 = m.dart_flutter_patterns_networking_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.dart_flutter_patterns_networking_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_dart_flutter_patterns_error_handling_decision():
    import capri_runtime.dart_flutter_patterns as m
    r1 = m.dart_flutter_patterns_error_handling_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.dart_flutter_patterns_error_handling_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_dart_flutter_patterns_testing_decision():
    import capri_runtime.dart_flutter_patterns as m
    r1 = m.dart_flutter_patterns_testing_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.dart_flutter_patterns_testing_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_dart_flutter_patterns_anti_bang_operator_decision():
    import capri_runtime.dart_flutter_patterns as m
    r1 = m.dart_flutter_patterns_anti_bang_operator_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.dart_flutter_patterns_anti_bang_operator_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_dart_flutter_patterns_anti_late_overuse_decision():
    import capri_runtime.dart_flutter_patterns as m
    r1 = m.dart_flutter_patterns_anti_late_overuse_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.dart_flutter_patterns_anti_late_overuse_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_dart_flutter_patterns_anti_context_after_await_decision():
    import capri_runtime.dart_flutter_patterns as m
    r1 = m.dart_flutter_patterns_anti_context_after_await_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.dart_flutter_patterns_anti_context_after_await_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_dart_flutter_patterns_anti_widget_as_method_decision():
    import capri_runtime.dart_flutter_patterns as m
    r1 = m.dart_flutter_patterns_anti_widget_as_method_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.dart_flutter_patterns_anti_widget_as_method_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_dart_flutter_patterns_anti_unscoped_rebuilds_decision():
    import capri_runtime.dart_flutter_patterns as m
    r1 = m.dart_flutter_patterns_anti_unscoped_rebuilds_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.dart_flutter_patterns_anti_unscoped_rebuilds_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
