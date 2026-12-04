"""Tests for redis_patterns_patterns."""

import pytest

from capri_runtime import redis_patterns_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_STRUCTS, m.AREA_CACHE, m.AREA_INVALIDATION,
        m.AREA_SESSIONS, m.AREA_RATE, m.AREA_PUBSUB,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_STRUCTS", "AREA_CACHE", "AREA_INVALIDATION",
        "AREA_SESSIONS", "AREA_RATE", "AREA_PUBSUB",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('Data structures pick the right structure from the structure cheat sheet.') == m.AREA_STRUCTS
    assert m.classify_pattern_area('Caching strategies use cache aside and write through with TTLs.') == m.AREA_CACHE
    assert m.classify_pattern_area('Cache invalidation groups keys with tag invalidation.') == m.AREA_INVALIDATION
    assert m.classify_pattern_area('Session storage keeps session keys with session TTLs.') == m.AREA_SESSIONS
    assert m.classify_pattern_area('Rate limiting counts requests in a fixed window with throttling.') == m.AREA_RATE
    assert m.classify_pattern_area('Pub/Sub and streams use pub sub and Redis streams for events.') == m.AREA_PUBSUB


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_STRUCTS) == m.IDIOMS[m.AREA_STRUCTS]
    assert m.select_idiom(m.AREA_CACHE) == m.IDIOMS[m.AREA_CACHE]
    assert m.select_idiom(m.AREA_INVALIDATION) == m.IDIOMS[m.AREA_INVALIDATION]
    assert m.select_idiom(m.AREA_SESSIONS) == m.IDIOMS[m.AREA_SESSIONS]
    assert m.select_idiom(m.AREA_RATE) == m.IDIOMS[m.AREA_RATE]
    assert m.select_idiom(m.AREA_PUBSUB) == m.IDIOMS[m.AREA_PUBSUB]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('wrong data structure chosen for the use case', ['wrong_structure'])),
        (('cache entries set without ttl expiry', ['no_ttl'])),
        (('cache invalidation performed without tag grouping', ['ungrouped_invalidation'])),
        (('session keys stored without expiry ttl', ['session_no_ttl'])),
        (('rate limit counters updated without pipeline atomicity', ['race_condition_limit'])),
        (('pub sub used for durable events instead of streams', ['pubsub_for_durable'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == list(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('Pick the data structure from the cheat sheet for each use case; Use cache-aside with TTLs and write-through for hot data; Group related keys under tags and invalidate with pipelines; Store sessions as hashes with TTLs and delete on signout; Count requests in pipelines with expires and cap per window; Use pub/sub for messages and streams for durable event flows') == []


def test_review_is_frozen_dataclass():
    review = m.review_redis_patterns_code('Pick the data structure from the cheat sheet for each use case; Use cache-aside with TTLs and write-through for hot data; Group related keys under tags and invalidate with pipelines; Store sessions as hashes with TTLs and delete on signout; Count requests in pipelines with expires and cap per window; Use pub/sub for messages and streams for durable event flows')
    assert review.area == m.classify_pattern_area('Pick the data structure from the cheat sheet for each use case; Use cache-aside with TTLs and write-through for hot data; Group related keys under tags and invalidate with pipelines; Store sessions as hashes with TTLs and delete on signout; Count requests in pipelines with expires and cap per window; Use pub/sub for messages and streams for durable event flows')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_redis_patterns_code('Pick the data structure from the cheat sheet for each use case; Use cache-aside with TTLs and write-through for hot data; Group related keys under tags and invalidate with pipelines; Store sessions as hashes with TTLs and delete on signout; Count requests in pipelines with expires and cap per window; Use pub/sub for messages and streams for durable event flows')
    out = m.format_review(review)
    assert "# Redis Patterns Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['wrong data structure chosen for the use case', 'cache entries set without ttl expiry', 'cache invalidation performed without tag grouping', 'session keys stored without expiry ttl', 'rate limit counters updated without pipeline atomicity', 'pub sub used for durable events instead of streams'])
    review = m.review_redis_patterns_code(code)
    assert set(review.anti_patterns) == {'pubsub_for_durable', 'race_condition_limit', 'session_no_ttl', 'wrong_structure', 'no_ttl', 'ungrouped_invalidation'}


def test_redis_patterns_patterns_data_structures_decision():
    import capri_runtime.redis_patterns_patterns as m
    r1 = m.redis_patterns_patterns_data_structures_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.redis_patterns_patterns_data_structures_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_redis_patterns_patterns_caching_strategies_decision():
    import capri_runtime.redis_patterns_patterns as m
    r1 = m.redis_patterns_patterns_caching_strategies_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.redis_patterns_patterns_caching_strategies_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_redis_patterns_patterns_cache_invalidation_decision():
    import capri_runtime.redis_patterns_patterns as m
    r1 = m.redis_patterns_patterns_cache_invalidation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.redis_patterns_patterns_cache_invalidation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_redis_patterns_patterns_session_storage_decision():
    import capri_runtime.redis_patterns_patterns as m
    r1 = m.redis_patterns_patterns_session_storage_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.redis_patterns_patterns_session_storage_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_redis_patterns_patterns_rate_limiting_decision():
    import capri_runtime.redis_patterns_patterns as m
    r1 = m.redis_patterns_patterns_rate_limiting_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.redis_patterns_patterns_rate_limiting_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_redis_patterns_patterns_pubsub_streams_decision():
    import capri_runtime.redis_patterns_patterns as m
    r1 = m.redis_patterns_patterns_pubsub_streams_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.redis_patterns_patterns_pubsub_streams_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_redis_patterns_patterns_anti_wrong_structure_decision():
    import capri_runtime.redis_patterns_patterns as m
    r1 = m.redis_patterns_patterns_anti_wrong_structure_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.redis_patterns_patterns_anti_wrong_structure_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_redis_patterns_patterns_anti_no_ttl_decision():
    import capri_runtime.redis_patterns_patterns as m
    r1 = m.redis_patterns_patterns_anti_no_ttl_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.redis_patterns_patterns_anti_no_ttl_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_redis_patterns_patterns_anti_ungrouped_invalidation_decision():
    import capri_runtime.redis_patterns_patterns as m
    r1 = m.redis_patterns_patterns_anti_ungrouped_invalidation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.redis_patterns_patterns_anti_ungrouped_invalidation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_redis_patterns_patterns_anti_session_no_ttl_decision():
    import capri_runtime.redis_patterns_patterns as m
    r1 = m.redis_patterns_patterns_anti_session_no_ttl_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.redis_patterns_patterns_anti_session_no_ttl_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_redis_patterns_patterns_anti_race_condition_limit_decision():
    import capri_runtime.redis_patterns_patterns as m
    r1 = m.redis_patterns_patterns_anti_race_condition_limit_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.redis_patterns_patterns_anti_race_condition_limit_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_redis_patterns_patterns_anti_pubsub_for_durable_decision():
    import capri_runtime.redis_patterns_patterns as m
    r1 = m.redis_patterns_patterns_anti_pubsub_for_durable_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.redis_patterns_patterns_anti_pubsub_for_durable_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
