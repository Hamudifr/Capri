"""Backend development patterns core (S394).

Deterministic, stdlib-only model of ECC's `backend-patterns` skill: API
design, repository/service/controller layers, database query
optimization, caching, error handling, auth, rate limiting, background
jobs, and logging for Node.js/Express/Next.js backends. The skill ships
code examples and prose; the adoptable deterministic core is the
**classification, idiom selection, anti-pattern detection, and review
machinery**:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> the backend
  pattern area a concern or code snippet belongs to;
* ``IDIOMS`` / ``select_idiom(area)`` -> the recommended technique for an
  area;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> detect documented
  anti-patterns (select-all columns, N+1 queries, per-process in-memory
  rate limiting, missing cache invalidation, missing auth, broad error
  swallow, unstructured logging);
* ``BackendReview`` / ``review_backend_code(code)`` -> a deterministic
  review combining area classification, detected anti-patterns, and idiom
  recommendations;
* ``format_review(review)`` -> render the review report.

The backend runtime is external; classification and detection are fully
deterministic and testable.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_API", "AREA_LAYERS", "AREA_DATABASE", "AREA_CACHING",
    "AREA_ERRORS", "AREA_AUTH", "AREA_QUEUES", "AREA_LOGGING",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "BackendReview", "review_backend_code", "format_review",
"layer_separation_decision", ]

AREA_API = "api_design"
AREA_LAYERS = "layers"
AREA_DATABASE = "database"
AREA_CACHING = "caching"
AREA_ERRORS = "error_handling"
AREA_AUTH = "auth_rate_limiting"
AREA_QUEUES = "background_jobs"
AREA_LOGGING = "logging_monitoring"

PATTERN_AREAS: Dict[str, str] = {
    AREA_API: "RESTful resource URLs, query params for filtering/sorting/pagination",
    AREA_LAYERS: "repository, service, controller separation; middleware pipeline",
    AREA_DATABASE: "select only needed columns, N+1 prevention, indexing, transactions",
    AREA_CACHING: "cache-aside, Redis caching layer, cache invalidation",
    AREA_ERRORS: "centralized error handler, retry with exponential backoff",
    AREA_AUTH: "JWT validation, role-based access control, shared-store rate limiting",
    AREA_QUEUES: "job queue pattern, async processing, non-blocking handlers",
    AREA_LOGGING: "structured logging with request context and correlation ids",
}

# Recommended technique per area.
IDIOMS: Dict[str, str] = {
    AREA_API: "Use resource-based URLs and query parameters for filtering, sorting, and pagination",
    AREA_LAYERS: "Separate repository, service, and controller layers; use middleware for cross-cutting concerns",
    AREA_DATABASE: "Select only needed columns, batch fetch to prevent N+1, and wrap multi-step writes in transactions",
    AREA_CACHING: "Use cache-aside with a Redis layer and invalidate the cache on write",
    AREA_ERRORS: "Handle errors centrally with a typed ApiError and retry transient failures with exponential backoff",
    AREA_AUTH: "Validate JWTs, encode coarse rules in RBAC guards, and rate-limit via a shared store",
    AREA_QUEUES: "Offload work to a job queue so handlers do not block on async processing",
    AREA_LOGGING: "Emit structured logs with a requestId and method/path context",
}

# Anti-pattern -> detection predicate over code text.
def _select_all_columns(code: str) -> bool:
    return bool(re.search(r"\.select\s*\(\s*['\"]\*['\"]\s*\)", code))


def _n_plus_one(code: str) -> bool:
    # fetching inside a loop over rows
    return bool(re.search(r"for\s*\([^)]*\b(of|in)\b[^)]*\)", code)) and bool(
        re.search(r"\b(await\s+)?(get|fetch|query)\w*\s*\(", code)
    )


def _in_memory_rate_limit(code: str) -> bool:
    return bool(re.search(r"\brateLimit|rate_limit|ratelimit", code, re.IGNORECASE)) and bool(
        re.search(r"\b(Map|Array|counter|in-memory|local)\b", code)
    )


def _missing_cache_invalidation(code: str) -> bool:
    return bool(re.search(r"\b(setex|set|cache|cacheKey)\b", code)) and "invalidate" not in code and "del(" not in code


def _missing_auth(code: str) -> bool:
    return bool(re.search(r"@(Get|Post|Put|Delete|Patch)\s*\(", code)) and "auth" not in code.lower() and "Guard" not in code


def _broad_error_swallow(code: str) -> bool:
    return bool(re.search(r"catch\s*\([^)]*\)\s*\{\s*\}", code)) or bool(
        re.search(r"catch\s*\(\s*\w+\s*\)\s*\{\s*\/\/.*\}", code)
    )


def _unstructured_logging(code: str) -> bool:
    # a console call with a plain string literal (not JSON.stringify / structured)
    return bool(re.search(r"console\.(log|error|warn)\s*\(\s*['\"]", code))


ANTI_PATTERNS: Dict[str, str] = {
    "select_all_columns": "selecting all columns (select('*')) instead of only needed fields",
    "n_plus_one": "fetching related data inside a loop instead of batching",
    "in_memory_rate_limit": "per-process in-memory rate limiting instead of a shared store",
    "missing_cache_invalidation": "caching writes without cache invalidation",
    "missing_auth": "API endpoint without auth guards",
    "broad_error_swallow": "swallowing errors in an empty catch block",
    "unstructured_logging": "unstructured console logging without request context",
}
_ANTI_CHECKS = {
    "select_all_columns": _select_all_columns,
    "n_plus_one": _n_plus_one,
    "in_memory_rate_limit": _in_memory_rate_limit,
    "missing_cache_invalidation": _missing_cache_invalidation,
    "missing_auth": _missing_auth,
    "broad_error_swallow": _broad_error_swallow,
    "unstructured_logging": _unstructured_logging,
}


def classify_pattern_area(concern: str) -> str:
    """Classify a concern or code snippet into a backend pattern area.

    Matches keyword signals; defaults to api_design for unrecognized
    input.
    """
    c = concern.strip().lower()
    signals = {
        AREA_API: ("api design", "rest", "graphql", "endpoint", "resource url", "query parameter", "api route"),
        AREA_LAYERS: ("repository", "service layer", "controller", "middleware", "repository pattern", "service pattern"),
        AREA_DATABASE: ("database", "query optimization", "n+1", "indexing", "select column", "transaction", "query pattern"),
        AREA_CACHING: ("caching", "cache-aside", "redis cache", "cache invalidation", "cache layer", "http cache"),
        AREA_ERRORS: ("error handling", "error handler", "centralized error", "retry", "backoff", "apierror"),
        AREA_AUTH: ("auth", "jwt", "role-based", "rbac", "rate limiting", "permission", "token validation"),
        AREA_QUEUES: ("background job", "queue", "job queue", "async processing", "indexing job"),
        AREA_LOGGING: ("logging", "structured logging", "monitoring", "request id", "correlation", "logger"),
    }
    for area in (AREA_API, AREA_LAYERS, AREA_DATABASE, AREA_CACHING,
                 AREA_ERRORS, AREA_AUTH, AREA_QUEUES, AREA_LOGGING):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_API


def select_idiom(area: str) -> str:
    """Return the recommended technique for a pattern area."""
    return IDIOMS.get(area, IDIOMS[AREA_API])


def detect_anti_pattern(code: str) -> List[str]:
    """Detect documented backend anti-patterns in code text."""
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


def layer_separation_decision(separated: bool) -> Dict[str, object]:
    """Decide the backend layer-separation decision.

    Mirrors the layers area: separate repository, service and controller
    layers; use middleware for cross-cutting concerns.

    Args:
        separated: whether the layers are separated.

    Returns:
        ``{"separated": bool, "reason": str}``.
    """
    if separated:
        return {"separated": True, "reason": "repository, service and controller layers separated; middleware for cross-cutting concerns"}
    return {"separated": False, "reason": "layers are collapsed; separate repository, service and controller"}


def column_selection_decision(selected: bool) -> Dict[str, object]:
    """Decide the backend column-selection decision (anti-pattern select_all_columns).

    Args:
        selected: whether only needed columns are selected.

    Returns:
        ``{"selected": bool, "reason": str}``.
    """
    if selected:
        return {"selected": True, "reason": "only the needed columns are selected"}
    return {"selected": False, "reason": "selecting all columns; select only the needed fields"}


def n_plus_one_decision(batched: bool) -> Dict[str, object]:
    """Decide the backend n-plus-one decision (anti-pattern n_plus_one).

    Args:
        batched: whether related data is fetched in a batch, not in a loop.

    Returns:
        ``{"batched": bool, "reason": str}``.
    """
    if batched:
        return {"batched": True, "reason": "related data fetched in a batch, preventing N+1 queries"}
    return {"batched": False, "reason": "fetching related data inside a loop; batch the fetch"}


def cache_invalidation_decision(invalidated: bool) -> Dict[str, object]:
    """Decide the backend cache-invalidation decision (anti-pattern missing_cache_invalidation).

    Args:
        invalidated: whether the cache is invalidated on write.

    Returns:
        ``{"invalidated": bool, "reason": str}``.
    """
    if invalidated:
        return {"invalidated": True, "reason": "cache-aside with invalidation on write"}
    return {"invalidated": False, "reason": "cache writes without invalidation; invalidate on write"}


def error_handling_decision(centralized: bool) -> Dict[str, object]:
    """Decide the backend error-handling decision.

    Mirrors the errors area: handle errors centrally with a typed
    ApiError and retry transient failures with exponential backoff.

    Args:
        centralized: whether errors are handled centrally.

    Returns:
        ``{"centralized": bool, "reason": str}``.
    """
    if centralized:
        return {"centralized": True, "reason": "centralized typed ApiError with exponential-backoff retry"}
    return {"centralized": False, "reason": "errors are not centralized; add a typed error handler and retry"}


def auth_guard_decision(guarded: bool) -> Dict[str, object]:
    """Decide the backend auth-guard decision (anti-pattern missing_auth).

    Args:
        guarded: whether the endpoint has auth guards.

    Returns:
        ``{"guarded": bool, "reason": str}``.
    """
    if guarded:
        return {"guarded": True, "reason": "endpoint validates JWTs and enforces RBAC guards"}
    return {"guarded": False, "reason": "endpoint lacks auth guards; add JWT validation and RBAC"}


def rate_limit_store_decision(shared: bool) -> Dict[str, object]:
    """Decide the backend rate-limit-store decision (anti-pattern in_memory_rate_limit).

    Args:
        shared: whether rate limiting uses a shared store.

    Returns:
        ``{"shared": bool, "reason": str}``.
    """
    if shared:
        return {"shared": True, "reason": "rate limiting via a shared store, not per-process memory"}
    return {"shared": False, "reason": "per-process in-memory rate limiting; use a shared store"}


def queue_offload_decision(offloaded: bool) -> Dict[str, object]:
    """Decide the backend queue-offload decision.

    Mirrors the queues area: offload work to a job queue so handlers do
    not block on async processing.

    Args:
        offloaded: whether work is offloaded to a job queue.

    Returns:
        ``{"offloaded": bool, "reason": str}``.
    """
    if offloaded:
        return {"offloaded": True, "reason": "work offloaded to a job queue; handlers do not block"}
    return {"offloaded": False, "reason": "handlers block on async work; offload to a job queue"}


def structured_logging_decision(structured: bool) -> Dict[str, object]:
    """Decide the backend structured-logging decision (anti-pattern unstructured_logging).

    Args:
        structured: whether logs are structured with request context.

    Returns:
        ``{"structured": bool, "reason": str}``.
    """
    if structured:
        return {"structured": True, "reason": "structured logs with a requestId and method/path context"}
    return {"structured": False, "reason": "unstructured console logging; add request context"}


def error_swallow_decision(swallowed: bool) -> Dict[str, object]:
    """Decide the backend error-swallow decision (anti-pattern broad_error_swallow).

    Args:
        swallowed: whether errors are swallowed in an empty catch.

    Returns:
        ``{"swallowed": bool, "reason": str}``.
    """
    if swallowed:
        return {"swallowed": True, "reason": "errors swallowed in an empty catch; handle or rethrow"}
    return {"swallowed": False, "reason": "errors are handled, not swallowed"}


def transaction_decision(wrapped: bool) -> Dict[str, object]:
    """Decide the backend transaction decision.

    Mirrors the database area: wrap multi-step writes in transactions.

    Args:
        wrapped: whether multi-step writes are wrapped in a transaction.

    Returns:
        ``{"wrapped": bool, "reason": str}``.
    """
    if wrapped:
        return {"wrapped": True, "reason": "multi-step writes wrapped in a transaction"}
    return {"wrapped": False, "reason": "multi-step writes not atomic; wrap them in a transaction"}


def middleware_decision(middleware: bool) -> Dict[str, object]:
    """Decide the backend middleware decision.

    Mirrors the layers area: use middleware for cross-cutting concerns.

    Args:
        middleware: whether cross-cutting concerns use middleware.

    Returns:
        ``{"middleware": bool, "reason": str}``.
    """
    if middleware:
        return {"middleware": True, "reason": "cross-cutting concerns handled by middleware"}
    return {"middleware": False, "reason": "cross-cutting concerns inline; move them to middleware"}


@dataclass(frozen=True)
class BackendReview:
    """A deterministic backend code review."""

    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_backend_code(code: str) -> BackendReview:
    """Review backend code: classify the area, detect anti-patterns,
    recommend a technique."""
    area = classify_pattern_area(code)
    return BackendReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: BackendReview) -> str:
    """Render the backend code review report."""
    lines = ["# Backend Pattern Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    if review.anti_patterns:
        lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}")
    else:
        lines.append("- anti-patterns: none")
    return "\n".join(lines) + "\n"
