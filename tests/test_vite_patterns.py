"""Tests for the Vite build-tool patterns core (S389)."""

import dataclasses

import pytest

from capri_runtime.vite_patterns import (
    AREA_BUILD,
    AREA_CONFIG,
    AREA_ENV,
    AREA_HMR,
    AREA_LIB,
    AREA_OPTDEPS,
    AREA_PERFORMANCE,
    AREA_PITFALLS,
    AREA_PLUGINS,
    AREA_PROXY,
    AREA_SECURITY,
    AREA_SSR,
    ANTI_PATTERNS,
    IDIOMS,
    PATTERN_AREAS,
    ViteReview,
    classify_pattern_area,
    detect_anti_pattern,
    format_review,
    review_vite_code,
    select_idiom,
)


class TestClassifyPatternArea:
    def test_config(self):
        assert classify_pattern_area("vite.config defineconfig resolve.alias") == AREA_CONFIG

    def test_plugins(self):
        assert classify_pattern_area("plugin vite-plugin hooks virtual module") == AREA_PLUGINS

    def test_hmr(self):
        assert classify_pattern_area("hmr import.meta.hot hot.data dispose") == AREA_HMR

    def test_env(self):
        assert classify_pattern_area("environment variable .env vite_ loadenv") == AREA_ENV

    def test_proxy(self):
        assert classify_pattern_area("proxy server.proxy changeorigin rewrite") == AREA_PROXY

    def test_build(self):
        assert classify_pattern_area("build manualchunks minify sourcemap") == AREA_BUILD

    def test_lib(self):
        assert classify_pattern_area("library mode build.lib npm package") == AREA_LIB

    def test_lib_not_build(self):
        # "build.lib" must not be misclassified as build via the "build" signal.
        assert classify_pattern_area("build.lib fileName formats") == AREA_LIB

    def test_ssr(self):
        assert classify_pattern_area("ssr ssr.external noexternal createServer") == AREA_SSR

    def test_optdeps(self):
        assert classify_pattern_area("pre-bundling optimizedeps cjs interop") == AREA_OPTDEPS

    def test_performance(self):
        assert classify_pattern_area("performance barrel file warmup profiling") == AREA_PERFORMANCE

    def test_security(self):
        assert classify_pattern_area("security secret source map leak gitignore") == AREA_SECURITY

    def test_pitfalls(self):
        assert classify_pattern_area("pitfall stale chunk docker container monorepo") == AREA_PITFALLS

    def test_stale_chunk_not_build(self):
        # "stale chunk" must not be misclassified as build via the "chunk" signal.
        assert classify_pattern_area("stale chunk") == AREA_PITFALLS

    def test_default_is_config(self):
        assert classify_pattern_area("unrelated topic") == AREA_CONFIG

    def test_case_insensitive_and_trims(self):
        assert classify_pattern_area("  HMR hot.data  ") == AREA_HMR


class TestIdioms:
    def test_every_area_has_idiom(self):
        assert set(IDIOMS) == set(PATTERN_AREAS)
        for area, idiom in IDIOMS.items():
            assert idiom

    def test_config_idiom(self):
        assert "defineConfig" in select_idiom(AREA_CONFIG)

    def test_env_idiom(self):
        assert "VITE_" in select_idiom(AREA_ENV)

    def test_lib_idiom(self):
        assert "build.lib" in select_idiom(AREA_LIB)

    def test_unknown_area_falls_back(self):
        assert select_idiom("bogus") == IDIOMS[AREA_CONFIG]


class TestAntiPatterns:
    def test_registry_nonempty(self):
        assert len(ANTI_PATTERNS) >= 5

    def test_empty_envprefix(self):
        assert "empty_envprefix" in detect_anti_pattern("envPrefix: ''")

    def test_require_in_esm(self):
        assert "require_in_esm" in detect_anti_pattern("const lib = require('some-lib');")

    def test_chunk_per_package(self):
        code = "manualChunks(id) { return id.split('node_modules/')[1]; }"
        assert "chunk_per_package" in detect_anti_pattern(code)

    def test_missing_peer_external(self):
        code = "build: { lib: { entry: 'src/index.ts' } }"
        assert "missing_peer_external" in detect_anti_pattern(code)

    def test_peer_external_present_not_flagged(self):
        code = "build: { lib: { entry: 'src/index.ts' } }\nexternal: ['react']"
        assert "missing_peer_external" not in detect_anti_pattern(code)

    def test_deprecated_esbuild_minify(self):
        assert "deprecated_esbuild_minify" in detect_anti_pattern("minify: 'esbuild'")

    def test_reassign_hot_data(self):
        assert "reassign_hot_data" in detect_anti_pattern("import.meta.hot.data = { count: 0 };")

    def test_clean_config_has_none(self):
        code = "export default defineConfig({ plugins: [react()] });\nserver: { host: true }"
        assert detect_anti_pattern(code) == []

    def test_multiple_detected(self):
        code = "envPrefix: ''\nminify: 'esbuild'"
        found = detect_anti_pattern(code)
        assert {"empty_envprefix", "deprecated_esbuild_minify"}.issubset(found)


class TestReview:
    def test_review_classifies_and_detects(self):
        code = "envPrefix: ''\nminify: 'esbuild'"
        review = review_vite_code(code)
        # "minify" is a build signal (checked before the config default).
        assert review.area == AREA_BUILD
        assert "empty_envprefix" in review.anti_patterns
        assert "deprecated_esbuild_minify" in review.anti_patterns

    def test_review_env_area(self):
        review = review_vite_code("loadEnv(mode, process.cwd(), ['VITE_'])")
        assert review.area == AREA_ENV

    def test_review_clean_no_anti_patterns(self):
        review = review_vite_code("export default defineConfig({ plugins: [] });")
        assert review.anti_patterns == ()

    def test_review_frozen(self):
        review = review_vite_code("export default defineConfig({});")
        with pytest.raises(dataclasses.FrozenInstanceError):
            review.area = "changed"

    def test_idiom_present(self):
        review = review_vite_code("hmr import.meta.hot hot.data")
        assert review.idiom == select_idiom(review.area)


class TestFormatReview:
    def test_contains_sections(self):
        review = review_vite_code("export default defineConfig({});")
        text = format_review(review)
        assert "Vite Pattern Review" in text
        assert "area:" in text
        assert "idiom:" in text

    def test_anti_patterns_none(self):
        text = format_review(review_vite_code("export default defineConfig({});"))
        assert "anti-patterns: none" in text

    def test_anti_patterns_listed(self):
        text = format_review(review_vite_code("envPrefix: ''"))
        assert "empty_envprefix" in text


def test_vite_config_decision():
    import capri_runtime.vite_patterns as m
    assert m.vite_config_decision(True)["configured"] is True
    assert m.vite_config_decision(False)["configured"] is False


def test_vite_plugin_choice_decision():
    import capri_runtime.vite_patterns as m
    assert m.vite_plugin_choice_decision(True)["official"] is True
    assert m.vite_plugin_choice_decision(False)["official"] is False


def test_vite_hmr_decision():
    import capri_runtime.vite_patterns as m
    assert m.vite_hmr_decision(True)["hmr"] is True
    assert m.vite_hmr_decision(False)["hmr"] is False


def test_vite_env_prefix_decision():
    import capri_runtime.vite_patterns as m
    assert m.vite_env_prefix_decision(True)["prefixed"] is True
    assert m.vite_env_prefix_decision(False)["prefixed"] is False


def test_vite_proxy_decision():
    import capri_runtime.vite_patterns as m
    assert m.vite_proxy_decision(True)["proxied"] is True
    assert m.vite_proxy_decision(False)["proxied"] is False


def test_vite_build_optimization_decision():
    import capri_runtime.vite_patterns as m
    assert m.vite_build_optimization_decision(True)["optimized"] is True
    assert m.vite_build_optimization_decision(False)["optimized"] is False


def test_vite_library_mode_decision():
    import capri_runtime.vite_patterns as m
    assert m.vite_library_mode_decision(True)["library"] is True
    assert m.vite_library_mode_decision(False)["library"] is False


def test_vite_ssr_externals_decision():
    import capri_runtime.vite_patterns as m
    assert m.vite_ssr_externals_decision(True)["externalized"] is True
    assert m.vite_ssr_externals_decision(False)["externalized"] is False


def test_vite_dependency_prebundle_decision():
    import capri_runtime.vite_patterns as m
    assert m.vite_dependency_prebundle_decision(True)["prebundled"] is True
    assert m.vite_dependency_prebundle_decision(False)["prebundled"] is False


def test_vite_performance_decision():
    import capri_runtime.vite_patterns as m
    assert m.vite_performance_decision(True)["perf"] is True
    assert m.vite_performance_decision(False)["perf"] is False


def test_vite_security_decision():
    import capri_runtime.vite_patterns as m
    assert m.vite_security_decision(True)["secure"] is True
    assert m.vite_security_decision(False)["secure"] is False


def test_vite_anti_require_esm_decision():
    import capri_runtime.vite_patterns as m
    assert m.vite_anti_require_esm_decision(True)["clean"] is True
    assert m.vite_anti_require_esm_decision(False)["clean"] is False
