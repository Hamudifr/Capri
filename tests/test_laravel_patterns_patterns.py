"""Tests for laravel_patterns_patterns."""

import pytest

from capri_runtime import laravel_patterns_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_ROUTING, m.AREA_ELOQUENT, m.AREA_SERVICES,
        m.AREA_QUEUES, m.AREA_EVENTS, m.AREA_CACHING,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_ROUTING", "AREA_ELOQUENT", "AREA_SERVICES",
        "AREA_QUEUES", "AREA_EVENTS", "AREA_CACHING",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('Routing and controllers define routes with controller actions and middleware.') == m.AREA_ROUTING
    assert m.classify_pattern_area('Eloquent ORM uses models with relationships and scopes.') == m.AREA_ELOQUENT
    assert m.classify_pattern_area('Service layer moves business logic to service methods outside controllers.') == m.AREA_SERVICES
    assert m.classify_pattern_area('Queues dispatch jobs for async processing with retries.') == m.AREA_QUEUES
    assert m.classify_pattern_area('Events dispatch events and listeners for decoupled communication.') == m.AREA_EVENTS
    assert m.classify_pattern_area('Caching uses cache drivers with tags and invalidation.') == m.AREA_CACHING


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_ROUTING) == m.IDIOMS[m.AREA_ROUTING]
    assert m.select_idiom(m.AREA_ELOQUENT) == m.IDIOMS[m.AREA_ELOQUENT]
    assert m.select_idiom(m.AREA_SERVICES) == m.IDIOMS[m.AREA_SERVICES]
    assert m.select_idiom(m.AREA_QUEUES) == m.IDIOMS[m.AREA_QUEUES]
    assert m.select_idiom(m.AREA_EVENTS) == m.IDIOMS[m.AREA_EVENTS]
    assert m.select_idiom(m.AREA_CACHING) == m.IDIOMS[m.AREA_CACHING]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('business logic placed inside controllers instead of a service layer', ['fat_controllers'])),
        (('n plus one queries executed in eloquent relationships', ['n_plus_one_queries'])),
        (('queue jobs processed synchronously in production', ['sync_queue_processing'])),
        (('cache entries stored without invalidation tags', ['missing_cache_tags'])),
        (('models accessed directly in views without controller mediation', ['direct_model_access'])),
        (('logic coupled without event dispatching', ['missing_events'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == list(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('Laravel routes are defined with controllers, Eloquent models use relationships and scopes, business logic sits in a service layer, jobs are dispatched to queues, events decouple communication, and caching uses tags.') == []


def test_review_is_frozen_dataclass():
    review = m.review_laravel_patterns_code('Laravel routes are defined with controllers, Eloquent models use relationships and scopes, business logic sits in a service layer, jobs are dispatched to queues, events decouple communication, and caching uses tags.')
    assert review.area == m.classify_pattern_area('Laravel routes are defined with controllers, Eloquent models use relationships and scopes, business logic sits in a service layer, jobs are dispatched to queues, events decouple communication, and caching uses tags.')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_laravel_patterns_code('Laravel routes are defined with controllers, Eloquent models use relationships and scopes, business logic sits in a service layer, jobs are dispatched to queues, events decouple communication, and caching uses tags.')
    out = m.format_review(review)
    assert "# Laravel Patterns Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['business logic placed inside controllers instead of a service layer', 'n plus one queries executed in eloquent relationships', 'queue jobs processed synchronously in production', 'cache entries stored without invalidation tags', 'models accessed directly in views without controller mediation', 'logic coupled without event dispatching'])
    review = m.review_laravel_patterns_code(code)
    assert set(review.anti_patterns) == {'sync_queue_processing', 'direct_model_access', 'fat_controllers', 'missing_events', 'missing_cache_tags', 'n_plus_one_queries'}


def test_laravel_patterns_patterns_routing_controllers_decision():
    import capri_runtime.laravel_patterns_patterns as m
    r1 = m.laravel_patterns_patterns_routing_controllers_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.laravel_patterns_patterns_routing_controllers_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_laravel_patterns_patterns_eloquent_orm_decision():
    import capri_runtime.laravel_patterns_patterns as m
    r1 = m.laravel_patterns_patterns_eloquent_orm_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.laravel_patterns_patterns_eloquent_orm_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_laravel_patterns_patterns_service_layer_decision():
    import capri_runtime.laravel_patterns_patterns as m
    r1 = m.laravel_patterns_patterns_service_layer_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.laravel_patterns_patterns_service_layer_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_laravel_patterns_patterns_queues_decision():
    import capri_runtime.laravel_patterns_patterns as m
    r1 = m.laravel_patterns_patterns_queues_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.laravel_patterns_patterns_queues_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_laravel_patterns_patterns_events_decision():
    import capri_runtime.laravel_patterns_patterns as m
    r1 = m.laravel_patterns_patterns_events_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.laravel_patterns_patterns_events_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_laravel_patterns_patterns_caching_decision():
    import capri_runtime.laravel_patterns_patterns as m
    r1 = m.laravel_patterns_patterns_caching_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.laravel_patterns_patterns_caching_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_laravel_patterns_patterns_anti_fat_controllers_decision():
    import capri_runtime.laravel_patterns_patterns as m
    r1 = m.laravel_patterns_patterns_anti_fat_controllers_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.laravel_patterns_patterns_anti_fat_controllers_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_laravel_patterns_patterns_anti_n_plus_one_queries_decision():
    import capri_runtime.laravel_patterns_patterns as m
    r1 = m.laravel_patterns_patterns_anti_n_plus_one_queries_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.laravel_patterns_patterns_anti_n_plus_one_queries_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_laravel_patterns_patterns_anti_sync_queue_processing_decision():
    import capri_runtime.laravel_patterns_patterns as m
    r1 = m.laravel_patterns_patterns_anti_sync_queue_processing_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.laravel_patterns_patterns_anti_sync_queue_processing_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_laravel_patterns_patterns_anti_missing_cache_tags_decision():
    import capri_runtime.laravel_patterns_patterns as m
    r1 = m.laravel_patterns_patterns_anti_missing_cache_tags_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.laravel_patterns_patterns_anti_missing_cache_tags_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_laravel_patterns_patterns_anti_direct_model_access_decision():
    import capri_runtime.laravel_patterns_patterns as m
    r1 = m.laravel_patterns_patterns_anti_direct_model_access_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.laravel_patterns_patterns_anti_direct_model_access_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_laravel_patterns_patterns_anti_missing_events_decision():
    import capri_runtime.laravel_patterns_patterns as m
    r1 = m.laravel_patterns_patterns_anti_missing_events_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.laravel_patterns_patterns_anti_missing_events_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
