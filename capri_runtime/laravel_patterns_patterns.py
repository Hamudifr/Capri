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
"laravel_patterns_patterns_routing_controllers_decision", "laravel_patterns_patterns_eloquent_orm_decision", "laravel_patterns_patterns_service_layer_decision", "laravel_patterns_patterns_queues_decision", "laravel_patterns_patterns_events_decision", "laravel_patterns_patterns_caching_decision", "laravel_patterns_patterns_anti_fat_controllers_decision", "laravel_patterns_patterns_anti_n_plus_one_queries_decision", "laravel_patterns_patterns_anti_sync_queue_processing_decision", "laravel_patterns_patterns_anti_missing_cache_tags_decision", "laravel_patterns_patterns_anti_direct_model_access_decision", "laravel_patterns_patterns_anti_missing_events_decision", ]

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


def laravel_patterns_patterns_routing_controllers_decision(ok: bool) -> dict:
    """Decide the routing_controllers decision.

    Grounded in the laravel_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"routing_controllers": bool, "reason": str}``.
    """
    if ok:
        return {"routing_controllers": True, "reason": "Define routes with controller actions and middleware"}
    return {"routing_controllers": False, "reason": "the routing_controllers idiom is not satisfied"}
def laravel_patterns_patterns_eloquent_orm_decision(ok: bool) -> dict:
    """Decide the eloquent_orm decision.

    Grounded in the laravel_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"eloquent_orm": bool, "reason": str}``.
    """
    if ok:
        return {"eloquent_orm": True, "reason": "Use Eloquent models with relationships and scopes"}
    return {"eloquent_orm": False, "reason": "the eloquent_orm idiom is not satisfied"}
def laravel_patterns_patterns_service_layer_decision(ok: bool) -> dict:
    """Decide the service_layer decision.

    Grounded in the laravel_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"service_layer": bool, "reason": str}``.
    """
    if ok:
        return {"service_layer": True, "reason": "Move business logic to a service layer"}
    return {"service_layer": False, "reason": "the service_layer idiom is not satisfied"}
def laravel_patterns_patterns_queues_decision(ok: bool) -> dict:
    """Decide the queues decision.

    Grounded in the laravel_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"queues": bool, "reason": str}``.
    """
    if ok:
        return {"queues": True, "reason": "Dispatch jobs to queues for async processing"}
    return {"queues": False, "reason": "the queues idiom is not satisfied"}
def laravel_patterns_patterns_events_decision(ok: bool) -> dict:
    """Decide the events decision.

    Grounded in the laravel_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"events": bool, "reason": str}``.
    """
    if ok:
        return {"events": True, "reason": "Use events and listeners for decoupled communication"}
    return {"events": False, "reason": "the events idiom is not satisfied"}
def laravel_patterns_patterns_caching_decision(ok: bool) -> dict:
    """Decide the caching decision.

    Grounded in the laravel_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"caching": bool, "reason": str}``.
    """
    if ok:
        return {"caching": True, "reason": "Cache with appropriate drivers and tag invalidation"}
    return {"caching": False, "reason": "the caching idiom is not satisfied"}
def laravel_patterns_patterns_anti_fat_controllers_decision(clean: bool) -> dict:
    """Decide the laravel_patterns_patterns anti-fat_controllers decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Business logic in controllers"}
    return {"clean": False, "reason": "anti-pattern present: Business logic in controllers"}
def laravel_patterns_patterns_anti_n_plus_one_queries_decision(clean: bool) -> dict:
    """Decide the laravel_patterns_patterns anti-n_plus_one_queries decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: N+1 queries in Eloquent"}
    return {"clean": False, "reason": "anti-pattern present: N+1 queries in Eloquent"}
def laravel_patterns_patterns_anti_sync_queue_processing_decision(clean: bool) -> dict:
    """Decide the laravel_patterns_patterns anti-sync_queue_processing decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Sync queue processing in production"}
    return {"clean": False, "reason": "anti-pattern present: Sync queue processing in production"}
def laravel_patterns_patterns_anti_missing_cache_tags_decision(clean: bool) -> dict:
    """Decide the laravel_patterns_patterns anti-missing_cache_tags decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Cache without invalidation tags"}
    return {"clean": False, "reason": "anti-pattern present: Cache without invalidation tags"}
def laravel_patterns_patterns_anti_direct_model_access_decision(clean: bool) -> dict:
    """Decide the laravel_patterns_patterns anti-direct_model_access decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Direct model access in views"}
    return {"clean": False, "reason": "anti-pattern present: Direct model access in views"}
def laravel_patterns_patterns_anti_missing_events_decision(clean: bool) -> dict:
    """Decide the laravel_patterns_patterns anti-missing_events decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Missing event decoupling"}
    return {"clean": False, "reason": "anti-pattern present: Missing event decoupling"}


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
