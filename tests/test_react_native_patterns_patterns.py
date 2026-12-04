"""Tests for react_native_patterns_patterns."""

import pytest

from capri_runtime import react_native_patterns_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_NAV, m.AREA_STATE, m.AREA_DATA,
        m.AREA_LISTS, m.AREA_STYLING, m.AREA_NATIVE,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_NAV", "AREA_STATE", "AREA_DATA",
        "AREA_LISTS", "AREA_STYLING", "AREA_NATIVE",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('Navigation uses Expo Router with validated route params.') == m.AREA_NAV
    assert m.classify_pattern_area('State separation keeps server state and client state in separate homes.') == m.AREA_STATE
    assert m.classify_pattern_area('Data fetching uses TanStack Query with Zod validation.') == m.AREA_DATA
    assert m.classify_pattern_area('Lists performance virtualizes lists with FlatList.') == m.AREA_LISTS
    assert m.classify_pattern_area('Styling system picks StyleSheet or NativeWind once.') == m.AREA_STYLING
    assert m.classify_pattern_area('Native APIs use expo modules and secure store.') == m.AREA_NATIVE


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_NAV) == m.IDIOMS[m.AREA_NAV]
    assert m.select_idiom(m.AREA_STATE) == m.IDIOMS[m.AREA_STATE]
    assert m.select_idiom(m.AREA_DATA) == m.IDIOMS[m.AREA_DATA]
    assert m.select_idiom(m.AREA_LISTS) == m.IDIOMS[m.AREA_LISTS]
    assert m.select_idiom(m.AREA_STYLING) == m.IDIOMS[m.AREA_STYLING]
    assert m.select_idiom(m.AREA_NATIVE) == m.IDIOMS[m.AREA_NATIVE]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('web dom patterns like div and url state used in react native', ['web_patterns_in_rn'])),
        (('route params used without validation', ['unvalidated_params'])),
        (('server data duplicated into client state stores', ['duplicated_server_state'])),
        (('data fetching performed inside use effect instead of a cache library', ['effect_fetching'])),
        (('large arrays mapped inside a scrollview instead of virtualized', ['map_in_scrollview'])),
        (('inline style objects built in jsx on hot paths', ['inline_style_objects'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == list(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('Keep route files thin and validate route params with Zod before use; Give each state concern its own home and avoid duplicating server data in client stores; Fetch with a cache library and validate responses with Zod at the boundary; Virtualize long lists with FlatList or FlashList and memoize render items; Pick one styling system and use StyleSheet.create or utility classes consistently; Use expo modules for device APIs and expo-secure-store for secrets') == []


def test_review_is_frozen_dataclass():
    review = m.review_react_native_patterns_code('Keep route files thin and validate route params with Zod before use; Give each state concern its own home and avoid duplicating server data in client stores; Fetch with a cache library and validate responses with Zod at the boundary; Virtualize long lists with FlatList or FlashList and memoize render items; Pick one styling system and use StyleSheet.create or utility classes consistently; Use expo modules for device APIs and expo-secure-store for secrets')
    assert review.area == m.classify_pattern_area('Keep route files thin and validate route params with Zod before use; Give each state concern its own home and avoid duplicating server data in client stores; Fetch with a cache library and validate responses with Zod at the boundary; Virtualize long lists with FlatList or FlashList and memoize render items; Pick one styling system and use StyleSheet.create or utility classes consistently; Use expo modules for device APIs and expo-secure-store for secrets')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_react_native_patterns_code('Keep route files thin and validate route params with Zod before use; Give each state concern its own home and avoid duplicating server data in client stores; Fetch with a cache library and validate responses with Zod at the boundary; Virtualize long lists with FlatList or FlashList and memoize render items; Pick one styling system and use StyleSheet.create or utility classes consistently; Use expo modules for device APIs and expo-secure-store for secrets')
    out = m.format_review(review)
    assert "# React Native Patterns Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['web dom patterns like div and url state used in react native', 'route params used without validation', 'server data duplicated into client state stores', 'data fetching performed inside use effect instead of a cache library', 'large arrays mapped inside a scrollview instead of virtualized', 'inline style objects built in jsx on hot paths'])
    review = m.review_react_native_patterns_code(code)
    assert set(review.anti_patterns) == {'unvalidated_params', 'effect_fetching', 'map_in_scrollview', 'web_patterns_in_rn', 'inline_style_objects', 'duplicated_server_state'}


def test_react_native_patterns_patterns_navigation_decision():
    import capri_runtime.react_native_patterns_patterns as m
    r1 = m.react_native_patterns_patterns_navigation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.react_native_patterns_patterns_navigation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_react_native_patterns_patterns_state_separation_decision():
    import capri_runtime.react_native_patterns_patterns as m
    r1 = m.react_native_patterns_patterns_state_separation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.react_native_patterns_patterns_state_separation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_react_native_patterns_patterns_data_fetching_decision():
    import capri_runtime.react_native_patterns_patterns as m
    r1 = m.react_native_patterns_patterns_data_fetching_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.react_native_patterns_patterns_data_fetching_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_react_native_patterns_patterns_lists_performance_decision():
    import capri_runtime.react_native_patterns_patterns as m
    r1 = m.react_native_patterns_patterns_lists_performance_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.react_native_patterns_patterns_lists_performance_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_react_native_patterns_patterns_styling_system_decision():
    import capri_runtime.react_native_patterns_patterns as m
    r1 = m.react_native_patterns_patterns_styling_system_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.react_native_patterns_patterns_styling_system_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_react_native_patterns_patterns_native_apis_decision():
    import capri_runtime.react_native_patterns_patterns as m
    r1 = m.react_native_patterns_patterns_native_apis_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.react_native_patterns_patterns_native_apis_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_react_native_patterns_patterns_anti_web_patterns_in_rn_decision():
    import capri_runtime.react_native_patterns_patterns as m
    r1 = m.react_native_patterns_patterns_anti_web_patterns_in_rn_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.react_native_patterns_patterns_anti_web_patterns_in_rn_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_react_native_patterns_patterns_anti_unvalidated_params_decision():
    import capri_runtime.react_native_patterns_patterns as m
    r1 = m.react_native_patterns_patterns_anti_unvalidated_params_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.react_native_patterns_patterns_anti_unvalidated_params_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_react_native_patterns_patterns_anti_duplicated_server_state_decision():
    import capri_runtime.react_native_patterns_patterns as m
    r1 = m.react_native_patterns_patterns_anti_duplicated_server_state_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.react_native_patterns_patterns_anti_duplicated_server_state_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_react_native_patterns_patterns_anti_effect_fetching_decision():
    import capri_runtime.react_native_patterns_patterns as m
    r1 = m.react_native_patterns_patterns_anti_effect_fetching_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.react_native_patterns_patterns_anti_effect_fetching_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_react_native_patterns_patterns_anti_map_in_scrollview_decision():
    import capri_runtime.react_native_patterns_patterns as m
    r1 = m.react_native_patterns_patterns_anti_map_in_scrollview_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.react_native_patterns_patterns_anti_map_in_scrollview_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_react_native_patterns_patterns_anti_inline_style_objects_decision():
    import capri_runtime.react_native_patterns_patterns as m
    r1 = m.react_native_patterns_patterns_anti_inline_style_objects_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.react_native_patterns_patterns_anti_inline_style_objects_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
