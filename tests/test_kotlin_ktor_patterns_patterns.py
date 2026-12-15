"""Tests for kotlin_ktor_patterns_patterns."""

import pytest

from capri_runtime import kotlin_ktor_patterns_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_ROUTING, m.AREA_PLUGINS, m.AREA_AUTH,
        m.AREA_DI, m.AREA_SERIALIZATION, m.AREA_TESTING,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_ROUTING", "AREA_PLUGINS", "AREA_AUTH",
        "AREA_DI", "AREA_SERIALIZATION", "AREA_TESTING",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('Routing DSL defines route definitions with nesting and middleware.') == m.AREA_ROUTING
    assert m.classify_pattern_area('Plugins configure server plugins for lifecycle and behavior.') == m.AREA_PLUGINS
    assert m.classify_pattern_area('Authentication implements auth plugins with principals and session handling.') == m.AREA_AUTH
    assert m.classify_pattern_area('Dependency injection injects dependencies through Koin modules and scopes.') == m.AREA_DI
    assert m.classify_pattern_area('Serialization uses kotlinx.serialization for DTOs and JSON config.') == m.AREA_SERIALIZATION
    assert m.classify_pattern_area('Testing covers routing with testApplication and mock clients.') == m.AREA_TESTING


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_ROUTING) == m.IDIOMS[m.AREA_ROUTING]
    assert m.select_idiom(m.AREA_PLUGINS) == m.IDIOMS[m.AREA_PLUGINS]
    assert m.select_idiom(m.AREA_AUTH) == m.IDIOMS[m.AREA_AUTH]
    assert m.select_idiom(m.AREA_DI) == m.IDIOMS[m.AREA_DI]
    assert m.select_idiom(m.AREA_SERIALIZATION) == m.IDIOMS[m.AREA_SERIALIZATION]
    assert m.select_idiom(m.AREA_TESTING) == m.IDIOMS[m.AREA_TESTING]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('blocking calls used in routing handlers', ['blocking_in_routing'])),
        (('dtos serialized without kotlinx.serialization or typed config', ['missing_serialization'])),
        (('excessive plugins registered without clear purpose', ['plugin_bloat'])),
        (('routes accessible without authentication enforcement', ['auth_bypass'])),
        (('dependency injection scopes leaking across requests', ['di_leaks'])),
        (('routing tested without testApplication setup', ['missing_test_app'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == list(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('Ktor defines routes in the routing DSL, plugins manage lifecycle, auth plugins protect routes, Koin injects dependencies, kotlinx.serialization handles DTOs, and testApplication covers routing.') == []


def test_review_is_frozen_dataclass():
    review = m.review_kotlin_ktor_patterns_code('Ktor defines routes in the routing DSL, plugins manage lifecycle, auth plugins protect routes, Koin injects dependencies, kotlinx.serialization handles DTOs, and testApplication covers routing.')
    assert review.area == m.classify_pattern_area('Ktor defines routes in the routing DSL, plugins manage lifecycle, auth plugins protect routes, Koin injects dependencies, kotlinx.serialization handles DTOs, and testApplication covers routing.')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_kotlin_ktor_patterns_code('Ktor defines routes in the routing DSL, plugins manage lifecycle, auth plugins protect routes, Koin injects dependencies, kotlinx.serialization handles DTOs, and testApplication covers routing.')
    out = m.format_review(review)
    assert "# Kotlin Ktor Patterns Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['blocking calls used in routing handlers', 'dtos serialized without kotlinx.serialization or typed config', 'excessive plugins registered without clear purpose', 'routes accessible without authentication enforcement', 'dependency injection scopes leaking across requests', 'routing tested without testApplication setup'])
    review = m.review_kotlin_ktor_patterns_code(code)
    assert set(review.anti_patterns) == {'auth_bypass', 'missing_serialization', 'plugin_bloat', 'di_leaks', 'missing_test_app', 'blocking_in_routing'}


def test_kotlin_ktor_patterns_patterns_routing_dsl_decision():
    import capri_runtime.kotlin_ktor_patterns_patterns as m
    r1 = m.kotlin_ktor_patterns_patterns_routing_dsl_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.kotlin_ktor_patterns_patterns_routing_dsl_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_kotlin_ktor_patterns_patterns_plugins_decision():
    import capri_runtime.kotlin_ktor_patterns_patterns as m
    r1 = m.kotlin_ktor_patterns_patterns_plugins_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.kotlin_ktor_patterns_patterns_plugins_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_kotlin_ktor_patterns_patterns_authentication_decision():
    import capri_runtime.kotlin_ktor_patterns_patterns as m
    r1 = m.kotlin_ktor_patterns_patterns_authentication_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.kotlin_ktor_patterns_patterns_authentication_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_kotlin_ktor_patterns_patterns_dependency_injection_decision():
    import capri_runtime.kotlin_ktor_patterns_patterns as m
    r1 = m.kotlin_ktor_patterns_patterns_dependency_injection_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.kotlin_ktor_patterns_patterns_dependency_injection_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_kotlin_ktor_patterns_patterns_serialization_decision():
    import capri_runtime.kotlin_ktor_patterns_patterns as m
    r1 = m.kotlin_ktor_patterns_patterns_serialization_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.kotlin_ktor_patterns_patterns_serialization_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_kotlin_ktor_patterns_patterns_testing_decision():
    import capri_runtime.kotlin_ktor_patterns_patterns as m
    r1 = m.kotlin_ktor_patterns_patterns_testing_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.kotlin_ktor_patterns_patterns_testing_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_kotlin_ktor_patterns_patterns_anti_blocking_in_routing_decision():
    import capri_runtime.kotlin_ktor_patterns_patterns as m
    r1 = m.kotlin_ktor_patterns_patterns_anti_blocking_in_routing_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.kotlin_ktor_patterns_patterns_anti_blocking_in_routing_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_kotlin_ktor_patterns_patterns_anti_missing_serialization_decision():
    import capri_runtime.kotlin_ktor_patterns_patterns as m
    r1 = m.kotlin_ktor_patterns_patterns_anti_missing_serialization_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.kotlin_ktor_patterns_patterns_anti_missing_serialization_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_kotlin_ktor_patterns_patterns_anti_plugin_bloat_decision():
    import capri_runtime.kotlin_ktor_patterns_patterns as m
    r1 = m.kotlin_ktor_patterns_patterns_anti_plugin_bloat_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.kotlin_ktor_patterns_patterns_anti_plugin_bloat_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_kotlin_ktor_patterns_patterns_anti_auth_bypass_decision():
    import capri_runtime.kotlin_ktor_patterns_patterns as m
    r1 = m.kotlin_ktor_patterns_patterns_anti_auth_bypass_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.kotlin_ktor_patterns_patterns_anti_auth_bypass_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_kotlin_ktor_patterns_patterns_anti_di_leaks_decision():
    import capri_runtime.kotlin_ktor_patterns_patterns as m
    r1 = m.kotlin_ktor_patterns_patterns_anti_di_leaks_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.kotlin_ktor_patterns_patterns_anti_di_leaks_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_kotlin_ktor_patterns_patterns_anti_missing_test_app_decision():
    import capri_runtime.kotlin_ktor_patterns_patterns as m
    r1 = m.kotlin_ktor_patterns_patterns_anti_missing_test_app_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.kotlin_ktor_patterns_patterns_anti_missing_test_app_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
