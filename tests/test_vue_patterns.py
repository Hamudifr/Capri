"""Tests for the Vue.js 3 patterns core (S388)."""

import dataclasses

import pytest

from capri_runtime.vue_patterns import (
    AREA_COMPOSABLES,
    AREA_COMPONENT,
    AREA_NEW_APIS,
    AREA_NUXT,
    AREA_PERFORMANCE,
    AREA_ROUTER,
    AREA_STATE,
    AREA_STRUCTURE,
    AREA_TEMPLATE,
    AREA_TESTING,
    ANTI_PATTERNS,
    IDIOMS,
    PATTERN_AREAS,
    VueReview,
    classify_pattern_area,
    detect_anti_pattern,
    format_review,
    review_vue_code,
    select_idiom,
)


class TestClassifyPatternArea:
    def test_structure(self):
        assert classify_pattern_area("project structure layout file naming") == AREA_STRUCTURE

    def test_component(self):
        assert classify_pattern_area("component single-file component props emits") == AREA_COMPONENT

    def test_composables(self):
        assert classify_pattern_area("composable usedebounce reusable logic") == AREA_COMPOSABLES

    def test_state(self):
        assert classify_pattern_area("state management pinia store ref reactive") == AREA_STATE

    def test_router(self):
        assert classify_pattern_area("router route navigation guard beforeeach") == AREA_ROUTER

    def test_template(self):
        assert classify_pattern_area("template pattern v-if v-for v-model") == AREA_TEMPLATE

    def test_performance(self):
        assert classify_pattern_area("performance v-memo shallowref keepalive") == AREA_PERFORMANCE

    def test_testing(self):
        assert classify_pattern_area("testing vitest vue test utils e2e") == AREA_TESTING

    def test_nuxt(self):
        assert classify_pattern_area("nuxt auto-import useasyncdata usefetch") == AREA_NUXT

    def test_new_apis(self):
        assert classify_pattern_area("vue 3.5 usetemplateref onwatchercleanup useid") == AREA_NEW_APIS

    def test_shallowref_not_state(self):
        # "shallowref" must not be misclassified as state via the "ref" signal.
        assert classify_pattern_area("shallowref keepalive") == AREA_PERFORMANCE

    def test_usetemplateref_not_template(self):
        # "usetemplateref" must not be misclassified as template via "template".
        assert classify_pattern_area("usetemplateref") == AREA_NEW_APIS

    def test_default_is_component(self):
        assert classify_pattern_area("unrelated topic") == AREA_COMPONENT

    def test_case_insensitive_and_trims(self):
        assert classify_pattern_area("  PINIA store  ") == AREA_STATE


class TestIdioms:
    def test_every_area_has_idiom(self):
        assert set(IDIOMS) == set(PATTERN_AREAS)
        for area, idiom in IDIOMS.items():
            assert idiom

    def test_structure_idiom(self):
        assert "PascalCase" in select_idiom(AREA_STRUCTURE)

    def test_state_idiom(self):
        assert "Pinia" in select_idiom(AREA_STATE)

    def test_testing_idiom(self):
        assert "Vitest" in select_idiom(AREA_TESTING)

    def test_unknown_area_falls_back(self):
        assert select_idiom("bogus") == IDIOMS[AREA_COMPONENT]


class TestAntiPatterns:
    def test_registry_nonempty(self):
        assert len(ANTI_PATTERNS) >= 6

    def test_destructure_props(self):
        assert "destructure_props" in detect_anti_pattern("const { count } = defineProps<Props>();")

    def test_vif_vfor_same_element(self):
        assert "vif_vfor_same_element" in detect_anti_pattern('<div v-if="x" v-for="i in items">')

    def test_vfor_key_index(self):
        assert "vfor_key_index" in detect_anti_pattern('<div v-for="i in items" :key="index">')

    def test_vfor_key_id_not_flagged(self):
        code = '<div v-for="i in items" :key="i.id">'
        assert "vfor_key_index" not in detect_anti_pattern(code)

    def test_mutate_props(self):
        assert "mutate_props" in detect_anti_pattern("props.count = 1;")

    def test_vhtml_user_content(self):
        assert "vhtml_user_content" in detect_anti_pattern('<div v-html="userInput"></div>')

    def test_mixins(self):
        assert "mixins" in detect_anti_pattern("export default { mixins: [a] }")

    def test_options_api(self):
        assert "options_api" in detect_anti_pattern("export default { methods: { hi() {} } }")

    def test_watcher_without_cleanup(self):
        assert "watcher_without_cleanup" in detect_anti_pattern("watch(id, (v) => fetchData(v));")

    def test_watcher_with_cleanup_not_flagged(self):
        code = "watch(id, (v) => { const c = new AbortController(); onWatcherCleanup(() => c.abort()); });"
        assert "watcher_without_cleanup" not in detect_anti_pattern(code)

    def test_clean_code_has_none(self):
        code = "const props = defineProps<Props>();\n<div v-for=\"i in items\" :key=\"i.id\">"
        assert detect_anti_pattern(code) == []

    def test_multiple_detected(self):
        code = "const { count } = defineProps<Props>();\n<div v-html=\"x\"></div>"
        found = detect_anti_pattern(code)
        assert {"destructure_props", "vhtml_user_content"}.issubset(found)


class TestReview:
    def test_review_classifies_and_detects(self):
        code = "const { count } = defineProps<Props>();\n<div v-html=\"x\"></div>"
        review = review_vue_code(code)
        assert review.area == AREA_COMPONENT
        assert "destructure_props" in review.anti_patterns
        assert "vhtml_user_content" in review.anti_patterns

    def test_review_state_area(self):
        review = review_vue_code("const store = defineStore('cart', () => { const n = ref(0); })")
        assert review.area == AREA_STATE

    def test_review_clean_no_anti_patterns(self):
        review = review_vue_code("const props = defineProps<Props>();")
        assert review.anti_patterns == ()

    def test_review_frozen(self):
        review = review_vue_code("const props = defineProps<Props>();")
        with pytest.raises(dataclasses.FrozenInstanceError):
            review.area = "changed"

    def test_idiom_present(self):
        review = review_vue_code("pinia store ref reactive")
        assert review.idiom == select_idiom(review.area)


class TestFormatReview:
    def test_contains_sections(self):
        review = review_vue_code("const props = defineProps<Props>();")
        text = format_review(review)
        assert "Vue Pattern Review" in text
        assert "area:" in text
        assert "idiom:" in text

    def test_anti_patterns_none(self):
        text = format_review(review_vue_code("const props = defineProps<Props>();"))
        assert "anti-patterns: none" in text

    def test_anti_patterns_listed(self):
        text = format_review(review_vue_code("<div v-html=\"x\"></div>"))
        assert "vhtml_user_content" in text


def test_vue_area_structure_decision():
    import capri_runtime.vue_patterns as m
    assert m.vue_area_structure_decision(True)["ok"] is True
    assert m.vue_area_structure_decision(False)["ok"] is False


def test_vue_component_sfc_order_decision():
    import capri_runtime.vue_patterns as m
    assert m.vue_component_sfc_order_decision(True)["ordered"] is True
    assert m.vue_component_sfc_order_decision(False)["ordered"] is False


def test_vue_composable_naming_decision():
    import capri_runtime.vue_patterns as m
    assert m.vue_composable_naming_decision(True)["prefixed"] is True
    assert m.vue_composable_naming_decision(False)["prefixed"] is False


def test_vue_state_choice_decision():
    import capri_runtime.vue_patterns as m
    assert m.vue_state_choice_decision(True)["uses_pinia"] is True
    assert m.vue_state_choice_decision(False)["uses_pinia"] is False


def test_vue_router_lazy_decision():
    import capri_runtime.vue_patterns as m
    assert m.vue_router_lazy_decision(True)["lazy"] is True
    assert m.vue_router_lazy_decision(False)["lazy"] is False


def test_vue_template_key_decision():
    import capri_runtime.vue_patterns as m
    assert m.vue_template_key_decision(True)["stable"] is True
    assert m.vue_template_key_decision(False)["stable"] is False


def test_vue_performance_memo_decision():
    import capri_runtime.vue_patterns as m
    assert m.vue_performance_memo_decision(True)["optimized"] is True
    assert m.vue_performance_memo_decision(False)["optimized"] is False


def test_vue_testing_idiom_decision():
    import capri_runtime.vue_patterns as m
    assert m.vue_testing_idiom_decision(True)["vitest"] is True
    assert m.vue_testing_idiom_decision(False)["vitest"] is False


def test_vue_nuxt_data_decision():
    import capri_runtime.vue_patterns as m
    assert m.vue_nuxt_data_decision(True)["keyed"] is True
    assert m.vue_nuxt_data_decision(False)["keyed"] is False


def test_vue_vue35_api_decision():
    import capri_runtime.vue_patterns as m
    assert m.vue_vue35_api_decision(True)["modern"] is True
    assert m.vue_vue35_api_decision(False)["modern"] is False


def test_vue_anti_destructure_props_decision():
    import capri_runtime.vue_patterns as m
    assert m.vue_anti_destructure_props_decision(True)["safe"] is True
    assert m.vue_anti_destructure_props_decision(False)["safe"] is False


def test_vue_anti_vfor_key_index_decision():
    import capri_runtime.vue_patterns as m
    assert m.vue_anti_vfor_key_index_decision(False)["clean"] is True
    assert m.vue_anti_vfor_key_index_decision(True)["clean"] is False
