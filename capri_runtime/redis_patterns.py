"""Redis patterns core (S371).

Deterministic, stdlib-only model of ECC's redis-patterns skill: Redis data
structure patterns, caching strategies, distributed locks, rate limiting,
pub/sub, and connection management for production applications. The skill is a
quick-reference of best practices; the adoptable deterministic core is the
**selection, validation, and planning machinery**:

* ``DATA_STRUCTURE_MAP`` / ``select_structure(use_case)`` -> the Redis data
  structure for a use case (string/hash/sorted set/set/list/stream/HLL);
* ``CACHE_STRATEGIES`` / ``select_cache_strategy(requirements)`` -> cache-aside
  vs write-through;
* ``RATE_LIMIT_ALGORITHMS`` / ``select_rate_limit_algo(requirements)`` -> fixed
  window vs sliding window;
* ``EVICTION_POLICIES`` / ``select_eviction_policy(workload)`` -> the
  maxmemory-policy best fit;
* ``KEY_NAMING_PATTERNS`` / ``validate_key(key)`` -> key-naming convention
  validation;
* ``TTL_STRATEGY`` / ``suggest_ttl(data_type)`` -> suggested TTL;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(usage)`` -> anti-pattern detection;
* ``RedisPlan`` / ``plan_redis_usage(requirements)`` -> a deterministic Redis
  usage plan combining the selections;
* ``format_plan(plan)`` -> render the plan.

The redis-py/cluster execution is external; the decisions are fully
deterministic and testable.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

__all__ = [
    "DATA_STRUCTURE_MAP",
    "CACHE_STRATEGIES",
    "RATE_LIMIT_ALGORITHMS",
    "EVICTION_POLICIES",
    "KEY_NAMING_PATTERNS",
    "TTL_STRATEGY",
    "ANTI_PATTERNS",
    "select_structure",
    "select_cache_strategy",
    "select_rate_limit_algo",
    "select_eviction_policy",
    "validate_key",
    "suggest_ttl",
    "detect_anti_pattern",
    "PATTERN_AREAS", "IDIOMS",
    "classify_pattern_area", "select_idiom",
    "RedisReview", "format_review",
    "RedisPlan",
    "plan_redis_usage",
    "format_plan",
"redis_patterns_data_structures_decision", "redis_patterns_caching_decision", "redis_patterns_rate_limiting_decision", "redis_patterns_eviction_decision", "redis_patterns_key_naming_decision", "redis_patterns_ttl_decision", "redis_patterns_planning_decision", "redis_patterns_anti_keys_without_ttl_decision", "redis_patterns_anti_keys_star_in_production_decision", "redis_patterns_anti_large_blob_decision", "redis_patterns_anti_single_redis_for_everything_decision", "redis_patterns_anti_flushall_decision", ]

# Use case -> Redis data structure.
DATA_STRUCTURE_MAP: Dict[str, str] = {
    "simple_cache": "string",
    "counter": "string",
    "rate_limit": "string",
    "session": "hash",
    "leaderboard": "sorted_set",
    "unique_visitors": "set",
    "activity_feed": "list",
    "event_stream": "stream",
    "bloom_filter": "hyperloglog",
    "unique_count": "hyperloglog",
}

# Cache strategy -> when to use.
CACHE_STRATEGIES: Dict[str, str] = {
    "cache_aside": "read-heavy, tolerate slight staleness",
    "write_through": "strong consistency required",
}

# Rate-limit algorithm -> when to use.
RATE_LIMIT_ALGORITHMS: Dict[str, str] = {
    "fixed_window": "low-traffic endpoints, simple",
    "sliding_window": "accurate per-user throttling",
}

# Eviction policy -> best for.
EVICTION_POLICIES: Dict[str, str] = {
    "noeviction": "queues / critical data",
    "allkeys_lru": "general cache",
    "volatile_lru": "mixed data store",
    "allkeys_lfu": "skewed access patterns",
    "volatile_ttl": "prioritize long-lived data",
}

# Key naming conventions (regex patterns).
KEY_NAMING_PATTERNS: Dict[str, str] = {
    "resource_id_field": r"^[a-z]+:[A-Za-z0-9_]+(:[A-Za-z0-9_]+)*$",
    "namespace_resource_id": r"^[a-z]+:[a-z]+:[A-Za-z0-9_]+$",
    "resource_date": r"^[a-z]+:[a-z]+:\d{4}-\d{2}-\d{2}$",
}

# Data type -> suggested TTL (seconds).
TTL_STRATEGY: Dict[str, Optional[int]] = {
    "session": 86400,       # 24h
    "api_cache": 900,       # 15 min
    "rate_limit": None,     # match window size
    "token": 600,           # 10 min
    "leaderboard": 86400,   # up to 24h
    "static_reference": 604800,  # up to 1 week
}

# Anti-pattern -> problem.
ANTI_PATTERNS: Dict[str, str] = {
    "keys_without_ttl": "memory grows unbounded",
    "keys_star_in_production": "blocks the server (O(N))",
    "large_blob": "slow serialization, memory pressure",
    "single_redis_for_everything": "no isolation between cache & queue",
    "flushall": "wipes entire instance",
}


def select_structure(use_case: str) -> str:
    """Select the Redis data structure for a use case.

    Normalizes the use case (lowercase, spaces/hyphens -> underscores) and
    returns the structure, defaulting to ``string`` for unknown cases.
    """
    key = use_case.strip().lower().replace("-", "_").replace(" ", "_")
    return DATA_STRUCTURE_MAP.get(key, "string")


def select_cache_strategy(requirements: str) -> str:
    """Select a cache strategy from the requirement description."""
    r = requirements.strip().lower()
    if "consistency" in r or "strong" in r:
        return "write_through"
    return "cache_aside"


def select_rate_limit_algo(requirements: str) -> str:
    """Select a rate-limit algorithm from the requirement description."""
    r = requirements.strip().lower()
    if "accurate" in r or "per-user" in r or "sliding" in r:
        return "sliding_window"
    return "fixed_window"


def select_eviction_policy(workload: str) -> str:
    """Select the best-fit eviction policy for a workload."""
    w = workload.strip().lower()
    if "queue" in w or "critical" in w:
        return "noeviction"
    if "skewed" in w or "frequency" in w:
        return "allkeys_lfu"
    if "mixed" in w:
        return "volatile_lru"
    if "long-lived" in w or "ttl" in w:
        return "volatile_ttl"
    return "allkeys_lru"


def validate_key(key: str) -> bool:
    """Validate a Redis key against the naming conventions.

    Returns True if the key matches any of the documented conventions.
    """
    return any(
        re.match(pattern, key) for pattern in KEY_NAMING_PATTERNS.values()
    )


def suggest_ttl(data_type: str) -> Optional[int]:
    """Suggest a TTL (seconds) for a data type, or None to match the window."""
    dt = data_type.strip().lower().replace("-", "_").replace(" ", "_")
    return TTL_STRATEGY.get(dt, None)


def detect_anti_pattern(usage: str) -> Optional[str]:
    """Detect a documented anti-pattern in a usage description.

    Returns the anti-pattern name if detected, else None.
    """
    u = usage.strip().lower()
    checks = (
        ("keys_without_ttl", ("no ttl", "without ttl", "no ttl set")),
        ("keys_star_in_production", ("keys *", "keys(*")),
        ("large_blob", ("large blob", "100kb", ">100kb", "big blob")),
        ("single_redis_for_everything", ("single redis", "one redis for everything")),
        ("flushall", ("flushall",)),
    )
    for name, signals in checks:
        if any(sig in u for sig in signals):
            return name
    return None



AREA_DATA_STRUCTURES = "data_structures"
AREA_CACHING = "caching"
AREA_RATE_LIMITING = "rate_limiting"
AREA_EVICTION = "eviction"
AREA_KEY_NAMING = "key_naming"
AREA_TTL = "ttl"
AREA_PLANNING = "planning"

PATTERN_AREAS: Dict[str, str] = {
    AREA_DATA_STRUCTURES: "Pick the Redis data structure for the use case (string/hash/sorted set/set/list/stream/HLL)",
    AREA_CACHING: "Choose cache-aside vs write-through from the consistency requirement",
    AREA_RATE_LIMITING: "Choose fixed window vs sliding window from the throttling need",
    AREA_EVICTION: "Pick the maxmemory-policy best fit for the workload",
    AREA_KEY_NAMING: "Validate keys against the namespace:resource:id conventions",
    AREA_TTL: "Suggest a TTL per data type, or match the window for rate limits",
    AREA_PLANNING: "Compose a full Redis usage plan from the selections",
}

IDIOMS: Dict[str, str] = {
    AREA_DATA_STRUCTURES: "Select the structure via select_structure; default to string for unknown cases",
    AREA_CACHING: "Use write_through when strong consistency is required, cache_aside otherwise",
    AREA_RATE_LIMITING: "Use sliding_window for accurate per-user throttling, fixed_window for simple low-traffic",
    AREA_EVICTION: "Match the policy to the workload: noeviction for queues, allkeys_lfu for skewed access",
    AREA_KEY_NAMING: "Validate every key against the namespace:resource:id pattern before use",
    AREA_TTL: "Set a TTL per data type; leave rate-limit keys without a fixed TTL to match the window",
    AREA_PLANNING: "Compose structure, cache, rate-limit, eviction, TTL, and key checks into one plan",
}

_CLASSIFY_SIGNALS = {
    AREA_DATA_STRUCTURES: ("structure", "data structure", "sorted set", "hyperloglog", "stream"),
    AREA_CACHING: ("cache", "cache-aside", "write-through", "consistency"),
    AREA_RATE_LIMITING: ("rate limit", "throttle", "window", "per-user"),
    AREA_EVICTION: ("eviction", "maxmemory", "lru", "lfu", "policy"),
    AREA_KEY_NAMING: ("key", "naming", "namespace", "validate key"),
    AREA_TTL: ("ttl", "expiry", "expire", "lifetime"),
    AREA_PLANNING: ("plan", "usage plan", "compose"),
}


def classify_pattern_area(concern: str) -> str:
    """Classify a Redis concern into a Redis pattern area."""
    c = concern.strip().lower()
    for area in (AREA_DATA_STRUCTURES, AREA_CACHING, AREA_RATE_LIMITING,
                 AREA_EVICTION, AREA_KEY_NAMING, AREA_TTL, AREA_PLANNING):
        if any(sig in c for sig in _CLASSIFY_SIGNALS[area]):
            return area
    return AREA_DATA_STRUCTURES


def select_idiom(area: str) -> str:
    """Return the recommended technique for a Redis pattern area."""
    return IDIOMS.get(area, IDIOMS[AREA_DATA_STRUCTURES])


def redis_patterns_data_structures_decision(ok: bool) -> dict:
    """Decide the data_structures decision.

    Grounded in the redis_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"data_structures": bool, "reason": str}``.
    """
    if ok:
        return {"data_structures": True, "reason": "Select the structure via select_structure; default to string for unknown cases"}
    return {"data_structures": False, "reason": "the data_structures idiom is not satisfied"}
def redis_patterns_caching_decision(ok: bool) -> dict:
    """Decide the caching decision.

    Grounded in the redis_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"caching": bool, "reason": str}``.
    """
    if ok:
        return {"caching": True, "reason": "Use write_through when strong consistency is required, cache_aside otherwise"}
    return {"caching": False, "reason": "the caching idiom is not satisfied"}
def redis_patterns_rate_limiting_decision(ok: bool) -> dict:
    """Decide the rate_limiting decision.

    Grounded in the redis_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"rate_limiting": bool, "reason": str}``.
    """
    if ok:
        return {"rate_limiting": True, "reason": "Use sliding_window for accurate per-user throttling, fixed_window for simple low-traffic"}
    return {"rate_limiting": False, "reason": "the rate_limiting idiom is not satisfied"}
def redis_patterns_eviction_decision(ok: bool) -> dict:
    """Decide the eviction decision.

    Grounded in the redis_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"eviction": bool, "reason": str}``.
    """
    if ok:
        return {"eviction": True, "reason": "Match the policy to the workload: noeviction for queues, allkeys_lfu for skewed access"}
    return {"eviction": False, "reason": "the eviction idiom is not satisfied"}
def redis_patterns_key_naming_decision(ok: bool) -> dict:
    """Decide the key_naming decision.

    Grounded in the redis_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"key_naming": bool, "reason": str}``.
    """
    if ok:
        return {"key_naming": True, "reason": "Validate every key against the namespace:resource:id pattern before use"}
    return {"key_naming": False, "reason": "the key_naming idiom is not satisfied"}
def redis_patterns_ttl_decision(ok: bool) -> dict:
    """Decide the ttl decision.

    Grounded in the redis_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"ttl": bool, "reason": str}``.
    """
    if ok:
        return {"ttl": True, "reason": "Set a TTL per data type; leave rate-limit keys without a fixed TTL to match the window"}
    return {"ttl": False, "reason": "the ttl idiom is not satisfied"}
def redis_patterns_planning_decision(ok: bool) -> dict:
    """Decide the planning decision.

    Grounded in the redis_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"planning": bool, "reason": str}``.
    """
    if ok:
        return {"planning": True, "reason": "Compose structure, cache, rate-limit, eviction, TTL, and key checks into one plan"}
    return {"planning": False, "reason": "the planning idiom is not satisfied"}
def redis_patterns_anti_keys_without_ttl_decision(clean: bool) -> dict:
    """Decide the redis_patterns anti-keys_without_ttl decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: memory grows unbounded"}
    return {"clean": False, "reason": "anti-pattern present: memory grows unbounded"}
def redis_patterns_anti_keys_star_in_production_decision(clean: bool) -> dict:
    """Decide the redis_patterns anti-keys_star_in_production decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: blocks the server (O(N))"}
    return {"clean": False, "reason": "anti-pattern present: blocks the server (O(N))"}
def redis_patterns_anti_large_blob_decision(clean: bool) -> dict:
    """Decide the redis_patterns anti-large_blob decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: slow serialization, memory pressure"}
    return {"clean": False, "reason": "anti-pattern present: slow serialization, memory pressure"}
def redis_patterns_anti_single_redis_for_everything_decision(clean: bool) -> dict:
    """Decide the redis_patterns anti-single_redis_for_everything decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: no isolation between cache & queue"}
    return {"clean": False, "reason": "anti-pattern present: no isolation between cache & queue"}
def redis_patterns_anti_flushall_decision(clean: bool) -> dict:
    """Decide the redis_patterns anti-flushall decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: wipes entire instance"}
    return {"clean": False, "reason": "anti-pattern present: wipes entire instance"}


@dataclass(frozen=True)
class RedisReview:
    """A deterministic Redis code review."""

    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def format_review(review: RedisReview) -> str:
    """Render the Redis code review report."""
    lines = ["# Redis Pattern Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    if review.anti_patterns:
        lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}")
    else:
        lines.append("- anti-patterns: none")
    return "\n".join(lines) + "\n"


@dataclass(frozen=True)
class RedisPlan:
    """A deterministic Redis usage plan."""

    use_case: str
    structure: str
    cache_strategy: str
    rate_limit_algo: str
    eviction_policy: str
    ttl: Optional[int]
    key_valid: bool
    anti_pattern: Optional[str]


def plan_redis_usage(
    use_case: str,
    requirements: str = "",
    workload: str = "",
    data_type: str = "",
    key: str = "",
) -> RedisPlan:
    """Compose a deterministic Redis usage plan from the inputs."""
    return RedisPlan(
        use_case=use_case,
        structure=select_structure(use_case),
        cache_strategy=select_cache_strategy(requirements),
        rate_limit_algo=select_rate_limit_algo(requirements),
        eviction_policy=select_eviction_policy(workload),
        ttl=suggest_ttl(data_type),
        key_valid=validate_key(key) if key else False,
        anti_pattern=detect_anti_pattern(usage=use_case + " " + requirements),
    )


def format_plan(plan: RedisPlan) -> str:
    """Render the Redis usage plan."""
    lines = ["# Redis Usage Plan", ""]
    lines.append(f"- use case: {plan.use_case}")
    lines.append(f"- structure: {plan.structure}")
    lines.append(f"- cache strategy: {plan.cache_strategy}")
    lines.append(f"- rate limit: {plan.rate_limit_algo}")
    lines.append(f"- eviction policy: {plan.eviction_policy}")
    ttl_str = f"{plan.ttl}s" if plan.ttl is not None else "match window"
    lines.append(f"- ttl: {ttl_str}")
    lines.append(f"- key valid: {plan.key_valid}")
    if plan.anti_pattern:
        lines.append(f"- WARNING anti-pattern: {plan.anti_pattern}")
    return "\n".join(lines) + "\n"
