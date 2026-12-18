"""urllib3 HTTP-transport patterns core (S819).

Deterministic, stdlib-only model of the urllib3 HTTP-transport library.
urllib3 manages low-level **connections** to hosts, groups them into
**connection pools** keyed by host, routes them through a **pool manager**,
builds **requests**, reads **responses**, wraps the socket with **TLS**,
applies **retry** policies, and controls **timeouts**.

The adoptable deterministic core is the **classification, idiom selection,
anti-pattern detection, and review machinery**:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> the urllib3 area a
  concern or component belongs to;
* ``IDIOMS`` / ``select_idiom(area)`` -> the recommended technique for an area;
* ``ANTI_PATTERNS`` / ``_ANTI_DEFS`` / ``detect_anti_pattern(text)`` ->
  detect documented urllib3 anti-patterns;
* ``Urllib3Review`` / ``format_review(review)`` -> render a deterministic review.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

__all__ = [
    "AREA_CONNECTIONS",
    "AREA_POOLS",
    "AREA_POOL_MANAGER",
    "AREA_REQUESTS",
    "AREA_RESPONSES",
    "AREA_SSL",
    "AREA_RETRIES",
    "PATTERN_AREAS",
    "IDIOMS",
    "ANTI_PATTERNS",
    "classify_pattern_area",
    "select_idiom",
    "select_connection_kind",
    "select_pool_kind",
    "select_manager_kind",
    "select_request_kind",
    "select_response_kind",
    "select_ssl_kind",
    "select_retry_kind",
    "detect_anti_pattern",
    "urllib3_connections_decision",
    "urllib3_pools_decision",
    "urllib3_pool_manager_decision",
    "urllib3_requests_decision",
    "urllib3_responses_decision",
    "urllib3_ssl_decision",
    "urllib3_retries_decision",
    "urllib3_anti_connection_leak_decision",
    "urllib3_anti_pool_exhaustion_decision",
    "urllib3_anti_unbounded_retry_decision",
    "urllib3_anti_ssl_verification_off_decision",
    "urllib3_anti_missing_timeout_decision",
    "urllib3_anti_header_injection_decision",
    "Urllib3Review",
    "format_review",
    "Urllib3Plan",
    "plan_transport",
    "format_plan",
]

AREA_CONNECTIONS = "connections"
AREA_POOLS = "connection_pools"
AREA_POOL_MANAGER = "pool_manager"
AREA_REQUESTS = "requests"
AREA_RESPONSES = "responses"
AREA_SSL = "ssl_transport"
AREA_RETRIES = "retries"

PATTERN_AREAS: Dict[str, str] = {
    AREA_CONNECTIONS: "Manage low-level connections to hosts",
    AREA_POOLS: "Group connections into per-host pools",
    AREA_POOL_MANAGER: "Route requests through a pool manager",
    AREA_REQUESTS: "Build and send HTTP requests",
    AREA_RESPONSES: "Read and release HTTP responses",
    AREA_SSL: "Wrap connections with TLS/SSL",
    AREA_RETRIES: "Apply retry and backoff policies",
}

IDIOMS: Dict[str, str] = {
    AREA_CONNECTIONS: "Open connections through a pool and release them",
    AREA_POOLS: "Size pools to the expected concurrency",
    AREA_POOL_MANAGER: "Route through a manager with explicit pool keys",
    AREA_REQUESTS: "Build requests with explicit methods and headers",
    AREA_RESPONSES: "Consume and release responses promptly",
    AREA_SSL: "Wrap the transport with verification enabled",
    AREA_RETRIES: "Retry with a bounded policy and backoff",
}

_CLASSIFY_SIGNALS = {
    AREA_CONNECTIONS: ("connection", "connections", "http connection", "socket connection", "low-level connection"),
    AREA_POOLS: ("pool", "pools", "connection pool", "httppool", "pooling"),
    AREA_POOL_MANAGER: ("pool manager", "poolmanager", "manager", "proxy manager", "route pools"),
    AREA_REQUESTS: ("request", "requests", "http request", "send request", "request method"),
    AREA_RESPONSES: ("response", "responses", "response body", "read response", "response read"),
    AREA_SSL: ("ssl", "tls", "certificate", "ssl transport", "tls wrap"),
    AREA_RETRIES: ("retry", "retries", "backoff", "retry policy", "retry on failure"),
}

# Anti-pattern -> problem.
ANTI_PATTERNS: Dict[str, str] = {
    "connection_leak": "a connection is not returned to its pool",
    "pool_exhaustion": "a connection pool is sized below the demand",
    "unbounded_retry": "retries are retried without a bound",
    "ssl_verification_off": "TLS certificate verification is disabled",
    "missing_timeout": "a request is made without a timeout",
    "header_injection": "untrusted input is placed into headers",
}


def classify_pattern_area(concern: str) -> str:
    """Classify a urllib3 concern into a urllib3 pattern area."""
    c = concern.strip().lower()
    for area in (AREA_CONNECTIONS, AREA_POOLS, AREA_POOL_MANAGER, AREA_REQUESTS,
                 AREA_RESPONSES, AREA_SSL, AREA_RETRIES):
        if any(sig in c for sig in _CLASSIFY_SIGNALS[area]):
            return area
    return AREA_CONNECTIONS


def select_idiom(area: str) -> str:
    """Return the recommended technique for a urllib3 area."""
    return IDIOMS.get(area, IDIOMS[AREA_CONNECTIONS])


def select_connection_kind(kind: str) -> str:
    """Select a connection kind (pooled/direct/persistent/reused)."""
    k = kind.strip().lower()
    if "direct" in k or "raw" in k:
        return "direct"
    if "persistent" in k:
        return "persistent"
    if "reused" in k or "keepalive" in k:
        return "reused"
    return "pooled"


def select_pool_kind(kind: str) -> str:
    """Select a pool kind (sized/bounded/default/per_host)."""
    k = kind.strip().lower()
    if "bounded" in k or "limited" in k:
        return "bounded"
    if "per_host" in k:
        return "per_host"
    if "default" in k:
        return "default"
    return "sized"


def select_manager_kind(kind: str) -> str:
    """Select a manager kind (pool/proxy/route/custom)."""
    k = kind.strip().lower()
    if "proxy" in k:
        return "proxy"
    if "route" in k:
        return "route"
    if "custom" in k:
        return "custom"
    return "pool"


def select_request_kind(kind: str) -> str:
    """Select a request kind (get/post/put/delete)."""
    k = kind.strip().lower()
    if "post" in k:
        return "post"
    if "put" in k:
        return "put"
    if "delete" in k:
        return "delete"
    return "get"


def select_response_kind(kind: str) -> str:
    """Select a response kind (read/stream/json/release)."""
    k = kind.strip().lower()
    if "stream" in k:
        return "stream"
    if "json" in k:
        return "json"
    if "release" in k:
        return "release"
    return "read"


def select_ssl_kind(kind: str) -> str:
    """Select an ssl kind (verified/custom_ca/insecure/disabled)."""
    k = kind.strip().lower()
    if "insecure" in k or "disabled" in k:
        return "insecure"
    if "custom_ca" in k or "ca" in k:
        return "custom_ca"
    if "verified" in k:
        return "verified"
    return "default"


def select_retry_kind(kind: str) -> str:
    """Select a retry kind (bounded/backoff/none/reraise)."""
    k = kind.strip().lower()
    if "backoff" in k:
        return "backoff"
    if "reraise" in k:
        return "reraise"
    if "none" in k:
        return "none"
    return "bounded"


_ANTI_DEFS: Dict[str, Dict[str, Tuple[str, ...]]] = {
    "connection_leak": {
        "affirm": ("connection not returned to its pool", "connection not released to the pool", "connection leaked from the pool", "connection not returned"),
        "guard": ("connection returned to the pool", "connection released to the pool", "connection returned promptly", "connection released back"),
    },
    "pool_exhaustion": {
        "affirm": ("pool sized below the demand", "connection pool too small for demand", "pool size below demand", "pool exhausted by demand"),
        "guard": ("pool sized to the demand", "pool sized adequately", "pool capacity meets demand", "pool sized for concurrency"),
    },
    "unbounded_retry": {
        "affirm": ("retries retried without a bound", "retry without a bound", "unbounded retry policy", "retry loop without a bound"),
        "guard": ("retry bounded", "bounded retry policy", "retry with a bound", "retries limited"),
    },
    "ssl_verification_off": {
        "affirm": ("tls certificate verification disabled", "ssl verification disabled", "certificate verification off", "cert verification disabled"),
        "guard": ("tls verification enabled", "ssl verification enabled", "certificate verification on", "cert verification enabled"),
    },
    "missing_timeout": {
        "affirm": ("request made without a timeout", "request sent without a timeout", "no timeout on the request", "request has no timeout"),
        "guard": ("timeout set on the request", "request timeout configured", "timeout provided", "timeout on the request"),
    },
    "header_injection": {
        "affirm": ("untrusted input placed into headers", "untrusted input in headers", "header injection via input", "raw input placed in headers"),
        "guard": ("headers validated", "input sanitized for headers", "header values checked", "headers sanitized"),
    },
}


def detect_anti_pattern(text: str) -> List[str]:
    """Return the anti-patterns affirmed by text (empty when none or guarded)."""
    t = text.lower()
    found: List[str] = []
    for name, defs in _ANTI_DEFS.items():
        fires = defs["affirm"]
        guards = defs["guard"]
        if any((f.lower() in t for f in fires)) and (not any((g.lower() in t for g in guards))):
            found.append(name)
    return found


def urllib3_connections_decision(ok: bool) -> dict:
    """Decide the connections decision.

    Grounded in the urllib3 idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"connections": bool, "reason": str}``.
    """
    if ok:
        return {"connections": True, "reason": "Open connections through a pool and release them"}
    return {"connections": False, "reason": "the connections idiom is not satisfied"}


def urllib3_pools_decision(ok: bool) -> dict:
    """Decide the pools decision.

    Grounded in the urllib3 idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"pools": bool, "reason": str}``.
    """
    if ok:
        return {"pools": True, "reason": "Size pools to the expected concurrency"}
    return {"pools": False, "reason": "the pools idiom is not satisfied"}


def urllib3_pool_manager_decision(ok: bool) -> dict:
    """Decide the pool manager decision.

    Grounded in the urllib3 idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"pool_manager": bool, "reason": str}``.
    """
    if ok:
        return {"pool_manager": True, "reason": "Route through a manager with explicit pool keys"}
    return {"pool_manager": False, "reason": "the pool manager idiom is not satisfied"}


def urllib3_requests_decision(ok: bool) -> dict:
    """Decide the requests decision.

    Grounded in the urllib3 idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"requests": bool, "reason": str}``.
    """
    if ok:
        return {"requests": True, "reason": "Build requests with explicit methods and headers"}
    return {"requests": False, "reason": "the requests idiom is not satisfied"}


def urllib3_responses_decision(ok: bool) -> dict:
    """Decide the responses decision.

    Grounded in the urllib3 idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"responses": bool, "reason": str}``.
    """
    if ok:
        return {"responses": True, "reason": "Consume and release responses promptly"}
    return {"responses": False, "reason": "the responses idiom is not satisfied"}


def urllib3_ssl_decision(ok: bool) -> dict:
    """Decide the ssl decision.

    Grounded in the urllib3 idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"ssl": bool, "reason": str}``.
    """
    if ok:
        return {"ssl": True, "reason": "Wrap the transport with verification enabled"}
    return {"ssl": False, "reason": "the ssl idiom is not satisfied"}


def urllib3_retries_decision(ok: bool) -> dict:
    """Decide the retries decision.

    Grounded in the urllib3 idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"retries": bool, "reason": str}``.
    """
    if ok:
        return {"retries": True, "reason": "Retry with a bounded policy and backoff"}
    return {"retries": False, "reason": "the retries idiom is not satisfied"}


def urllib3_anti_connection_leak_decision(clean: bool) -> dict:
    """Decide the urllib3 anti-connection_leak decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: a connection is not returned to its pool"}
    return {"clean": False, "reason": "anti-pattern present: a connection is not returned to its pool"}


def urllib3_anti_pool_exhaustion_decision(clean: bool) -> dict:
    """Decide the urllib3 anti-pool_exhaustion decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: a connection pool is sized below the demand"}
    return {"clean": False, "reason": "anti-pattern present: a connection pool is sized below the demand"}


def urllib3_anti_unbounded_retry_decision(clean: bool) -> dict:
    """Decide the urllib3 anti-unbounded_retry decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: retries are retried without a bound"}
    return {"clean": False, "reason": "anti-pattern present: retries are retried without a bound"}


def urllib3_anti_ssl_verification_off_decision(clean: bool) -> dict:
    """Decide the urllib3 anti-ssl_verification_off decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: TLS certificate verification is disabled"}
    return {"clean": False, "reason": "anti-pattern present: TLS certificate verification is disabled"}


def urllib3_anti_missing_timeout_decision(clean: bool) -> dict:
    """Decide the urllib3 anti-missing_timeout decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: a request is made without a timeout"}
    return {"clean": False, "reason": "anti-pattern present: a request is made without a timeout"}


def urllib3_anti_header_injection_decision(clean: bool) -> dict:
    """Decide the urllib3 anti-header_injection decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: untrusted input is placed into headers"}
    return {"clean": False, "reason": "anti-pattern present: untrusted input is placed into headers"}


@dataclass(frozen=True)
class Urllib3Review:
    """A deterministic urllib3 review."""

    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def format_review(review: Urllib3Review) -> str:
    """Render the urllib3 review report."""
    lines = ["# urllib3 Pattern Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    if review.anti_patterns:
        lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}")
    else:
        lines.append("- anti-patterns: none")
    return "\n".join(lines) + "\n"


@dataclass(frozen=True)
class Urllib3Plan:
    """A deterministic urllib3 plan."""

    concern: str
    area: str
    connection_kind: str
    pool_kind: str
    manager_kind: str
    request_kind: str
    response_kind: str
    ssl_kind: str
    retry_kind: str
    idiom: str
    anti_pattern: Optional[str]


def plan_transport(
    concern: str,
    connection: str = "",
    pool: str = "",
    manager: str = "",
    request: str = "",
    response: str = "",
    ssl: str = "",
    retry: str = "",
) -> Urllib3Plan:
    """Compose a deterministic urllib3 plan from the inputs."""
    area = classify_pattern_area(concern)
    connection_text = connection or concern
    pool_text = pool or concern
    manager_text = manager or concern
    request_text = request or concern
    response_text = response or concern
    ssl_text = ssl or concern
    retry_text = retry or concern
    hits = detect_anti_pattern(concern + " " + pool + " " + connection)
    return Urllib3Plan(
        concern=concern,
        area=area,
        connection_kind=select_connection_kind(connection_text),
        pool_kind=select_pool_kind(pool_text),
        manager_kind=select_manager_kind(manager_text),
        request_kind=select_request_kind(request_text),
        response_kind=select_response_kind(response_text),
        ssl_kind=select_ssl_kind(ssl_text),
        retry_kind=select_retry_kind(retry_text),
        idiom=select_idiom(area),
        anti_pattern=hits[0] if hits else None,
    )


def format_plan(plan: Urllib3Plan) -> str:
    """Render the urllib3 plan."""
    lines = ["# urllib3 Transport Plan", ""]
    lines.append(f"- concern: {plan.concern}")
    lines.append(f"- area: {plan.area}")
    lines.append(f"- connection: {plan.connection_kind}")
    lines.append(f"- pool: {plan.pool_kind}")
    lines.append(f"- manager: {plan.manager_kind}")
    lines.append(f"- request: {plan.request_kind}")
    lines.append(f"- response: {plan.response_kind}")
    lines.append(f"- ssl: {plan.ssl_kind}")
    lines.append(f"- retry: {plan.retry_kind}")
    lines.append(f"- idiom: {plan.idiom}")
    if plan.anti_pattern:
        lines.append(f"- WARNING anti-pattern: {plan.anti_pattern}")
    return "\n".join(lines) + "\n"
