"""Laravel Patterns patterns core (S701).

Deterministic, stdlib-only model of ECC's `laravel-patterns` skill: Laravel architecture patterns for routing, controllers, Eloquent ORM, service layers, queues, events, caching, and API resources The adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented anti-patterns
  (fat_controllers, n_plus_one_queries, sync_queue_processing, missing_cache_tags, direct_model_access, missing_events);
* ``LaravelPatternsReview`` / ``review_laravel_patterns_code(code)`` -> a deterministic review;
  ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
"AREA_ROUTING", "AREA_ELOQUENT", "AREA_SERVICES", "AREA_QUEUES", "AREA_EVENTS", "AREA_CACHING",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "LaravelPatternsReview", "review_laravel_patterns_code", "format_review",
]

AREA_ROUTING = "routing_controllers"
AREA_ELOQUENT = "eloquent_orm"
AREA_SERVICES = "service_layer"
AREA_QUEUES = "queues"
AREA_EVENTS = "events"
AREA_CACHING = "caching"

PATTERN_AREAS: Dict[str, str] = {
    AREA_ROUTING: 'Routing and controllers: route definitions, controller actions, and middleware',
    AREA_ELOQUENT: 'Eloquent ORM: models, relationships, scopes, and query optimization',
    AREA_SERVICES: 'Service layer: business logic outside controllers',
    AREA_QUEUES: 'Queues: job dispatching, retries, and async processing',
    AREA_EVENTS: 'Events: event dispatching, listeners, and decoupled communication',
    AREA_CACHING: 'Caching: cache drivers, tags, and cache invalidation',
}

IDIOMS: Dict[str, str] = {
    AREA_ROUTING: 'Define routes with controller actions and middleware',
    AREA_ELOQUENT: 'Use Eloquent models with relationships and scopes',
    AREA_SERVICES: 'Move business logic to a service layer',
    AREA_QUEUES: 'Dispatch jobs to queues for async processing',
    AREA_EVENTS: 'Use events and listeners for decoupled communication',
    AREA_CACHING: 'Cache with appropriate drivers and tag invalidation',
}

ANTI_PATTERNS: Dict[str, str] = {
    'fat_controllers': 'Business logic in controllers',
    'n_plus_one_queries': 'N+1 queries in Eloquent',
    'sync_queue_processing': 'Sync queue processing in production',
    'missing_cache_tags': 'Cache without invalidation tags',
    'direct_model_access': 'Direct model access in views',
    'missing_events': 'Missing event decoupling',
}

def _check_fat_controllers(code: str) -> bool:
    if not re.search(r"business\ logic\ placed\ inside\ controllers\ instead\ of\ a\ service\ layer", code, re.IGNORECASE):
        return False
    return not re.search(r"\bbusiness\ logic\ placed\ in\ a\ service\ layer\ outside\ controllers\b", code, re.IGNORECASE)

def _check_n_plus_one_queries(code: str) -> bool:
    if not re.search(r"n\ plus\ one\ queries\ executed\ in\ eloquent\ relationships", code, re.IGNORECASE):
        return False
    return not re.search(r"\beloquent\ relationships\ optimized\ with\ with\ or\ load\b", code, re.IGNORECASE)

def _check_sync_queue_processing(code: str) -> bool:
    if not re.search(r"queue\ jobs\ processed\ synchronously\ in\ production", code, re.IGNORECASE):
        return False
    return not re.search(r"\bqueue\ jobs\ dispatched\ and\ processed\ asynchronously\b", code, re.IGNORECASE)

def _check_missing_cache_tags(code: str) -> bool:
    if not re.search(r"cache\ entries\ stored\ without\ invalidation\ tags", code, re.IGNORECASE):
        return False
    return not re.search(r"\bcache\ entries\ tagged\ with\ invalidation\ tags\b", code, re.IGNORECASE)

def _check_direct_model_access(code: str) -> bool:
    if not re.search(r"models\ accessed\ directly\ in\ views\ without\ controller\ mediation", code, re.IGNORECASE):
        return False
    return not re.search(r"\bmodels\ accessed\ through\ controllers\ and\ service\ layer\b", code, re.IGNORECASE)

def _check_missing_events(code: str) -> bool:
    if not re.search(r"logic\ coupled\ without\ event\ dispatching", code, re.IGNORECASE):
        return False
    return not re.search(r"\blogic\ decoupled\ through\ events\ and\ listeners\b", code, re.IGNORECASE)


_ANTI_CHECKS = {
    'fat_controllers': _check_fat_controllers,
    'n_plus_one_queries': _check_n_plus_one_queries,
    'sync_queue_processing': _check_sync_queue_processing,
    'missing_cache_tags': _check_missing_cache_tags,
    'direct_model_access': _check_direct_model_access,
    'missing_events': _check_missing_events
}

_CLASSIFY_SIGNALS = {
    AREA_ROUTING: ['routing and controllers', 'route definitions', 'controller actions', 'middleware'],
    AREA_ELOQUENT: ['eloquent orm', 'models', 'relationships', 'scopes', 'query optimization'],
    AREA_SERVICES: ['service layer', 'business logic', 'service methods'],
    AREA_QUEUES: ['queues', 'job dispatching', 'retries', 'async processing'],
    AREA_EVENTS: ['events', 'event dispatching', 'listeners', 'decoupled communication'],
    AREA_CACHING: ['caching', 'cache drivers', 'tags', 'cache invalidation'],
}


def classify_pattern_area(concern: str) -> str:
    """Return the canonical area for a concern string."""
    c = concern.strip().lower()
    for area in (AREA_ROUTING, AREA_ELOQUENT, AREA_SERVICES, AREA_QUEUES, AREA_EVENTS, AREA_CACHING):
        for sig in _CLASSIFY_SIGNALS[area]:
            if sig in c:
                return area
    return AREA_ROUTING


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_ROUTING])


def detect_anti_pattern(code: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            hits.append(name)
    return sorted(hits)


@dataclass(frozen=True)
class LaravelPatternsReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_laravel_patterns_code(code: str) -> LaravelPatternsReview:
    area = classify_pattern_area(code)
    return LaravelPatternsReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: LaravelPatternsReview) -> str:
    lines = ["# Laravel Patterns Review", ""]
    lines.append(f"area: {review.area}")
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    else:
        lines.append("anti-patterns: none")
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
