"""Redis Patterns patterns core (S729).

Deterministic, stdlib-only model of ECC's `redis-patterns` skill: Redis data structure patterns, caching strategies, cache invalidation, session storage, rate limiting, and pub/sub with streams for production applications The adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented anti-patterns
  (wrong_structure, no_ttl, ungrouped_invalidation, session_no_ttl, race_condition_limit, pubsub_for_durable);
* ``RedisPatternsReview`` / ``review_redis_patterns_code(code)`` -> a deterministic review;
  ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
"AREA_STRUCTS", "AREA_CACHE", "AREA_INVALIDATION", "AREA_SESSIONS", "AREA_RATE", "AREA_PUBSUB",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "RedisPatternsReview", "review_redis_patterns_code", "format_review",
"redis_patterns_patterns_data_structures_decision", "redis_patterns_patterns_caching_strategies_decision", "redis_patterns_patterns_cache_invalidation_decision", "redis_patterns_patterns_session_storage_decision", "redis_patterns_patterns_rate_limiting_decision", "redis_patterns_patterns_pubsub_streams_decision", "redis_patterns_patterns_anti_wrong_structure_decision", "redis_patterns_patterns_anti_no_ttl_decision", "redis_patterns_patterns_anti_ungrouped_invalidation_decision", "redis_patterns_patterns_anti_session_no_ttl_decision", "redis_patterns_patterns_anti_race_condition_limit_decision", "redis_patterns_patterns_anti_pubsub_for_durable_decision", ]

AREA_STRUCTS = "data_structures"
AREA_CACHE = "caching_strategies"
AREA_INVALIDATION = "cache_invalidation"
AREA_SESSIONS = "session_storage"
AREA_RATE = "rate_limiting"
AREA_PUBSUB = "pubsub_streams"

PATTERN_AREAS: Dict[str, str] = {
    AREA_STRUCTS: 'Data structures: choosing strings, hashes, sets, sorted sets, lists, and streams',
    AREA_CACHE: 'Caching strategies: cache-aside, write-through, and TTL management',
    AREA_INVALIDATION: 'Cache invalidation: tag-based invalidation and pipeline-based deletion',
    AREA_SESSIONS: 'Session storage: session keys, hashes, TTLs, and deletion',
    AREA_RATE: 'Rate limiting: fixed and sliding window counters with pipelines',
    AREA_PUBSUB: 'Pub/Sub and streams: pub/sub messaging and Redis Streams event flows',
}

IDIOMS: Dict[str, str] = {
    AREA_STRUCTS: 'Pick the data structure from the cheat sheet for each use case',
    AREA_CACHE: 'Use cache-aside with TTLs and write-through for hot data',
    AREA_INVALIDATION: 'Group related keys under tags and invalidate with pipelines',
    AREA_SESSIONS: 'Store sessions as hashes with TTLs and delete on signout',
    AREA_RATE: 'Count requests in pipelines with expires and cap per window',
    AREA_PUBSUB: 'Use pub/sub for messages and streams for durable event flows',
}

ANTI_PATTERNS: Dict[str, str] = {
    'wrong_structure': 'Wrong data structure for the use case',
    'no_ttl': 'Cache entries without TTL',
    'ungrouped_invalidation': 'Invalidation without tag grouping',
    'session_no_ttl': 'Sessions without expiry',
    'race_condition_limit': 'Race-prone rate limiting without pipelines',
    'pubsub_for_durable': 'Pub/sub used for durable events',
}

def _check_wrong_structure(code: str) -> bool:
    if not re.search(r"wrong\ data\ structure\ chosen\ for\ the\ use\ case", code, re.IGNORECASE):
        return False
    return not re.search(r"\bdata\ structure\ chosen\ from\ the\ cheat\ sheet\ for\ the\ use\ case\b", code, re.IGNORECASE)

def _check_no_ttl(code: str) -> bool:
    if not re.search(r"cache\ entries\ set\ without\ ttl\ expiry", code, re.IGNORECASE):
        return False
    return not re.search(r"\bcache\ entries\ set\ with\ ttl\ expiry\b", code, re.IGNORECASE)

def _check_ungrouped_invalidation(code: str) -> bool:
    if not re.search(r"cache\ invalidation\ performed\ without\ tag\ grouping", code, re.IGNORECASE):
        return False
    return not re.search(r"\bcache\ invalidation\ performed\ with\ tag\ grouping\b", code, re.IGNORECASE)

def _check_session_no_ttl(code: str) -> bool:
    if not re.search(r"session\ keys\ stored\ without\ expiry\ ttl", code, re.IGNORECASE):
        return False
    return not re.search(r"\bsession\ keys\ stored\ with\ expiry\ ttl\b", code, re.IGNORECASE)

def _check_race_condition_limit(code: str) -> bool:
    if not re.search(r"rate\ limit\ counters\ updated\ without\ pipeline\ atomicity", code, re.IGNORECASE):
        return False
    return not re.search(r"\brate\ limit\ counters\ updated\ through\ pipelines\b", code, re.IGNORECASE)

def _check_pubsub_for_durable(code: str) -> bool:
    if not re.search(r"pub\ sub\ used\ for\ durable\ events\ instead\ of\ streams", code, re.IGNORECASE):
        return False
    return not re.search(r"\bredis\ streams\ used\ for\ durable\ events\b", code, re.IGNORECASE)


_ANTI_CHECKS = {
    'wrong_structure': _check_wrong_structure,
    'no_ttl': _check_no_ttl,
    'ungrouped_invalidation': _check_ungrouped_invalidation,
    'session_no_ttl': _check_session_no_ttl,
    'race_condition_limit': _check_race_condition_limit,
    'pubsub_for_durable': _check_pubsub_for_durable
}

_CLASSIFY_SIGNALS = {
    AREA_STRUCTS: ['data structures', 'structure cheat sheet', 'structure choice'],
    AREA_CACHE: ['caching strategies', 'cache aside', 'write through'],
    AREA_INVALIDATION: ['cache invalidation', 'tag invalidation', 'invalidation tags'],
    AREA_SESSIONS: ['session storage', 'session keys', 'session ttl'],
    AREA_RATE: ['rate limiting', 'fixed window', 'throttling'],
    AREA_PUBSUB: ['pubsub streams', 'pub sub', 'redis streams'],
}


def classify_pattern_area(concern: str) -> str:
    """Return the canonical area for a concern string."""
    c = concern.strip().lower()
    for area in (AREA_STRUCTS, AREA_CACHE, AREA_INVALIDATION, AREA_SESSIONS, AREA_RATE, AREA_PUBSUB):
        for sig in _CLASSIFY_SIGNALS[area]:
            if sig in c:
                return area
    return AREA_STRUCTS


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_STRUCTS])


def detect_anti_pattern(code: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            hits.append(name)
    return sorted(hits)


def redis_patterns_patterns_data_structures_decision(ok: bool) -> dict:
    """Decide the data_structures decision.

    Grounded in the redis_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"data_structures": bool, "reason": str}``.
    """
    if ok:
        return {"data_structures": True, "reason": "Pick the data structure from the cheat sheet for each use case"}
    return {"data_structures": False, "reason": "the data_structures idiom is not satisfied"}
def redis_patterns_patterns_caching_strategies_decision(ok: bool) -> dict:
    """Decide the caching_strategies decision.

    Grounded in the redis_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"caching_strategies": bool, "reason": str}``.
    """
    if ok:
        return {"caching_strategies": True, "reason": "Use cache-aside with TTLs and write-through for hot data"}
    return {"caching_strategies": False, "reason": "the caching_strategies idiom is not satisfied"}
def redis_patterns_patterns_cache_invalidation_decision(ok: bool) -> dict:
    """Decide the cache_invalidation decision.

    Grounded in the redis_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"cache_invalidation": bool, "reason": str}``.
    """
    if ok:
        return {"cache_invalidation": True, "reason": "Group related keys under tags and invalidate with pipelines"}
    return {"cache_invalidation": False, "reason": "the cache_invalidation idiom is not satisfied"}
def redis_patterns_patterns_session_storage_decision(ok: bool) -> dict:
    """Decide the session_storage decision.

    Grounded in the redis_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"session_storage": bool, "reason": str}``.
    """
    if ok:
        return {"session_storage": True, "reason": "Store sessions as hashes with TTLs and delete on signout"}
    return {"session_storage": False, "reason": "the session_storage idiom is not satisfied"}
def redis_patterns_patterns_rate_limiting_decision(ok: bool) -> dict:
    """Decide the rate_limiting decision.

    Grounded in the redis_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"rate_limiting": bool, "reason": str}``.
    """
    if ok:
        return {"rate_limiting": True, "reason": "Count requests in pipelines with expires and cap per window"}
    return {"rate_limiting": False, "reason": "the rate_limiting idiom is not satisfied"}
def redis_patterns_patterns_pubsub_streams_decision(ok: bool) -> dict:
    """Decide the pubsub_streams decision.

    Grounded in the redis_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"pubsub_streams": bool, "reason": str}``.
    """
    if ok:
        return {"pubsub_streams": True, "reason": "Use pub/sub for messages and streams for durable event flows"}
    return {"pubsub_streams": False, "reason": "the pubsub_streams idiom is not satisfied"}
def redis_patterns_patterns_anti_wrong_structure_decision(clean: bool) -> dict:
    """Decide the redis_patterns_patterns anti-wrong_structure decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Wrong data structure for the use case"}
    return {"clean": False, "reason": "anti-pattern present: Wrong data structure for the use case"}
def redis_patterns_patterns_anti_no_ttl_decision(clean: bool) -> dict:
    """Decide the redis_patterns_patterns anti-no_ttl decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Cache entries without TTL"}
    return {"clean": False, "reason": "anti-pattern present: Cache entries without TTL"}
def redis_patterns_patterns_anti_ungrouped_invalidation_decision(clean: bool) -> dict:
    """Decide the redis_patterns_patterns anti-ungrouped_invalidation decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Invalidation without tag grouping"}
    return {"clean": False, "reason": "anti-pattern present: Invalidation without tag grouping"}
def redis_patterns_patterns_anti_session_no_ttl_decision(clean: bool) -> dict:
    """Decide the redis_patterns_patterns anti-session_no_ttl decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Sessions without expiry"}
    return {"clean": False, "reason": "anti-pattern present: Sessions without expiry"}
def redis_patterns_patterns_anti_race_condition_limit_decision(clean: bool) -> dict:
    """Decide the redis_patterns_patterns anti-race_condition_limit decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Race-prone rate limiting without pipelines"}
    return {"clean": False, "reason": "anti-pattern present: Race-prone rate limiting without pipelines"}
def redis_patterns_patterns_anti_pubsub_for_durable_decision(clean: bool) -> dict:
    """Decide the redis_patterns_patterns anti-pubsub_for_durable decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Pub/sub used for durable events"}
    return {"clean": False, "reason": "anti-pattern present: Pub/sub used for durable events"}


@dataclass(frozen=True)
class RedisPatternsReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_redis_patterns_code(code: str) -> RedisPatternsReview:
    area = classify_pattern_area(code)
    return RedisPatternsReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: RedisPatternsReview) -> str:
    lines = ["# Redis Patterns Review", ""]
    lines.append(f"area: {review.area}")
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    else:
        lines.append("anti-patterns: none")
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
