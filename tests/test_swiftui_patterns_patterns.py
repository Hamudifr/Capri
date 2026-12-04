"""Tests for swiftui_patterns_patterns."""

import pytest

from capri_runtime import swiftui_patterns_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_STATE, m.AREA_NAVIGATION, m.AREA_COMPOSITION,
        m.AREA_PERFORMANCE, m.AREA_PREVIEWS, m.AREA_ENVIRONMENT,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_STATE", "AREA_NAVIGATION", "AREA_COMPOSITION",
        "AREA_PERFORMANCE", "AREA_PREVIEWS", "AREA_ENVIRONMENT",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('State management selects @Observable view models and property wrappers.') == m.AREA_STATE
    assert m.classify_pattern_area('Navigation design builds type-safe NavigationStack paths and deep links.') == m.AREA_NAVIGATION
    assert m.classify_pattern_area('View composition extracts subviews and reuses styling with a ViewModifier.') == m.AREA_COMPOSITION
    assert m.classify_pattern_area('Performance optimization uses lazy containers and keeps work out of body.') == m.AREA_PERFORMANCE
    assert m.classify_pattern_area('Preview patterns build preview providers for fast iteration without a running app.') == m.AREA_PREVIEWS
    assert m.classify_pattern_area('Environment injection propagates dependencies through @Environment values.') == m.AREA_ENVIRONMENT


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_STATE) == m.IDIOMS[m.AREA_STATE]
    assert m.select_idiom(m.AREA_NAVIGATION) == m.IDIOMS[m.AREA_NAVIGATION]
    assert m.select_idiom(m.AREA_COMPOSITION) == m.IDIOMS[m.AREA_COMPOSITION]
    assert m.select_idiom(m.AREA_PERFORMANCE) == m.IDIOMS[m.AREA_PERFORMANCE]
    assert m.select_idiom(m.AREA_PREVIEWS) == m.IDIOMS[m.AREA_PREVIEWS]
    assert m.select_idiom(m.AREA_ENVIRONMENT) == m.IDIOMS[m.AREA_ENVIRONMENT]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('new code using ObservableObject with @Published', ['old_wrappers'])),
        (('async work placed directly in body or init', ['async_in_body'])),
        (('AnyView used to erase view types', ['any_view'])),
        (('list keyed by index instead of a stable identifier', ['index_keys'])),
        (('expensive computation performed directly inside body', ['expensive_body'])),
        (('view model held as state inside a child view that does not own the data', ['state_in_child'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == list(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('Adopt @Observable for new view models and migrate away from ObservableObject; Use a type-safe NavigationStack with explicit navigation paths; Extract subviews to limit invalidation and reuse styling with a ViewModifier; Use lazy containers for large collections and keep expensive work out of body; Build fast previews so view changes are iterated without a running app; Propagate dependencies through @Environment instead of passing them down') == []


def test_review_is_frozen_dataclass():
    review = m.review_swiftui_patterns_code('Adopt @Observable for new view models and migrate away from ObservableObject; Use a type-safe NavigationStack with explicit navigation paths; Extract subviews to limit invalidation and reuse styling with a ViewModifier; Use lazy containers for large collections and keep expensive work out of body; Build fast previews so view changes are iterated without a running app; Propagate dependencies through @Environment instead of passing them down')
    assert review.area == m.classify_pattern_area('Adopt @Observable for new view models and migrate away from ObservableObject; Use a type-safe NavigationStack with explicit navigation paths; Extract subviews to limit invalidation and reuse styling with a ViewModifier; Use lazy containers for large collections and keep expensive work out of body; Build fast previews so view changes are iterated without a running app; Propagate dependencies through @Environment instead of passing them down')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_swiftui_patterns_code('Adopt @Observable for new view models and migrate away from ObservableObject; Use a type-safe NavigationStack with explicit navigation paths; Extract subviews to limit invalidation and reuse styling with a ViewModifier; Use lazy containers for large collections and keep expensive work out of body; Build fast previews so view changes are iterated without a running app; Propagate dependencies through @Environment instead of passing them down')
    out = m.format_review(review)
    assert "# SwiftUI Patterns Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['new code using ObservableObject with @Published', 'async work placed directly in body or init', 'AnyView used to erase view types', 'list keyed by index instead of a stable identifier', 'expensive computation performed directly inside body', 'view model held as state inside a child view that does not own the data'])
    review = m.review_swiftui_patterns_code(code)
    assert set(review.anti_patterns) == {'any_view', 'state_in_child', 'index_keys', 'old_wrappers', 'async_in_body', 'expensive_body'}


def test_swiftui_patterns_patterns_state_management_decision():
    import capri_runtime.swiftui_patterns_patterns as m
    r1 = m.swiftui_patterns_patterns_state_management_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.swiftui_patterns_patterns_state_management_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_swiftui_patterns_patterns_navigation_design_decision():
    import capri_runtime.swiftui_patterns_patterns as m
    r1 = m.swiftui_patterns_patterns_navigation_design_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.swiftui_patterns_patterns_navigation_design_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_swiftui_patterns_patterns_view_composition_decision():
    import capri_runtime.swiftui_patterns_patterns as m
    r1 = m.swiftui_patterns_patterns_view_composition_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.swiftui_patterns_patterns_view_composition_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_swiftui_patterns_patterns_performance_optimization_decision():
    import capri_runtime.swiftui_patterns_patterns as m
    r1 = m.swiftui_patterns_patterns_performance_optimization_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.swiftui_patterns_patterns_performance_optimization_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_swiftui_patterns_patterns_preview_patterns_decision():
    import capri_runtime.swiftui_patterns_patterns as m
    r1 = m.swiftui_patterns_patterns_preview_patterns_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.swiftui_patterns_patterns_preview_patterns_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_swiftui_patterns_patterns_environment_injection_decision():
    import capri_runtime.swiftui_patterns_patterns as m
    r1 = m.swiftui_patterns_patterns_environment_injection_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.swiftui_patterns_patterns_environment_injection_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_swiftui_patterns_patterns_anti_old_wrappers_decision():
    import capri_runtime.swiftui_patterns_patterns as m
    r1 = m.swiftui_patterns_patterns_anti_old_wrappers_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.swiftui_patterns_patterns_anti_old_wrappers_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_swiftui_patterns_patterns_anti_async_in_body_decision():
    import capri_runtime.swiftui_patterns_patterns as m
    r1 = m.swiftui_patterns_patterns_anti_async_in_body_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.swiftui_patterns_patterns_anti_async_in_body_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_swiftui_patterns_patterns_anti_any_view_decision():
    import capri_runtime.swiftui_patterns_patterns as m
    r1 = m.swiftui_patterns_patterns_anti_any_view_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.swiftui_patterns_patterns_anti_any_view_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_swiftui_patterns_patterns_anti_index_keys_decision():
    import capri_runtime.swiftui_patterns_patterns as m
    r1 = m.swiftui_patterns_patterns_anti_index_keys_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.swiftui_patterns_patterns_anti_index_keys_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_swiftui_patterns_patterns_anti_expensive_body_decision():
    import capri_runtime.swiftui_patterns_patterns as m
    r1 = m.swiftui_patterns_patterns_anti_expensive_body_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.swiftui_patterns_patterns_anti_expensive_body_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_swiftui_patterns_patterns_anti_state_in_child_decision():
    import capri_runtime.swiftui_patterns_patterns as m
    r1 = m.swiftui_patterns_patterns_anti_state_in_child_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.swiftui_patterns_patterns_anti_state_in_child_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
