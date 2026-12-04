"""Tests for the SwiftUI patterns core (S385)."""

import dataclasses

import pytest

from capri_runtime.swiftui_patterns import (
    AREA_COMPOSITION,
    AREA_ENVIRONMENT,
    AREA_NAVIGATION,
    AREA_PERFORMANCE,
    AREA_PREVIEWS,
    AREA_STATE,
    ANTI_PATTERNS,
    IDIOMS,
    PATTERN_AREAS,
    SwiftUIReview,
    classify_pattern_area,
    detect_anti_pattern,
    format_review,
    review_swiftui_code,
    select_idiom,
)


class TestClassifyPatternArea:
    def test_state(self):
        assert classify_pattern_area("@state @binding @observable property wrapper") == AREA_STATE

    def test_composition(self):
        assert classify_pattern_area("subview extraction view modifier viewbuilder") == AREA_COMPOSITION

    def test_navigation(self):
        assert classify_pattern_area("navigationstack navigationpath routing") == AREA_NAVIGATION

    def test_performance(self):
        assert classify_pattern_area("performance lazyvstack stable id equatable") == AREA_PERFORMANCE

    def test_previews(self):
        assert classify_pattern_area("#preview macro mock data") == AREA_PREVIEWS

    def test_environment(self):
        assert classify_pattern_area("@environment dependency injection") == AREA_ENVIRONMENT

    def test_default_is_state(self):
        assert classify_pattern_area("unrelated topic") == AREA_STATE

    def test_case_insensitive_and_trims(self):
        assert classify_pattern_area("  NAVIGATIONSTACK routing  ") == AREA_NAVIGATION


class TestIdioms:
    def test_every_area_has_idiom(self):
        assert set(IDIOMS) == set(PATTERN_AREAS)
        for area, idiom in IDIOMS.items():
            assert idiom

    def test_state_idiom(self):
        assert "@Observable" in select_idiom(AREA_STATE)

    def test_navigation_idiom(self):
        assert "NavigationStack" in select_idiom(AREA_NAVIGATION)

    def test_environment_idiom(self):
        assert "@Environment" in select_idiom(AREA_ENVIRONMENT)

    def test_unknown_area_falls_back(self):
        assert select_idiom("bogus") == IDIOMS[AREA_STATE]


class TestAntiPatterns:
    def test_registry_nonempty(self):
        assert len(ANTI_PATTERNS) >= 5

    def test_legacy_wrappers(self):
        assert "legacy_wrappers" in detect_anti_pattern("final class M: ObservableObject {}")

    def test_legacy_published(self):
        assert "legacy_wrappers" in detect_anti_pattern("@Published var x = 0")

    def test_viewmodel_as_state(self):
        code = "@State private var vm = MyVM()"
        assert "viewmodel_as_state" in detect_anti_pattern(code)

    def test_viewmodel_name_variant(self):
        code = "@State private var viewModel = MyViewModel()"
        assert "viewmodel_as_state" in detect_anti_pattern(code)

    def test_anyview(self):
        assert "anyview" in detect_anti_pattern("let v = AnyView(Text(\"x\"))")

    def test_ignore_sendable(self):
        code = "actor Store {\n    var data: [Int] = []\n}"
        assert "ignore_sendable" in detect_anti_pattern(code)

    def test_sendable_ok(self):
        code = "actor Store {\n    var data: [Int] = []\n}\nstruct S: Sendable {}"
        assert "ignore_sendable" not in detect_anti_pattern(code)

    def test_clean_code_has_none(self):
        code = "struct V: View {\n    var body: some View { Text(\"hi\") }\n}"
        assert detect_anti_pattern(code) == []

    def test_multiple_detected(self):
        code = "final class M: ObservableObject {}\nlet v = AnyView(Text(\"x\"))"
        found = detect_anti_pattern(code)
        assert {"legacy_wrappers", "anyview"}.issubset(found)


class TestReview:
    def test_review_classifies_and_detects(self):
        code = "final class M: ObservableObject {}\n@State private var vm = MyVM()"
        review = review_swiftui_code(code)
        assert review.area == AREA_STATE  # @state/@observable signal first
        assert "legacy_wrappers" in review.anti_patterns
        assert "viewmodel_as_state" in review.anti_patterns

    def test_review_navigation_area(self):
        code = "NavigationStack(path: $router.path) { HomeView() }"
        review = review_swiftui_code(code)
        assert review.area == AREA_NAVIGATION

    def test_review_clean_no_anti_patterns(self):
        review = review_swiftui_code("struct V: View {\n    var body: some View { Text(\"hi\") }\n}")
        assert review.anti_patterns == ()

    def test_review_frozen(self):
        review = review_swiftui_code("struct V: View {}")
        with pytest.raises(dataclasses.FrozenInstanceError):
            review.area = "changed"

    def test_idiom_present(self):
        review = review_swiftui_code("navigationstack navigationpath routing")
        assert review.idiom == select_idiom(review.area)


class TestFormatReview:
    def test_contains_sections(self):
        review = review_swiftui_code("struct V: View {}")
        text = format_review(review)
        assert "SwiftUI Pattern Review" in text
        assert "area:" in text
        assert "idiom:" in text

    def test_anti_patterns_none(self):
        text = format_review(review_swiftui_code("struct V: View {}"))
        assert "anti-patterns: none" in text

    def test_anti_patterns_listed(self):
        text = format_review(review_swiftui_code("final class M: ObservableObject {}"))
        assert "legacy_wrappers" in text


def test_swiftui_patterns_state_management_decision():
    import capri_runtime.swiftui_patterns as m
    r1 = m.swiftui_patterns_state_management_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.swiftui_patterns_state_management_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_swiftui_patterns_view_composition_decision():
    import capri_runtime.swiftui_patterns as m
    r1 = m.swiftui_patterns_view_composition_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.swiftui_patterns_view_composition_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_swiftui_patterns_navigation_decision():
    import capri_runtime.swiftui_patterns as m
    r1 = m.swiftui_patterns_navigation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.swiftui_patterns_navigation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_swiftui_patterns_performance_decision():
    import capri_runtime.swiftui_patterns as m
    r1 = m.swiftui_patterns_performance_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.swiftui_patterns_performance_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_swiftui_patterns_previews_decision():
    import capri_runtime.swiftui_patterns as m
    r1 = m.swiftui_patterns_previews_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.swiftui_patterns_previews_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_swiftui_patterns_environment_decision():
    import capri_runtime.swiftui_patterns as m
    r1 = m.swiftui_patterns_environment_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.swiftui_patterns_environment_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_swiftui_patterns_anti_legacy_wrappers_decision():
    import capri_runtime.swiftui_patterns as m
    r1 = m.swiftui_patterns_anti_legacy_wrappers_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.swiftui_patterns_anti_legacy_wrappers_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_swiftui_patterns_anti_async_in_body_decision():
    import capri_runtime.swiftui_patterns as m
    r1 = m.swiftui_patterns_anti_async_in_body_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.swiftui_patterns_anti_async_in_body_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_swiftui_patterns_anti_viewmodel_as_state_decision():
    import capri_runtime.swiftui_patterns as m
    r1 = m.swiftui_patterns_anti_viewmodel_as_state_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.swiftui_patterns_anti_viewmodel_as_state_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_swiftui_patterns_anti_anyview_decision():
    import capri_runtime.swiftui_patterns as m
    r1 = m.swiftui_patterns_anti_anyview_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.swiftui_patterns_anti_anyview_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_swiftui_patterns_anti_ignore_sendable_decision():
    import capri_runtime.swiftui_patterns as m
    r1 = m.swiftui_patterns_anti_ignore_sendable_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.swiftui_patterns_anti_ignore_sendable_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_swiftui_patterns_area_classify_decision():
    import capri_runtime.swiftui_patterns as m
    r1 = m.swiftui_patterns_area_classify_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.swiftui_patterns_area_classify_decision("")
    assert isinstance(r2, dict) and "reason" in r2
