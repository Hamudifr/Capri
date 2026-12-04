"""Tests for backend_patterns_patterns."""

import pytest

from capri_runtime import backend_patterns_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_RESOURCES, m.AREA_REPOSITORY, m.AREA_SERVICE,
        m.AREA_MIDDLEWARE, m.AREA_QUERY, m.AREA_CACHE,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_RESOURCES", "AREA_REPOSITORY", "AREA_SERVICE",
        "AREA_MIDDLEWARE", "AREA_QUERY", "AREA_CACHE",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('model rest routes around resources and collections') == m.AREA_RESOURCES
    assert m.classify_pattern_area('keep data access behind a repository abstraction') == m.AREA_REPOSITORY
    assert m.classify_pattern_area('place business logic in a service layer') == m.AREA_SERVICE
    assert m.classify_pattern_area('compose auth and logging as middleware') == m.AREA_MIDDLEWARE
    assert m.classify_pattern_area('batch fetches and select only required columns') == m.AREA_QUERY
    assert m.classify_pattern_area('add cache-aside with invalidation on write') == m.AREA_CACHE


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_RESOURCES) == m.IDIOMS[m.AREA_RESOURCES]
    assert m.select_idiom(m.AREA_REPOSITORY) == m.IDIOMS[m.AREA_REPOSITORY]
    assert m.select_idiom(m.AREA_SERVICE) == m.IDIOMS[m.AREA_SERVICE]
    assert m.select_idiom(m.AREA_MIDDLEWARE) == m.IDIOMS[m.AREA_MIDDLEWARE]
    assert m.select_idiom(m.AREA_QUERY) == m.IDIOMS[m.AREA_QUERY]
    assert m.select_idiom(m.AREA_CACHE) == m.IDIOMS[m.AREA_CACHE]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('queries run in a loop instead of a single batch fetch', ['n_plus_one'])),
        (('every column selected instead of only the needed columns', ['select_star'])),
        (('rate limiting done with per-process in-memory counters', ['per_process_rate_limit'])),
        (('database rows returned directly to the api consumer', ['leaky_repository'])),
        (('cache invalidation skipped after a data write', ['mutating_cache_state'])),
        (('api input accepted without validation before processing', ['unvalidated_input'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == list(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('The repository abstracts data access, the service layer holds business logic, and the api validates input before processing.') == []


def test_review_is_frozen_dataclass():
    review = m.review_backend_patterns_code('The repository abstracts data access, the service layer holds business logic, and the api validates input before processing.')
    assert review.area == m.classify_pattern_area('The repository abstracts data access, the service layer holds business logic, and the api validates input before processing.')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_backend_patterns_code('The repository abstracts data access, the service layer holds business logic, and the api validates input before processing.')
    out = m.format_review(review)
    assert "# Backend Patterns Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['queries run in a loop instead of a single batch fetch', 'every column selected instead of only the needed columns', 'rate limiting done with per-process in-memory counters', 'database rows returned directly to the api consumer', 'cache invalidation skipped after a data write', 'api input accepted without validation before processing'])
    review = m.review_backend_patterns_code(code)
    assert set(review.anti_patterns) == {'leaky_repository', 'per_process_rate_limit', 'unvalidated_input', 'mutating_cache_state', 'n_plus_one', 'select_star'}


def test_backend_patterns_patterns_resource_endpoints_decision():
    import capri_runtime.backend_patterns_patterns as m
    r1 = m.backend_patterns_patterns_resource_endpoints_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.backend_patterns_patterns_resource_endpoints_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_backend_patterns_patterns_repository_layer_decision():
    import capri_runtime.backend_patterns_patterns as m
    r1 = m.backend_patterns_patterns_repository_layer_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.backend_patterns_patterns_repository_layer_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_backend_patterns_patterns_service_layer_decision():
    import capri_runtime.backend_patterns_patterns as m
    r1 = m.backend_patterns_patterns_service_layer_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.backend_patterns_patterns_service_layer_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_backend_patterns_patterns_middleware_decision():
    import capri_runtime.backend_patterns_patterns as m
    r1 = m.backend_patterns_patterns_middleware_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.backend_patterns_patterns_middleware_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_backend_patterns_patterns_query_optimization_decision():
    import capri_runtime.backend_patterns_patterns as m
    r1 = m.backend_patterns_patterns_query_optimization_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.backend_patterns_patterns_query_optimization_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_backend_patterns_patterns_caching_decision():
    import capri_runtime.backend_patterns_patterns as m
    r1 = m.backend_patterns_patterns_caching_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.backend_patterns_patterns_caching_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_backend_patterns_patterns_anti_n_plus_one_decision():
    import capri_runtime.backend_patterns_patterns as m
    r1 = m.backend_patterns_patterns_anti_n_plus_one_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.backend_patterns_patterns_anti_n_plus_one_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_backend_patterns_patterns_anti_select_star_decision():
    import capri_runtime.backend_patterns_patterns as m
    r1 = m.backend_patterns_patterns_anti_select_star_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.backend_patterns_patterns_anti_select_star_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_backend_patterns_patterns_anti_per_process_rate_limit_decision():
    import capri_runtime.backend_patterns_patterns as m
    r1 = m.backend_patterns_patterns_anti_per_process_rate_limit_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.backend_patterns_patterns_anti_per_process_rate_limit_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_backend_patterns_patterns_anti_leaky_repository_decision():
    import capri_runtime.backend_patterns_patterns as m
    r1 = m.backend_patterns_patterns_anti_leaky_repository_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.backend_patterns_patterns_anti_leaky_repository_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_backend_patterns_patterns_anti_mutating_cache_state_decision():
    import capri_runtime.backend_patterns_patterns as m
    r1 = m.backend_patterns_patterns_anti_mutating_cache_state_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.backend_patterns_patterns_anti_mutating_cache_state_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_backend_patterns_patterns_anti_unvalidated_input_decision():
    import capri_runtime.backend_patterns_patterns as m
    r1 = m.backend_patterns_patterns_anti_unvalidated_input_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.backend_patterns_patterns_anti_unvalidated_input_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
