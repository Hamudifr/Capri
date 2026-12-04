"""Tests for vite_patterns_patterns."""

import pytest

from capri_runtime import vite_patterns_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_CONFIG, m.AREA_PLUGINS, m.AREA_ENV,
        m.AREA_PROXY, m.AREA_BUILD, m.AREA_PREBUNDLE,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_CONFIG", "AREA_PLUGINS", "AREA_ENV",
        "AREA_PROXY", "AREA_BUILD", "AREA_PREBUNDLE",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('Config structure writes a conditional vite.config.ts with loadEnv and key options.') == m.AREA_CONFIG
    assert m.classify_pattern_area('Plugin management reaches for essential plugins before authoring a custom one.') == m.AREA_PLUGINS
    assert m.classify_pattern_area('Environment variables inline only VITE_ prefixed vars for client safety.') == m.AREA_ENV
    assert m.classify_pattern_area('Proxy setup routes API backends through the Vite dev server.') == m.AREA_PROXY
    assert m.classify_pattern_area('Build optimization improves the build with code splitting and library mode externals.') == m.AREA_BUILD
    assert m.classify_pattern_area('Dependency pre-bundling converts CJS deps to ESM with a warm .vite cache.') == m.AREA_PREBUNDLE


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_CONFIG) == m.IDIOMS[m.AREA_CONFIG]
    assert m.select_idiom(m.AREA_PLUGINS) == m.IDIOMS[m.AREA_PLUGINS]
    assert m.select_idiom(m.AREA_ENV) == m.IDIOMS[m.AREA_ENV]
    assert m.select_idiom(m.AREA_PROXY) == m.IDIOMS[m.AREA_PROXY]
    assert m.select_idiom(m.AREA_BUILD) == m.IDIOMS[m.AREA_BUILD]
    assert m.select_idiom(m.AREA_PREBUNDLE) == m.IDIOMS[m.AREA_PREBUNDLE]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('envPrefix set to empty string exposing all env vars to the client', ['env_exposed'])),
        (('build assumed to type-check when it only transpiles', ['build_no_typecheck'])),
        (('legacy plugin shipped by default bloating the bundle', ['legacy_bloat'])),
        (('hand-rolled alias entries duplicating tsconfig.json paths', ['alias_duplication'])),
        (('peer dependencies not externalized in library mode build', ['unexternalized_peers'])),
        (('import.meta.hot.data reassigned instead of mutated', ['hot_data_reassign'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == list(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('Write a conditional vite.config.ts that loads env by mode and key options; Reach for essential plugins before authoring a custom one; Inline only VITE_ prefixed env vars and never expose unprefixed ones; Proxy API backends through the Vite dev server; Optimize the build with code splitting and library mode externals; Let dependency pre-bundling convert CJS deps to ESM with a warm cache') == []


def test_review_is_frozen_dataclass():
    review = m.review_vite_patterns_code('Write a conditional vite.config.ts that loads env by mode and key options; Reach for essential plugins before authoring a custom one; Inline only VITE_ prefixed env vars and never expose unprefixed ones; Proxy API backends through the Vite dev server; Optimize the build with code splitting and library mode externals; Let dependency pre-bundling convert CJS deps to ESM with a warm cache')
    assert review.area == m.classify_pattern_area('Write a conditional vite.config.ts that loads env by mode and key options; Reach for essential plugins before authoring a custom one; Inline only VITE_ prefixed env vars and never expose unprefixed ones; Proxy API backends through the Vite dev server; Optimize the build with code splitting and library mode externals; Let dependency pre-bundling convert CJS deps to ESM with a warm cache')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_vite_patterns_code('Write a conditional vite.config.ts that loads env by mode and key options; Reach for essential plugins before authoring a custom one; Inline only VITE_ prefixed env vars and never expose unprefixed ones; Proxy API backends through the Vite dev server; Optimize the build with code splitting and library mode externals; Let dependency pre-bundling convert CJS deps to ESM with a warm cache')
    out = m.format_review(review)
    assert "# Vite Patterns Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['envPrefix set to empty string exposing all env vars to the client', 'build assumed to type-check when it only transpiles', 'legacy plugin shipped by default bloating the bundle', 'hand-rolled alias entries duplicating tsconfig.json paths', 'peer dependencies not externalized in library mode build', 'import.meta.hot.data reassigned instead of mutated'])
    review = m.review_vite_patterns_code(code)
    assert set(review.anti_patterns) == {'legacy_bloat', 'unexternalized_peers', 'env_exposed', 'hot_data_reassign', 'build_no_typecheck', 'alias_duplication'}


def test_vite_patterns_patterns_config_structure_decision():
    import capri_runtime.vite_patterns_patterns as m
    r1 = m.vite_patterns_patterns_config_structure_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.vite_patterns_patterns_config_structure_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_vite_patterns_patterns_plugin_management_decision():
    import capri_runtime.vite_patterns_patterns as m
    r1 = m.vite_patterns_patterns_plugin_management_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.vite_patterns_patterns_plugin_management_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_vite_patterns_patterns_env_variables_decision():
    import capri_runtime.vite_patterns_patterns as m
    r1 = m.vite_patterns_patterns_env_variables_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.vite_patterns_patterns_env_variables_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_vite_patterns_patterns_proxy_setup_decision():
    import capri_runtime.vite_patterns_patterns as m
    r1 = m.vite_patterns_patterns_proxy_setup_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.vite_patterns_patterns_proxy_setup_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_vite_patterns_patterns_build_optimization_decision():
    import capri_runtime.vite_patterns_patterns as m
    r1 = m.vite_patterns_patterns_build_optimization_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.vite_patterns_patterns_build_optimization_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_vite_patterns_patterns_dependency_prebundling_decision():
    import capri_runtime.vite_patterns_patterns as m
    r1 = m.vite_patterns_patterns_dependency_prebundling_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.vite_patterns_patterns_dependency_prebundling_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_vite_patterns_patterns_anti_env_exposed_decision():
    import capri_runtime.vite_patterns_patterns as m
    r1 = m.vite_patterns_patterns_anti_env_exposed_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.vite_patterns_patterns_anti_env_exposed_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_vite_patterns_patterns_anti_build_no_typecheck_decision():
    import capri_runtime.vite_patterns_patterns as m
    r1 = m.vite_patterns_patterns_anti_build_no_typecheck_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.vite_patterns_patterns_anti_build_no_typecheck_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_vite_patterns_patterns_anti_legacy_bloat_decision():
    import capri_runtime.vite_patterns_patterns as m
    r1 = m.vite_patterns_patterns_anti_legacy_bloat_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.vite_patterns_patterns_anti_legacy_bloat_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_vite_patterns_patterns_anti_alias_duplication_decision():
    import capri_runtime.vite_patterns_patterns as m
    r1 = m.vite_patterns_patterns_anti_alias_duplication_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.vite_patterns_patterns_anti_alias_duplication_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_vite_patterns_patterns_anti_unexternalized_peers_decision():
    import capri_runtime.vite_patterns_patterns as m
    r1 = m.vite_patterns_patterns_anti_unexternalized_peers_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.vite_patterns_patterns_anti_unexternalized_peers_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_vite_patterns_patterns_anti_hot_data_reassign_decision():
    import capri_runtime.vite_patterns_patterns as m
    r1 = m.vite_patterns_patterns_anti_hot_data_reassign_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.vite_patterns_patterns_anti_hot_data_reassign_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
