"""Tests for nuxt4_patterns_patterns."""

import pytest

from capri_runtime import nuxt4_patterns_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_HYDRATION, m.AREA_PERFORMANCE, m.AREA_ROUTES,
        m.AREA_LAZY, m.AREA_FETCH, m.AREA_SSR,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_HYDRATION", "AREA_PERFORMANCE", "AREA_ROUTES",
        "AREA_LAZY", "AREA_FETCH", "AREA_SSR",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('Hydration safety ensures hydration safety with consistent server and client output.') == m.AREA_HYDRATION
    assert m.classify_pattern_area('Performance optimizes performance with lazy loading and code splitting.') == m.AREA_PERFORMANCE
    assert m.classify_pattern_area('Route rules configure route rules for proxy and redirects.') == m.AREA_ROUTES
    assert m.classify_pattern_area('Lazy loading uses lazy loading for components and routes.') == m.AREA_LAZY
    assert m.classify_pattern_area('Data fetching fetches data SSR-safely with useFetch and useAsyncData.') == m.AREA_FETCH
    assert m.classify_pattern_area('SSR safety uses SSR-safe patterns and client-only guards.') == m.AREA_SSR


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_HYDRATION) == m.IDIOMS[m.AREA_HYDRATION]
    assert m.select_idiom(m.AREA_PERFORMANCE) == m.IDIOMS[m.AREA_PERFORMANCE]
    assert m.select_idiom(m.AREA_ROUTES) == m.IDIOMS[m.AREA_ROUTES]
    assert m.select_idiom(m.AREA_LAZY) == m.IDIOMS[m.AREA_LAZY]
    assert m.select_idiom(m.AREA_FETCH) == m.IDIOMS[m.AREA_FETCH]
    assert m.select_idiom(m.AREA_SSR) == m.IDIOMS[m.AREA_SSR]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('hydration mismatches between server and client output', ['hydration_mismatch'])),
        (('heavy components loaded eagerly without lazy loading', ['missing_lazy'])),
        (('data fetched unsafely causing ssr issues', ['unsafe_fetch'])),
        (('client-only code executed during server-side rendering', ['client_only_ssr'])),
        (('route rules not configured for proxy or redirects', ['missing_route_rules'])),
        (('bundle unoptimized without code splitting or lazy loading', ['no_bundle_opt'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == list(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('Nuxt 4 ensures hydration safety, optimizes performance with lazy loading, configures route rules, loads components lazily, fetches data SSR-safely with useFetch, and uses client-only guards.') == []


def test_review_is_frozen_dataclass():
    review = m.review_nuxt4_patterns_code('Nuxt 4 ensures hydration safety, optimizes performance with lazy loading, configures route rules, loads components lazily, fetches data SSR-safely with useFetch, and uses client-only guards.')
    assert review.area == m.classify_pattern_area('Nuxt 4 ensures hydration safety, optimizes performance with lazy loading, configures route rules, loads components lazily, fetches data SSR-safely with useFetch, and uses client-only guards.')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_nuxt4_patterns_code('Nuxt 4 ensures hydration safety, optimizes performance with lazy loading, configures route rules, loads components lazily, fetches data SSR-safely with useFetch, and uses client-only guards.')
    out = m.format_review(review)
    assert "# Nuxt4 Patterns Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['hydration mismatches between server and client output', 'heavy components loaded eagerly without lazy loading', 'data fetched unsafely causing ssr issues', 'client-only code executed during server-side rendering', 'route rules not configured for proxy or redirects', 'bundle unoptimized without code splitting or lazy loading'])
    review = m.review_nuxt4_patterns_code(code)
    assert set(review.anti_patterns) == {'missing_lazy', 'missing_route_rules', 'no_bundle_opt', 'client_only_ssr', 'unsafe_fetch', 'hydration_mismatch'}


def test_nuxt4_patterns_patterns_hydration_safety_decision():
    import capri_runtime.nuxt4_patterns_patterns as m
    r1 = m.nuxt4_patterns_patterns_hydration_safety_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nuxt4_patterns_patterns_hydration_safety_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_nuxt4_patterns_patterns_performance_decision():
    import capri_runtime.nuxt4_patterns_patterns as m
    r1 = m.nuxt4_patterns_patterns_performance_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nuxt4_patterns_patterns_performance_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_nuxt4_patterns_patterns_route_rules_decision():
    import capri_runtime.nuxt4_patterns_patterns as m
    r1 = m.nuxt4_patterns_patterns_route_rules_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nuxt4_patterns_patterns_route_rules_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_nuxt4_patterns_patterns_lazy_loading_decision():
    import capri_runtime.nuxt4_patterns_patterns as m
    r1 = m.nuxt4_patterns_patterns_lazy_loading_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nuxt4_patterns_patterns_lazy_loading_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_nuxt4_patterns_patterns_data_fetching_decision():
    import capri_runtime.nuxt4_patterns_patterns as m
    r1 = m.nuxt4_patterns_patterns_data_fetching_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nuxt4_patterns_patterns_data_fetching_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_nuxt4_patterns_patterns_ssr_safety_decision():
    import capri_runtime.nuxt4_patterns_patterns as m
    r1 = m.nuxt4_patterns_patterns_ssr_safety_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nuxt4_patterns_patterns_ssr_safety_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_nuxt4_patterns_patterns_anti_hydration_mismatch_decision():
    import capri_runtime.nuxt4_patterns_patterns as m
    r1 = m.nuxt4_patterns_patterns_anti_hydration_mismatch_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nuxt4_patterns_patterns_anti_hydration_mismatch_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_nuxt4_patterns_patterns_anti_missing_lazy_decision():
    import capri_runtime.nuxt4_patterns_patterns as m
    r1 = m.nuxt4_patterns_patterns_anti_missing_lazy_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nuxt4_patterns_patterns_anti_missing_lazy_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_nuxt4_patterns_patterns_anti_unsafe_fetch_decision():
    import capri_runtime.nuxt4_patterns_patterns as m
    r1 = m.nuxt4_patterns_patterns_anti_unsafe_fetch_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nuxt4_patterns_patterns_anti_unsafe_fetch_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_nuxt4_patterns_patterns_anti_client_only_ssr_decision():
    import capri_runtime.nuxt4_patterns_patterns as m
    r1 = m.nuxt4_patterns_patterns_anti_client_only_ssr_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nuxt4_patterns_patterns_anti_client_only_ssr_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_nuxt4_patterns_patterns_anti_missing_route_rules_decision():
    import capri_runtime.nuxt4_patterns_patterns as m
    r1 = m.nuxt4_patterns_patterns_anti_missing_route_rules_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nuxt4_patterns_patterns_anti_missing_route_rules_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_nuxt4_patterns_patterns_anti_no_bundle_opt_decision():
    import capri_runtime.nuxt4_patterns_patterns as m
    r1 = m.nuxt4_patterns_patterns_anti_no_bundle_opt_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nuxt4_patterns_patterns_anti_no_bundle_opt_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
