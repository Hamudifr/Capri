"""Tests for springboot_patterns_patterns."""

import pytest

from capri_runtime import springboot_patterns_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_LAYER, m.AREA_JPA, m.AREA_TRANSACTIONS,
        m.AREA_CACHING, m.AREA_EXCEPTIONS, m.AREA_RELIABILITY,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_LAYER", "AREA_JPA", "AREA_TRANSACTIONS",
        "AREA_CACHING", "AREA_EXCEPTIONS", "AREA_RELIABILITY",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('Layer structure separates controller, service, and repository responsibilities in an MVC layout.') == m.AREA_LAYER
    assert m.classify_pattern_area('JPA patterns map entities to Spring Data JPA repositories and control lazy loading.') == m.AREA_JPA
    assert m.classify_pattern_area('Transaction boundaries scope @Transactional to service operations with rollback on failure.') == m.AREA_TRANSACTIONS
    assert m.classify_pattern_area('Caching strategy caches at the service boundary with eviction and time-to-live values.') == m.AREA_CACHING
    assert m.classify_pattern_area('Exception handling returns sanitized error DTOs from a global exception handler.') == m.AREA_EXCEPTIONS
    assert m.classify_pattern_area('Service reliability retries external calls and trusts forwarded headers only behind a proxy.') == m.AREA_RELIABILITY


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_LAYER) == m.IDIOMS[m.AREA_LAYER]
    assert m.select_idiom(m.AREA_JPA) == m.IDIOMS[m.AREA_JPA]
    assert m.select_idiom(m.AREA_TRANSACTIONS) == m.IDIOMS[m.AREA_TRANSACTIONS]
    assert m.select_idiom(m.AREA_CACHING) == m.IDIOMS[m.AREA_CACHING]
    assert m.select_idiom(m.AREA_EXCEPTIONS) == m.IDIOMS[m.AREA_EXCEPTIONS]
    assert m.select_idiom(m.AREA_RELIABILITY) == m.IDIOMS[m.AREA_RELIABILITY]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('business logic placed directly in the controller', ['thick_controller'])),
        (('lazy loading in a loop causing N+1 queries', ['jpa_n_plus_one'])),
        (('transaction boundary covering unrelated service calls', ['tx_wide'])),
        (('cache configured without eviction or time-to-live', ['cache_unbounded'])),
        (('internal exception detail returned directly to the client', ['exception_leak'])),
        (('forwarded header trusted without reverse proxy configuration', ['untrusted_forwarded'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == list(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('Keep controllers thin, services transactional, and repositories focused on data access; Map entities to repositories and control lazy loading with fetch strategies; Keep @Transactional boundaries at the service level and roll back on failure; Cache at the service boundary with explicit eviction and time-to-live values; Handle exceptions with a global handler and return consistent error DTOs; Retry external calls and trust forwarded headers only behind a configured proxy') == []


def test_review_is_frozen_dataclass():
    review = m.review_springboot_patterns_code('Keep controllers thin, services transactional, and repositories focused on data access; Map entities to repositories and control lazy loading with fetch strategies; Keep @Transactional boundaries at the service level and roll back on failure; Cache at the service boundary with explicit eviction and time-to-live values; Handle exceptions with a global handler and return consistent error DTOs; Retry external calls and trust forwarded headers only behind a configured proxy')
    assert review.area == m.classify_pattern_area('Keep controllers thin, services transactional, and repositories focused on data access; Map entities to repositories and control lazy loading with fetch strategies; Keep @Transactional boundaries at the service level and roll back on failure; Cache at the service boundary with explicit eviction and time-to-live values; Handle exceptions with a global handler and return consistent error DTOs; Retry external calls and trust forwarded headers only behind a configured proxy')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_springboot_patterns_code('Keep controllers thin, services transactional, and repositories focused on data access; Map entities to repositories and control lazy loading with fetch strategies; Keep @Transactional boundaries at the service level and roll back on failure; Cache at the service boundary with explicit eviction and time-to-live values; Handle exceptions with a global handler and return consistent error DTOs; Retry external calls and trust forwarded headers only behind a configured proxy')
    out = m.format_review(review)
    assert "# Spring Boot Patterns Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['business logic placed directly in the controller', 'lazy loading in a loop causing N+1 queries', 'transaction boundary covering unrelated service calls', 'cache configured without eviction or time-to-live', 'internal exception detail returned directly to the client', 'forwarded header trusted without reverse proxy configuration'])
    review = m.review_springboot_patterns_code(code)
    assert set(review.anti_patterns) == {'cache_unbounded', 'thick_controller', 'jpa_n_plus_one', 'untrusted_forwarded', 'tx_wide', 'exception_leak'}


def test_springboot_patterns_patterns_layer_structure_decision():
    import capri_runtime.springboot_patterns_patterns as m
    r1 = m.springboot_patterns_patterns_layer_structure_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.springboot_patterns_patterns_layer_structure_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_springboot_patterns_patterns_jpa_patterns_decision():
    import capri_runtime.springboot_patterns_patterns as m
    r1 = m.springboot_patterns_patterns_jpa_patterns_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.springboot_patterns_patterns_jpa_patterns_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_springboot_patterns_patterns_transaction_boundaries_decision():
    import capri_runtime.springboot_patterns_patterns as m
    r1 = m.springboot_patterns_patterns_transaction_boundaries_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.springboot_patterns_patterns_transaction_boundaries_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_springboot_patterns_patterns_caching_strategy_decision():
    import capri_runtime.springboot_patterns_patterns as m
    r1 = m.springboot_patterns_patterns_caching_strategy_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.springboot_patterns_patterns_caching_strategy_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_springboot_patterns_patterns_exception_handling_decision():
    import capri_runtime.springboot_patterns_patterns as m
    r1 = m.springboot_patterns_patterns_exception_handling_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.springboot_patterns_patterns_exception_handling_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_springboot_patterns_patterns_service_reliability_decision():
    import capri_runtime.springboot_patterns_patterns as m
    r1 = m.springboot_patterns_patterns_service_reliability_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.springboot_patterns_patterns_service_reliability_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_springboot_patterns_patterns_anti_thick_controller_decision():
    import capri_runtime.springboot_patterns_patterns as m
    r1 = m.springboot_patterns_patterns_anti_thick_controller_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.springboot_patterns_patterns_anti_thick_controller_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_springboot_patterns_patterns_anti_jpa_n_plus_one_decision():
    import capri_runtime.springboot_patterns_patterns as m
    r1 = m.springboot_patterns_patterns_anti_jpa_n_plus_one_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.springboot_patterns_patterns_anti_jpa_n_plus_one_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_springboot_patterns_patterns_anti_tx_wide_decision():
    import capri_runtime.springboot_patterns_patterns as m
    r1 = m.springboot_patterns_patterns_anti_tx_wide_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.springboot_patterns_patterns_anti_tx_wide_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_springboot_patterns_patterns_anti_cache_unbounded_decision():
    import capri_runtime.springboot_patterns_patterns as m
    r1 = m.springboot_patterns_patterns_anti_cache_unbounded_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.springboot_patterns_patterns_anti_cache_unbounded_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_springboot_patterns_patterns_anti_exception_leak_decision():
    import capri_runtime.springboot_patterns_patterns as m
    r1 = m.springboot_patterns_patterns_anti_exception_leak_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.springboot_patterns_patterns_anti_exception_leak_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_springboot_patterns_patterns_anti_untrusted_forwarded_decision():
    import capri_runtime.springboot_patterns_patterns as m
    r1 = m.springboot_patterns_patterns_anti_untrusted_forwarded_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.springboot_patterns_patterns_anti_untrusted_forwarded_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
