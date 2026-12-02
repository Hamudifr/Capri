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
    "RedisPlan",
    "plan_redis_usage",
    "format_plan",
]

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
