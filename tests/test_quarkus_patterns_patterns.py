"""Tests for quarkus_patterns_patterns."""

import pytest

from capri_runtime import quarkus_patterns_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_SERVICE, m.AREA_CDI, m.AREA_DATA,
        m.AREA_EVENTS, m.AREA_CONFIG, m.AREA_NATIVE,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_SERVICE", "AREA_CDI", "AREA_DATA",
        "AREA_EVENTS", "AREA_CONFIG", "AREA_NATIVE",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('Service layer builds application-scoped services with transactional writes.') == m.AREA_SERVICE
    assert m.classify_pattern_area('CDI injection wires beans with constructor injection.') == m.AREA_CDI
    assert m.classify_pattern_area('Panache data uses Hibernate Panache entities and reactive streams.') == m.AREA_DATA
    assert m.classify_pattern_area('Event tracking creates error events and success events with payloads.') == m.AREA_EVENTS
    assert m.classify_pattern_area('Profile config drives YAML configuration with environment profiles.') == m.AREA_CONFIG
    assert m.classify_pattern_area('Native and async keeps code GraalVM native with CompletableFuture.') == m.AREA_NATIVE


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_SERVICE) == m.IDIOMS[m.AREA_SERVICE]
    assert m.select_idiom(m.AREA_CDI) == m.IDIOMS[m.AREA_CDI]
    assert m.select_idiom(m.AREA_DATA) == m.IDIOMS[m.AREA_DATA]
    assert m.select_idiom(m.AREA_EVENTS) == m.IDIOMS[m.AREA_EVENTS]
    assert m.select_idiom(m.AREA_CONFIG) == m.IDIOMS[m.AREA_CONFIG]
    assert m.select_idiom(m.AREA_NATIVE) == m.IDIOMS[m.AREA_NATIVE]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('dependencies injected via fields instead of constructor injection', ['field_injection'])),
        (('writes to the database performed without transactional boundaries', ['missing_transaction'])),
        (('events created with null or blank payloads', ['event_payload_null'])),
        (('log context scope left open across unrelated operations', ['log_context_leak'])),
        (('async message publishing performed without event tracking', ['async_fire_and_forget'])),
        (('configuration values hardcoded instead of profile-driven yaml', ['config_hardcoded'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == list(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('Use application-scoped services with constructor injection and transactional writes; Wire dependencies through CDI with application-scoped beans; Use Panache entities and repositories for data access; Create success and error events with payloads and timestamps; Configure environment profiles in YAML and scope log context per operation; Publish async with Camel and keep code GraalVM native compatible') == []


def test_review_is_frozen_dataclass():
    review = m.review_quarkus_patterns_code('Use application-scoped services with constructor injection and transactional writes; Wire dependencies through CDI with application-scoped beans; Use Panache entities and repositories for data access; Create success and error events with payloads and timestamps; Configure environment profiles in YAML and scope log context per operation; Publish async with Camel and keep code GraalVM native compatible')
    assert review.area == m.classify_pattern_area('Use application-scoped services with constructor injection and transactional writes; Wire dependencies through CDI with application-scoped beans; Use Panache entities and repositories for data access; Create success and error events with payloads and timestamps; Configure environment profiles in YAML and scope log context per operation; Publish async with Camel and keep code GraalVM native compatible')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_quarkus_patterns_code('Use application-scoped services with constructor injection and transactional writes; Wire dependencies through CDI with application-scoped beans; Use Panache entities and repositories for data access; Create success and error events with payloads and timestamps; Configure environment profiles in YAML and scope log context per operation; Publish async with Camel and keep code GraalVM native compatible')
    out = m.format_review(review)
    assert "# Quarkus Patterns Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['dependencies injected via fields instead of constructor injection', 'writes to the database performed without transactional boundaries', 'events created with null or blank payloads', 'log context scope left open across unrelated operations', 'async message publishing performed without event tracking', 'configuration values hardcoded instead of profile-driven yaml'])
    review = m.review_quarkus_patterns_code(code)
    assert set(review.anti_patterns) == {'config_hardcoded', 'field_injection', 'log_context_leak', 'missing_transaction', 'async_fire_and_forget', 'event_payload_null'}


def test_quarkus_patterns_patterns_service_layer_decision():
    import capri_runtime.quarkus_patterns_patterns as m
    r1 = m.quarkus_patterns_patterns_service_layer_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.quarkus_patterns_patterns_service_layer_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_quarkus_patterns_patterns_cdi_injection_decision():
    import capri_runtime.quarkus_patterns_patterns as m
    r1 = m.quarkus_patterns_patterns_cdi_injection_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.quarkus_patterns_patterns_cdi_injection_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_quarkus_patterns_patterns_panache_data_decision():
    import capri_runtime.quarkus_patterns_patterns as m
    r1 = m.quarkus_patterns_patterns_panache_data_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.quarkus_patterns_patterns_panache_data_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_quarkus_patterns_patterns_event_tracking_decision():
    import capri_runtime.quarkus_patterns_patterns as m
    r1 = m.quarkus_patterns_patterns_event_tracking_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.quarkus_patterns_patterns_event_tracking_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_quarkus_patterns_patterns_profile_config_decision():
    import capri_runtime.quarkus_patterns_patterns as m
    r1 = m.quarkus_patterns_patterns_profile_config_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.quarkus_patterns_patterns_profile_config_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_quarkus_patterns_patterns_native_async_decision():
    import capri_runtime.quarkus_patterns_patterns as m
    r1 = m.quarkus_patterns_patterns_native_async_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.quarkus_patterns_patterns_native_async_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_quarkus_patterns_patterns_anti_field_injection_decision():
    import capri_runtime.quarkus_patterns_patterns as m
    r1 = m.quarkus_patterns_patterns_anti_field_injection_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.quarkus_patterns_patterns_anti_field_injection_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_quarkus_patterns_patterns_anti_missing_transaction_decision():
    import capri_runtime.quarkus_patterns_patterns as m
    r1 = m.quarkus_patterns_patterns_anti_missing_transaction_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.quarkus_patterns_patterns_anti_missing_transaction_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_quarkus_patterns_patterns_anti_event_payload_null_decision():
    import capri_runtime.quarkus_patterns_patterns as m
    r1 = m.quarkus_patterns_patterns_anti_event_payload_null_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.quarkus_patterns_patterns_anti_event_payload_null_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_quarkus_patterns_patterns_anti_log_context_leak_decision():
    import capri_runtime.quarkus_patterns_patterns as m
    r1 = m.quarkus_patterns_patterns_anti_log_context_leak_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.quarkus_patterns_patterns_anti_log_context_leak_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_quarkus_patterns_patterns_anti_async_fire_and_forget_decision():
    import capri_runtime.quarkus_patterns_patterns as m
    r1 = m.quarkus_patterns_patterns_anti_async_fire_and_forget_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.quarkus_patterns_patterns_anti_async_fire_and_forget_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_quarkus_patterns_patterns_anti_config_hardcoded_decision():
    import capri_runtime.quarkus_patterns_patterns as m
    r1 = m.quarkus_patterns_patterns_anti_config_hardcoded_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.quarkus_patterns_patterns_anti_config_hardcoded_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
