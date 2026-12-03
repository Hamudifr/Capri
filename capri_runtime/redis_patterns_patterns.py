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
]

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
