"""Tests for capri_runtime.redis_patterns (S371: redis-patterns)."""

import dataclasses

import pytest

from capri_runtime.redis_patterns import (
    ANTI_PATTERNS,
    CACHE_STRATEGIES,
    DATA_STRUCTURE_MAP,
    EVICTION_POLICIES,
    KEY_NAMING_PATTERNS,
    RATE_LIMIT_ALGORITHMS,
    TTL_STRATEGY,
    RedisPlan,
    detect_anti_pattern,
    format_plan,
    plan_redis_usage,
    select_cache_strategy,
    select_eviction_policy,
    select_rate_limit_algo,
    select_structure,
    suggest_ttl,
    validate_key,
)


class TestSelectStructure:
    def test_leaderboard(self):
        assert select_structure("leaderboard") == "sorted_set"

    def test_simple_cache(self):
        assert select_structure("simple cache") == "string"

    def test_unique_visitors(self):
        assert select_structure("unique visitors") == "set"

    def test_event_stream(self):
        assert select_structure("event stream") == "stream"

    def test_session(self):
        assert select_structure("session") == "hash"

    def test_bloom_filter(self):
        assert select_structure("bloom filter") == "hyperloglog"

    def test_unknown_defaults_string(self):
        assert select_structure("unknown thing") == "string"


class TestSelectCacheStrategy:
    def test_cache_aside(self):
        assert select_cache_strategy("read-heavy, tolerate staleness") == "cache_aside"

    def test_write_through(self):
        assert select_cache_strategy("strong consistency required") == "write_through"


class TestSelectRateLimit:
    def test_fixed_window(self):
        assert select_rate_limit_algo("low traffic") == "fixed_window"

    def test_sliding_window(self):
        assert select_rate_limit_algo("accurate per-user throttling") == "sliding_window"


class TestSelectEviction:
    def test_general_cache(self):
        assert select_eviction_policy("general cache") == "allkeys_lru"

    def test_queue(self):
        assert select_eviction_policy("queue workload") == "noeviction"

    def test_skewed(self):
        assert select_eviction_policy("skewed access") == "allkeys_lfu"

    def test_mixed(self):
        assert select_eviction_policy("mixed data") == "volatile_lru"

    def test_long_lived(self):
        assert select_eviction_policy("long-lived data") == "volatile_ttl"


class TestValidateKey:
    def test_valid_resource_id(self):
        assert validate_key("product:123") is True

    def test_valid_nested(self):
        assert validate_key("user:123:profile") is True

    def test_valid_date(self):
        assert validate_key("stats:pageviews:2024-01-01") is True

    def test_invalid(self):
        assert validate_key("Bad Key!") is False


class TestSuggestTtl:
    def test_session(self):
        assert suggest_ttl("session") == 86400

    def test_api_cache(self):
        assert suggest_ttl("api_cache") == 900

    def test_rate_limit_none(self):
        assert suggest_ttl("rate_limit") is None


class TestDetectAntiPattern:
    def test_no_ttl(self):
        assert detect_anti_pattern("keys without ttl") == "keys_without_ttl"

    def test_keys_star(self):
        assert detect_anti_pattern("using KEYS * in production") == "keys_star_in_production"

    def test_large_blob(self):
        assert detect_anti_pattern("storing a large blob") == "large_blob"

    def test_none(self):
        assert detect_anti_pattern("a normal cache") is None


class TestPlanRedisUsage:
    def test_full_plan(self):
        plan = plan_redis_usage(
            use_case="leaderboard",
            requirements="strong consistency",
            workload="general cache",
            data_type="leaderboard",
            key="scores:weekly",
        )
        assert plan.structure == "sorted_set"
        assert plan.cache_strategy == "write_through"
        assert plan.rate_limit_algo == "fixed_window"
        assert plan.eviction_policy == "allkeys_lru"
        assert plan.ttl == 86400
        assert plan.key_valid is True
        assert plan.anti_pattern is None

    def test_default_plan(self):
        plan = plan_redis_usage("leaderboard")
        assert plan.structure == "sorted_set"
        assert plan.cache_strategy == "cache_aside"
        assert plan.rate_limit_algo == "fixed_window"
        assert plan.key_valid is False


class TestFormatPlan:
    def test_structure(self):
        plan = plan_redis_usage("leaderboard", data_type="leaderboard")
        text = format_plan(plan)
        assert "Redis Usage Plan" in text
        assert "sorted_set" in text
        assert "86400s" in text

    def test_ttl_match_window(self):
        plan = plan_redis_usage("rate limit", data_type="rate_limit")
        assert "match window" in format_plan(plan)

    def test_anti_pattern_warning(self):
        plan = plan_redis_usage("cache without ttl")
        assert "WARNING anti-pattern" in format_plan(plan)


class TestTables:
    def test_tables_populated(self):
        assert len(DATA_STRUCTURE_MAP) >= 8
        assert len(CACHE_STRATEGIES) == 2
        assert len(RATE_LIMIT_ALGORITHMS) == 2
        assert len(EVICTION_POLICIES) >= 4
        assert len(ANTI_PATTERNS) >= 5
        assert len(KEY_NAMING_PATTERNS) >= 3


class TestFrozen:
    def test_plan_frozen(self):
        plan = plan_redis_usage("leaderboard")
        with pytest.raises(dataclasses.FrozenInstanceError):
            plan.structure = "string"


def test_redis_patterns_data_structures_decision():
    import capri_runtime.redis_patterns as m
    r1 = m.redis_patterns_data_structures_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.redis_patterns_data_structures_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_redis_patterns_caching_decision():
    import capri_runtime.redis_patterns as m
    r1 = m.redis_patterns_caching_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.redis_patterns_caching_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_redis_patterns_rate_limiting_decision():
    import capri_runtime.redis_patterns as m
    r1 = m.redis_patterns_rate_limiting_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.redis_patterns_rate_limiting_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_redis_patterns_eviction_decision():
    import capri_runtime.redis_patterns as m
    r1 = m.redis_patterns_eviction_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.redis_patterns_eviction_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_redis_patterns_key_naming_decision():
    import capri_runtime.redis_patterns as m
    r1 = m.redis_patterns_key_naming_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.redis_patterns_key_naming_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_redis_patterns_ttl_decision():
    import capri_runtime.redis_patterns as m
    r1 = m.redis_patterns_ttl_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.redis_patterns_ttl_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_redis_patterns_planning_decision():
    import capri_runtime.redis_patterns as m
    r1 = m.redis_patterns_planning_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.redis_patterns_planning_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_redis_patterns_anti_keys_without_ttl_decision():
    import capri_runtime.redis_patterns as m
    r1 = m.redis_patterns_anti_keys_without_ttl_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.redis_patterns_anti_keys_without_ttl_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_redis_patterns_anti_keys_star_in_production_decision():
    import capri_runtime.redis_patterns as m
    r1 = m.redis_patterns_anti_keys_star_in_production_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.redis_patterns_anti_keys_star_in_production_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_redis_patterns_anti_large_blob_decision():
    import capri_runtime.redis_patterns as m
    r1 = m.redis_patterns_anti_large_blob_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.redis_patterns_anti_large_blob_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_redis_patterns_anti_single_redis_for_everything_decision():
    import capri_runtime.redis_patterns as m
    r1 = m.redis_patterns_anti_single_redis_for_everything_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.redis_patterns_anti_single_redis_for_everything_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_redis_patterns_anti_flushall_decision():
    import capri_runtime.redis_patterns as m
    r1 = m.redis_patterns_anti_flushall_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.redis_patterns_anti_flushall_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
