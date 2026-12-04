import dataclasses

import pytest

from capri_runtime.nuxt4_patterns import (
    AREA_HYDRATION, AREA_DATA_FETCHING, AREA_ROUTE_RULES, AREA_LAZY_LOADING, AREA_REVIEW,
    PATTERN_AREAS, IDIOMS, ANTI_PATTERNS,
    classify_pattern_area, select_idiom, detect_anti_pattern,
    Nuxt4Review, review_nuxt4_code, format_review,
)


class TestClassifyPatternArea:
    def test_all_areas_represented(self):
        assert len(PATTERN_AREAS) == 5
        assert set(PATTERN_AREAS) == {
            AREA_HYDRATION, AREA_DATA_FETCHING, AREA_ROUTE_RULES,
            AREA_LAZY_LOADING, AREA_REVIEW,
        }

    def test_hydration(self):
        assert classify_pattern_area("hydration hydration mismatch ssr-safe first render deterministic render client-only") == AREA_HYDRATION

    def test_data_fetching(self):
        assert classify_pattern_area("data fetching usefetch useasyncdata $fetch ssr-safe data payload") == AREA_DATA_FETCHING

    def test_route_rules(self):
        assert classify_pattern_area("route rules routerules prerender swr isr nuxt.config") == AREA_ROUTE_RULES

    def test_lazy_loading(self):
        assert classify_pattern_area("lazy loading lazy hydration lazy-load lazyload code-split lazy-hydrate") == AREA_LAZY_LOADING

    def test_review(self):
        assert classify_pattern_area("review checklist review audit checklist") == AREA_REVIEW

    def test_default_hydration(self):
        assert classify_pattern_area("some unrelated topic") == AREA_HYDRATION


class TestIdioms:
    def test_all_areas_have_idioms(self):
        for area in PATTERN_AREAS:
            assert area in IDIOMS
            assert IDIOMS[area]

    def test_hydration_idiom(self):
        assert "deterministic" in select_idiom(AREA_HYDRATION)

    def test_data_fetching_idiom(self):
        assert "useFetch" in select_idiom(AREA_DATA_FETCHING)

    def test_unknown_area_defaults(self):
        assert select_idiom("bogus") == IDIOMS[AREA_HYDRATION]


class TestAntiPatterns:
    def test_all_anti_patterns_registered(self):
        assert set(ANTI_PATTERNS) == {
            "non_deterministic_ssr", "browser_api_in_ssr",
            "fullpath_drives_ssr_markup", "ssr_false_default_fix",
            "top_level_fetch_instead_of_usefetch", "missing_stable_key",
            "side_effects_in_handler",
        }

    def test_clean_code_no_anti_patterns(self):
        code = (
            'const { data } = await useFetch("/api/articles", { lazy: true })\n'
            'onMounted(() => { const v = localStorage.getItem("x") }) // client only\n'
        )
        assert detect_anti_pattern(code) == []

    def test_non_deterministic_ssr(self):
        code = 'const t = Date.now() // ssr render\n'
        assert "non_deterministic_ssr" in detect_anti_pattern(code)

    def test_client_timer_not_flagged(self):
        code = 'const t = Date.now() // client timer\n'
        assert "non_deterministic_ssr" not in detect_anti_pattern(code)

    def test_browser_api_in_ssr(self):
        code = 'const v = localStorage.getItem("x") // ssr render\n'
        assert "browser_api_in_ssr" in detect_anti_pattern(code)

    def test_client_only_storage_not_flagged(self):
        code = 'const v = localStorage.getItem("x") // client only\n'
        assert "browser_api_in_ssr" not in detect_anti_pattern(code)

    def test_fullpath_drives_ssr_markup(self):
        code = 'const link = route.fullPath // ssr render\n'
        assert "fullpath_drives_ssr_markup" in detect_anti_pattern(code)

    def test_fullpath_in_onmounted_not_flagged(self):
        code = 'onMounted(() => { const link = route.fullPath })\n'
        assert "fullpath_drives_ssr_markup" not in detect_anti_pattern(code)

    def test_ssr_false_default_fix(self):
        code = '// fix the hydration mismatch with ssr: false\n'
        assert "ssr_false_default_fix" in detect_anti_pattern(code)

    def test_ssr_false_browser_only_not_flagged(self):
        code = '// truly browser-only area with ssr: false\n'
        assert "ssr_false_default_fix" not in detect_anti_pattern(code)

    def test_top_level_fetch_instead_of_usefetch(self):
        code = 'const data = $fetch("/api/users") // page data\n'
        assert "top_level_fetch_instead_of_usefetch" in detect_anti_pattern(code)

    def test_usefetch_not_flagged(self):
        code = 'const { data } = await useFetch("/api/users")\n'
        assert "top_level_fetch_instead_of_usefetch" not in detect_anti_pattern(code)

    def test_missing_stable_key(self):
        code = 'await useAsyncData(() => $fetch("/api/x"))\n'
        assert "missing_stable_key" in detect_anti_pattern(code)

    def test_stable_key_not_flagged(self):
        code = 'await useAsyncData("article:" + slug, () => $fetch("/api/x"))\n'
        assert "missing_stable_key" not in detect_anti_pattern(code)

    def test_side_effects_in_handler(self):
        code = 'await useAsyncData(() => { console.log("x"); return $fetch("/api/x") })\n'
        assert "side_effects_in_handler" in detect_anti_pattern(code)

    def test_pure_handler_not_flagged(self):
        code = 'await useAsyncData("k", () => $fetch("/api/x"))\n'
        assert "side_effects_in_handler" not in detect_anti_pattern(code)


class TestReview:
    def test_review_detects(self):
        code = (
            'const t = Date.now() // ssr render\n'
            'const v = localStorage.getItem("x") // ssr render\n'
            'const link = route.fullPath // ssr render\n'
        )
        review = review_nuxt4_code(code)
        assert "non_deterministic_ssr" in review.anti_patterns
        assert "browser_api_in_ssr" in review.anti_patterns
        assert "fullpath_drives_ssr_markup" in review.anti_patterns

    def test_review_clean(self):
        code = (
            'const { data } = await useFetch("/api/articles", { lazy: true })\n'
            'onMounted(() => { const v = localStorage.getItem("x") }) // client only\n'
        )
        review = review_nuxt4_code(code)
        assert review.anti_patterns == ()
        assert review.idiom

    def test_review_is_frozen(self):
        review = review_nuxt4_code("data fetching usefetch")
        with pytest.raises(dataclasses.FrozenInstanceError):
            review.area = "changed"

    def test_review_classifies_route_rules(self):
        review = review_nuxt4_code("route rules routerules prerender swr isr nuxt.config")
        assert review.area == AREA_ROUTE_RULES
        assert review.idiom


class TestFormatReview:
    def test_format_review(self):
        review = Nuxt4Review(
            area=AREA_LAZY_LOADING,
            anti_patterns=("missing_stable_key",),
            idiom="Use the Lazy prefix and lazy hydration for non-critical components",
        )
        text = format_review(review)
        assert "Nuxt 4 Pattern Review" in text
        assert "lazy_loading" in text
        assert "missing_stable_key" in text
        assert "Lazy prefix" in text

    def test_format_review_no_anti_patterns(self):
        review = Nuxt4Review(
            area=AREA_REVIEW,
            anti_patterns=(),
            idiom="Check first SSR render, page data fetching, lazy loading, and route rules",
        )
        text = format_review(review)
        assert "anti-patterns: none" in text
        assert "route rules" in text


def test_nuxt4_patterns_hydration_safety_decision():
    import capri_runtime.nuxt4_patterns as m
    r1 = m.nuxt4_patterns_hydration_safety_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nuxt4_patterns_hydration_safety_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_nuxt4_patterns_data_fetching_decision():
    import capri_runtime.nuxt4_patterns as m
    r1 = m.nuxt4_patterns_data_fetching_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nuxt4_patterns_data_fetching_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_nuxt4_patterns_route_rules_decision():
    import capri_runtime.nuxt4_patterns as m
    r1 = m.nuxt4_patterns_route_rules_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nuxt4_patterns_route_rules_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_nuxt4_patterns_lazy_loading_decision():
    import capri_runtime.nuxt4_patterns as m
    r1 = m.nuxt4_patterns_lazy_loading_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nuxt4_patterns_lazy_loading_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_nuxt4_patterns_review_checklist_decision():
    import capri_runtime.nuxt4_patterns as m
    r1 = m.nuxt4_patterns_review_checklist_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nuxt4_patterns_review_checklist_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_nuxt4_patterns_anti_non_deterministic_ssr_decision():
    import capri_runtime.nuxt4_patterns as m
    r1 = m.nuxt4_patterns_anti_non_deterministic_ssr_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nuxt4_patterns_anti_non_deterministic_ssr_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_nuxt4_patterns_anti_browser_api_in_ssr_decision():
    import capri_runtime.nuxt4_patterns as m
    r1 = m.nuxt4_patterns_anti_browser_api_in_ssr_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nuxt4_patterns_anti_browser_api_in_ssr_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_nuxt4_patterns_anti_fullpath_drives_ssr_markup_decision():
    import capri_runtime.nuxt4_patterns as m
    r1 = m.nuxt4_patterns_anti_fullpath_drives_ssr_markup_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nuxt4_patterns_anti_fullpath_drives_ssr_markup_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_nuxt4_patterns_anti_ssr_false_default_fix_decision():
    import capri_runtime.nuxt4_patterns as m
    r1 = m.nuxt4_patterns_anti_ssr_false_default_fix_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nuxt4_patterns_anti_ssr_false_default_fix_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_nuxt4_patterns_anti_top_level_fetch_instead_of_usefetch_decision():
    import capri_runtime.nuxt4_patterns as m
    r1 = m.nuxt4_patterns_anti_top_level_fetch_instead_of_usefetch_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nuxt4_patterns_anti_top_level_fetch_instead_of_usefetch_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_nuxt4_patterns_anti_missing_stable_key_decision():
    import capri_runtime.nuxt4_patterns as m
    r1 = m.nuxt4_patterns_anti_missing_stable_key_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nuxt4_patterns_anti_missing_stable_key_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_nuxt4_patterns_anti_side_effects_in_handler_decision():
    import capri_runtime.nuxt4_patterns as m
    r1 = m.nuxt4_patterns_anti_side_effects_in_handler_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nuxt4_patterns_anti_side_effects_in_handler_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
