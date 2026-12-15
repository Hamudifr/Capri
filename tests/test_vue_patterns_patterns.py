"""Tests for vue_patterns_patterns."""

import pytest

from capri_runtime import vue_patterns_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_STRUCTURE, m.AREA_COMPONENTS, m.AREA_COMPOSABLES,
        m.AREA_STATE, m.AREA_ROUTER, m.AREA_REACTIVITY,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_STRUCTURE", "AREA_COMPONENTS", "AREA_COMPOSABLES",
        "AREA_STATE", "AREA_ROUTER", "AREA_REACTIVITY",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('Project structure uses a feature-first layout with PascalCase components and camelCase composables.') == m.AREA_STRUCTURE
    assert m.classify_pattern_area('Component architecture separates presentational components from container components.') == m.AREA_COMPONENTS
    assert m.classify_pattern_area('Composables build reusable Composition API logic with a reactivity scope.') == m.AREA_COMPOSABLES
    assert m.classify_pattern_area('State management models state in Pinia stores with explicit store definitions.') == m.AREA_STATE
    assert m.classify_pattern_area('Router navigation configures Vue Router with route-level page components.') == m.AREA_ROUTER
    assert m.classify_pattern_area('Reactivity patterns prefer ref over reactive and scope watchers with cleanup.') == m.AREA_REACTIVITY


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_STRUCTURE) == m.IDIOMS[m.AREA_STRUCTURE]
    assert m.select_idiom(m.AREA_COMPONENTS) == m.IDIOMS[m.AREA_COMPONENTS]
    assert m.select_idiom(m.AREA_COMPOSABLES) == m.IDIOMS[m.AREA_COMPOSABLES]
    assert m.select_idiom(m.AREA_STATE) == m.IDIOMS[m.AREA_STATE]
    assert m.select_idiom(m.AREA_ROUTER) == m.IDIOMS[m.AREA_ROUTER]
    assert m.select_idiom(m.AREA_REACTIVITY) == m.IDIOMS[m.AREA_REACTIVITY]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('props destructured losing reactivity on the component', ['destructured_props'])),
        (('component mutating its props directly', ['mutating_props'])),
        (('v-html rendered with unsanitized user content', ['vhtml_unsafe'])),
        (('mixins used in new Vue 3 components', ['mixins'])),
        (('reactive used for state that gets replaced entirely', ['reactive_replace'])),
        (('watcher set up without cleanup causing leaks', ['watcher_leak'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == list(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('Use a feature-first layout with PascalCase components and camelCase composables; Separate presentational components from container components; Build reusable composables that own their reactivity scope; Model state in Pinia stores with explicit store definitions; Configure Vue Router with route-level page components; Prefer ref over reactive for replaceable state and scope watchers') == []


def test_review_is_frozen_dataclass():
    review = m.review_vue_patterns_code('Use a feature-first layout with PascalCase components and camelCase composables; Separate presentational components from container components; Build reusable composables that own their reactivity scope; Model state in Pinia stores with explicit store definitions; Configure Vue Router with route-level page components; Prefer ref over reactive for replaceable state and scope watchers')
    assert review.area == m.classify_pattern_area('Use a feature-first layout with PascalCase components and camelCase composables; Separate presentational components from container components; Build reusable composables that own their reactivity scope; Model state in Pinia stores with explicit store definitions; Configure Vue Router with route-level page components; Prefer ref over reactive for replaceable state and scope watchers')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_vue_patterns_code('Use a feature-first layout with PascalCase components and camelCase composables; Separate presentational components from container components; Build reusable composables that own their reactivity scope; Model state in Pinia stores with explicit store definitions; Configure Vue Router with route-level page components; Prefer ref over reactive for replaceable state and scope watchers')
    out = m.format_review(review)
    assert "# Vue Patterns Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['props destructured losing reactivity on the component', 'component mutating its props directly', 'v-html rendered with unsanitized user content', 'mixins used in new Vue 3 components', 'reactive used for state that gets replaced entirely', 'watcher set up without cleanup causing leaks'])
    review = m.review_vue_patterns_code(code)
    assert set(review.anti_patterns) == {'watcher_leak', 'destructured_props', 'reactive_replace', 'vhtml_unsafe', 'mutating_props', 'mixins'}


def test_vue_patterns_patterns_project_structure_decision():
    import capri_runtime.vue_patterns_patterns as m
    r1 = m.vue_patterns_patterns_project_structure_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.vue_patterns_patterns_project_structure_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_vue_patterns_patterns_component_architecture_decision():
    import capri_runtime.vue_patterns_patterns as m
    r1 = m.vue_patterns_patterns_component_architecture_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.vue_patterns_patterns_component_architecture_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_vue_patterns_patterns_composables_decision():
    import capri_runtime.vue_patterns_patterns as m
    r1 = m.vue_patterns_patterns_composables_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.vue_patterns_patterns_composables_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_vue_patterns_patterns_state_management_decision():
    import capri_runtime.vue_patterns_patterns as m
    r1 = m.vue_patterns_patterns_state_management_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.vue_patterns_patterns_state_management_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_vue_patterns_patterns_router_navigation_decision():
    import capri_runtime.vue_patterns_patterns as m
    r1 = m.vue_patterns_patterns_router_navigation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.vue_patterns_patterns_router_navigation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_vue_patterns_patterns_reactivity_patterns_decision():
    import capri_runtime.vue_patterns_patterns as m
    r1 = m.vue_patterns_patterns_reactivity_patterns_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.vue_patterns_patterns_reactivity_patterns_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_vue_patterns_patterns_anti_destructured_props_decision():
    import capri_runtime.vue_patterns_patterns as m
    r1 = m.vue_patterns_patterns_anti_destructured_props_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.vue_patterns_patterns_anti_destructured_props_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_vue_patterns_patterns_anti_mutating_props_decision():
    import capri_runtime.vue_patterns_patterns as m
    r1 = m.vue_patterns_patterns_anti_mutating_props_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.vue_patterns_patterns_anti_mutating_props_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_vue_patterns_patterns_anti_vhtml_unsafe_decision():
    import capri_runtime.vue_patterns_patterns as m
    r1 = m.vue_patterns_patterns_anti_vhtml_unsafe_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.vue_patterns_patterns_anti_vhtml_unsafe_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_vue_patterns_patterns_anti_mixins_decision():
    import capri_runtime.vue_patterns_patterns as m
    r1 = m.vue_patterns_patterns_anti_mixins_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.vue_patterns_patterns_anti_mixins_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_vue_patterns_patterns_anti_reactive_replace_decision():
    import capri_runtime.vue_patterns_patterns as m
    r1 = m.vue_patterns_patterns_anti_reactive_replace_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.vue_patterns_patterns_anti_reactive_replace_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_vue_patterns_patterns_anti_watcher_leak_decision():
    import capri_runtime.vue_patterns_patterns as m
    r1 = m.vue_patterns_patterns_anti_watcher_leak_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.vue_patterns_patterns_anti_watcher_leak_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
