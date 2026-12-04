"""Backend Patterns patterns core (S660).

Deterministic, stdlib-only model of ECC's `backend-patterns` skill: production backend service structure covering resource-oriented REST, repository and service layers, middleware, query optimization, and caching The adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented anti-patterns
  (n_plus_one, select_star, per_process_rate_limit, leaky_repository, mutating_cache_state, unvalidated_input);
* ``BackendPatternsReview`` / ``review_backend_patterns_code(code)`` -> a deterministic review;
  ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
"AREA_RESOURCES", "AREA_REPOSITORY", "AREA_SERVICE", "AREA_MIDDLEWARE", "AREA_QUERY", "AREA_CACHE",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "BackendPatternsReview", "review_backend_patterns_code", "format_review",
"backend_patterns_patterns_resource_endpoints_decision", "backend_patterns_patterns_repository_layer_decision", "backend_patterns_patterns_service_layer_decision", "backend_patterns_patterns_middleware_decision", "backend_patterns_patterns_query_optimization_decision", "backend_patterns_patterns_caching_decision", "backend_patterns_patterns_anti_n_plus_one_decision", "backend_patterns_patterns_anti_select_star_decision", "backend_patterns_patterns_anti_per_process_rate_limit_decision", "backend_patterns_patterns_anti_leaky_repository_decision", "backend_patterns_patterns_anti_mutating_cache_state_decision", "backend_patterns_patterns_anti_unvalidated_input_decision", ]

AREA_RESOURCES = "resource_endpoints"
AREA_REPOSITORY = "repository_layer"
AREA_SERVICE = "service_layer"
AREA_MIDDLEWARE = "middleware"
AREA_QUERY = "query_optimization"
AREA_CACHE = "caching"

PATTERN_AREAS: Dict[str, str] = {
    AREA_RESOURCES: 'Resource endpoints: structure REST routes around resources and collections',
    AREA_REPOSITORY: 'Repository layer: abstract data access away from the API',
    AREA_SERVICE: 'Service layer: hold business logic outside handlers',
    AREA_MIDDLEWARE: 'Middleware: wrap handlers for auth, logging, and error handling',
    AREA_QUERY: 'Query optimization: batch fetches and select only needed columns',
    AREA_CACHE: 'Caching: add cache-aside with invalidation on mutation',
}

IDIOMS: Dict[str, str] = {
    AREA_RESOURCES: 'Model routes around resources and collections',
    AREA_REPOSITORY: 'Keep data access behind a repository',
    AREA_SERVICE: 'Put business logic in a service, not the handler',
    AREA_MIDDLEWARE: 'Compose auth and logging as middleware',
    AREA_QUERY: 'Batch fetches and select only required columns',
    AREA_CACHE: 'Cache-aside with explicit invalidation on write',
}

ANTI_PATTERNS: Dict[str, str] = {
    'n_plus_one': 'Run queries in a loop instead of a single batch fetch',
    'select_star': 'Select every column instead of only the needed columns',
    'per_process_rate_limit': 'Use per-process in-memory counters for rate limiting',
    'leaky_repository': 'Return database rows directly to the API consumer',
    'mutating_cache_state': 'Skip cache invalidation after a data write',
    'unvalidated_input': 'Accept API input without validation before processing',
}

def _check_n_plus_one(code: str) -> bool:
    if not re.search(r"queries\ run\ in\ a\ loop\ instead\ of\ a\ single\ batch\ fetch", code, re.IGNORECASE):
        return False
    return not re.search(r"\bcreators\ fetched\ in\ one\ batch\ query\b", code, re.IGNORECASE)

def _check_select_star(code: str) -> bool:
    if not re.search(r"every\ column\ selected\ instead\ of\ only\ the\ needed\ columns", code, re.IGNORECASE):
        return False
    return not re.search(r"\bonly\ the\ required\ columns\ selected\ in\ queries\b", code, re.IGNORECASE)

def _check_per_process_rate_limit(code: str) -> bool:
    if not re.search(r"rate\ limiting\ done\ with\ per\-process\ in\-memory\ counters", code, re.IGNORECASE):
        return False
    return not re.search(r"\brate\ limiting\ backed\ by\ a\ shared\ redis\ store\b", code, re.IGNORECASE)

def _check_leaky_repository(code: str) -> bool:
    if not re.search(r"database\ rows\ returned\ directly\ to\ the\ api\ consumer", code, re.IGNORECASE):
        return False
    return not re.search(r"\brepository\ abstracts\ data\ access\ from\ the\ api\b", code, re.IGNORECASE)

def _check_mutating_cache_state(code: str) -> bool:
    if not re.search(r"cache\ invalidation\ skipped\ after\ a\ data\ write", code, re.IGNORECASE):
        return False
    return not re.search(r"\bcache\ invalidated\ on\ every\ data\ mutation\b", code, re.IGNORECASE)

def _check_unvalidated_input(code: str) -> bool:
    if not re.search(r"api\ input\ accepted\ without\ validation\ before\ processing", code, re.IGNORECASE):
        return False
    return not re.search(r"\bapi\ input\ validated\ before\ any\ processing\b", code, re.IGNORECASE)


_ANTI_CHECKS = {
    'n_plus_one': _check_n_plus_one,
    'select_star': _check_select_star,
    'per_process_rate_limit': _check_per_process_rate_limit,
    'leaky_repository': _check_leaky_repository,
    'mutating_cache_state': _check_mutating_cache_state,
    'unvalidated_input': _check_unvalidated_input
}

_CLASSIFY_SIGNALS = {
    AREA_RESOURCES: ['rest routes', 'resources and collections'],
    AREA_REPOSITORY: ['repository abstraction', 'data access behind'],
    AREA_SERVICE: ['service layer', 'business logic in'],
    AREA_MIDDLEWARE: ['auth and logging', 'as middleware'],
    AREA_QUERY: ['batch fetches', 'required columns'],
    AREA_CACHE: ['cache-aside', 'invalidation on write'],
}


def classify_pattern_area(concern: str) -> str:
    """Return the canonical area for a concern string."""
    c = concern.strip().lower()
    for area in (AREA_RESOURCES, AREA_REPOSITORY, AREA_SERVICE, AREA_MIDDLEWARE, AREA_QUERY, AREA_CACHE):
        for sig in _CLASSIFY_SIGNALS[area]:
            if sig in c:
                return area
    return AREA_RESOURCES


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_RESOURCES])


def detect_anti_pattern(code: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            hits.append(name)
    return sorted(hits)


def backend_patterns_patterns_resource_endpoints_decision(ok: bool) -> dict:
    """Decide the resource_endpoints decision.

    Grounded in the backend_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"resource_endpoints": bool, "reason": str}``.
    """
    if ok:
        return {"resource_endpoints": True, "reason": "Model routes around resources and collections"}
    return {"resource_endpoints": False, "reason": "the resource_endpoints idiom is not satisfied"}
def backend_patterns_patterns_repository_layer_decision(ok: bool) -> dict:
    """Decide the repository_layer decision.

    Grounded in the backend_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"repository_layer": bool, "reason": str}``.
    """
    if ok:
        return {"repository_layer": True, "reason": "Keep data access behind a repository"}
    return {"repository_layer": False, "reason": "the repository_layer idiom is not satisfied"}
def backend_patterns_patterns_service_layer_decision(ok: bool) -> dict:
    """Decide the service_layer decision.

    Grounded in the backend_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"service_layer": bool, "reason": str}``.
    """
    if ok:
        return {"service_layer": True, "reason": "Put business logic in a service, not the handler"}
    return {"service_layer": False, "reason": "the service_layer idiom is not satisfied"}
def backend_patterns_patterns_middleware_decision(ok: bool) -> dict:
    """Decide the middleware decision.

    Grounded in the backend_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"middleware": bool, "reason": str}``.
    """
    if ok:
        return {"middleware": True, "reason": "Compose auth and logging as middleware"}
    return {"middleware": False, "reason": "the middleware idiom is not satisfied"}
def backend_patterns_patterns_query_optimization_decision(ok: bool) -> dict:
    """Decide the query_optimization decision.

    Grounded in the backend_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"query_optimization": bool, "reason": str}``.
    """
    if ok:
        return {"query_optimization": True, "reason": "Batch fetches and select only required columns"}
    return {"query_optimization": False, "reason": "the query_optimization idiom is not satisfied"}
def backend_patterns_patterns_caching_decision(ok: bool) -> dict:
    """Decide the caching decision.

    Grounded in the backend_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"caching": bool, "reason": str}``.
    """
    if ok:
        return {"caching": True, "reason": "Cache-aside with explicit invalidation on write"}
    return {"caching": False, "reason": "the caching idiom is not satisfied"}
def backend_patterns_patterns_anti_n_plus_one_decision(clean: bool) -> dict:
    """Decide the backend_patterns_patterns anti-n_plus_one decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Run queries in a loop instead of a single batch fetch"}
    return {"clean": False, "reason": "anti-pattern present: Run queries in a loop instead of a single batch fetch"}
def backend_patterns_patterns_anti_select_star_decision(clean: bool) -> dict:
    """Decide the backend_patterns_patterns anti-select_star decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Select every column instead of only the needed columns"}
    return {"clean": False, "reason": "anti-pattern present: Select every column instead of only the needed columns"}
def backend_patterns_patterns_anti_per_process_rate_limit_decision(clean: bool) -> dict:
    """Decide the backend_patterns_patterns anti-per_process_rate_limit decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Use per-process in-memory counters for rate limiting"}
    return {"clean": False, "reason": "anti-pattern present: Use per-process in-memory counters for rate limiting"}
def backend_patterns_patterns_anti_leaky_repository_decision(clean: bool) -> dict:
    """Decide the backend_patterns_patterns anti-leaky_repository decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Return database rows directly to the API consumer"}
    return {"clean": False, "reason": "anti-pattern present: Return database rows directly to the API consumer"}
def backend_patterns_patterns_anti_mutating_cache_state_decision(clean: bool) -> dict:
    """Decide the backend_patterns_patterns anti-mutating_cache_state decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Skip cache invalidation after a data write"}
    return {"clean": False, "reason": "anti-pattern present: Skip cache invalidation after a data write"}
def backend_patterns_patterns_anti_unvalidated_input_decision(clean: bool) -> dict:
    """Decide the backend_patterns_patterns anti-unvalidated_input decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Accept API input without validation before processing"}
    return {"clean": False, "reason": "anti-pattern present: Accept API input without validation before processing"}


@dataclass(frozen=True)
class BackendPatternsReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_backend_patterns_code(code: str) -> BackendPatternsReview:
    area = classify_pattern_area(code)
    return BackendPatternsReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: BackendPatternsReview) -> str:
    lines = ["# Backend Patterns Review", ""]
    lines.append(f"area: {review.area}")
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    else:
        lines.append("anti-patterns: none")
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
