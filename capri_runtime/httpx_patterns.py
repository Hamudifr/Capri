"""httpx HTTP-client patterns core (S819).

Deterministic, stdlib-only model of the httpx HTTP client. httpx exposes a
**client** (sync ``Client`` and async ``AsyncClient``) that selects
**transports** (HTTP/1.1 and HTTP/2, sync and async), issues **requests**
and reads **responses**, applies **authentication**, encodes request
**content** (including multipart), and is configured through client
**configuration** (limits, timeouts, proxies).

The adoptable deterministic core is the **classification, idiom selection,
anti-pattern detection, and review machinery**:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> the httpx area a
  concern or component belongs to;
* ``IDIOMS`` / ``select_idiom(area)`` -> the recommended technique for an area;
* ``ANTI_PATTERNS`` / ``_ANTI_DEFS`` / ``detect_anti_pattern(text)`` ->
  detect documented httpx anti-patterns;
* ``HttpxReview`` / ``format_review(review)`` -> render a deterministic review.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

__all__ = [
    "AREA_CLIENT",
    "AREA_TRANSPORTS",
    "AREA_REQUESTS",
    "AREA_RESPONSES",
    "AREA_AUTH",
    "AREA_CONTENT",
    "AREA_CONFIG",
    "PATTERN_AREAS",
    "IDIOMS",
    "ANTI_PATTERNS",
    "classify_pattern_area",
    "select_idiom",
    "select_client_kind",
    "select_transport_kind",
    "select_request_kind",
    "select_response_kind",
    "select_auth_kind",
    "select_content_kind",
    "select_config_kind",
    "detect_anti_pattern",
    "httpx_client_decision",
    "httpx_transports_decision",
    "httpx_requests_decision",
    "httpx_responses_decision",
    "httpx_auth_decision",
    "httpx_content_decision",
    "httpx_config_decision",
    "httpx_anti_client_not_reused_decision",
    "httpx_anti_unclosed_response_decision",
    "httpx_anti_missing_timeout_decision",
    "httpx_anti_no_limits_decision",
    "httpx_anti_unvalidated_ssl_decision",
    "httpx_anti_blocking_in_async_decision",
    "HttpxReview",
    "format_review",
    "HttpxPlan",
    "plan_client",
    "format_plan",
]

AREA_CLIENT = "client"
AREA_TRANSPORTS = "transports"
AREA_REQUESTS = "requests"
AREA_RESPONSES = "responses"
AREA_AUTH = "auth"
AREA_CONTENT = "content"
AREA_CONFIG = "configuration"

PATTERN_AREAS: Dict[str, str] = {
    AREA_CLIENT: "Use a Client or AsyncClient to hold state and config",
    AREA_TRANSPORTS: "Select the right transport for sync or async I/O",
    AREA_REQUESTS: "Issue requests through the client with explicit methods",
    AREA_RESPONSES: "Read status, headers, and body from responses",
    AREA_AUTH: "Apply authentication to the client",
    AREA_CONTENT: "Encode request bodies including multipart",
    AREA_CONFIG: "Configure limits, timeouts, and proxies on the client",
}

IDIOMS: Dict[str, str] = {
    AREA_CLIENT: "Reuse one Client/AsyncClient per logical client",
    AREA_TRANSPORTS: "Pick a transport matched to the sync or async runtime",
    AREA_REQUESTS: "Issue requests with explicit methods and URLs",
    AREA_RESPONSES: "Check status and consume the response body",
    AREA_AUTH: "Apply auth on the client so it is shared across requests",
    AREA_CONTENT: "Encode request content explicitly (json, data, files)",
    AREA_CONFIG: "Set limits and timeouts on the client configuration",
}

_CLASSIFY_SIGNALS = {
    AREA_CLIENT: ("client", "asyncclient", "http client", "reuse a client", "client instance"),
    AREA_TRANSPORTS: ("transport", "transports", "http2", "http11", "async transport"),
    AREA_REQUESTS: ("request", "requests", "http request", "send request", "request method"),
    AREA_RESPONSES: ("response", "responses", "response body", "read response", "status code"),
    AREA_AUTH: ("auth", "authentication", "credentials", "basic auth", "bearer"),
    AREA_CONTENT: ("content", "multipart", "request body", "encode body", "form data"),
    AREA_CONFIG: ("config", "configuration", "limits", "timeout", "proxy", "client config"),
}

# Anti-pattern -> problem.
ANTI_PATTERNS: Dict[str, str] = {
    "client_not_reused": "a Client is created per request instead of reused",
    "unclosed_response": "a response is not closed or consumed",
    "missing_timeout": "a request is sent without a timeout",
    "no_limits": "the client is configured without concurrency limits",
    "unvalidated_ssl": "TLS verification is disabled without justification",
    "blocking_in_async": "a blocking call is made inside async code",
}


def classify_pattern_area(concern: str) -> str:
    """Classify an httpx concern into an httpx pattern area."""
    c = concern.strip().lower()
    for area in (AREA_CLIENT, AREA_TRANSPORTS, AREA_REQUESTS, AREA_RESPONSES,
                 AREA_AUTH, AREA_CONTENT, AREA_CONFIG):
        if any(sig in c for sig in _CLASSIFY_SIGNALS[area]):
            return area
    return AREA_CLIENT


def select_idiom(area: str) -> str:
    """Return the recommended technique for an httpx area."""
    return IDIOMS.get(area, IDIOMS[AREA_CLIENT])


def select_client_kind(kind: str) -> str:
    """Select a client kind (sync/async/shared/scoped)."""
    k = kind.strip().lower()
    if "async" in k:
        return "async"
    if "shared" in k:
        return "shared"
    if "scoped" in k:
        return "scoped"
    return "sync"


def select_transport_kind(kind: str) -> str:
    """Select a transport kind (http11/http2/async/custom)."""
    k = kind.strip().lower()
    if "http2" in k or "h2" in k:
        return "http2"
    if "async" in k:
        return "async"
    if "custom" in k:
        return "custom"
    return "http11"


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
    """Select a response kind (json/text/stream/content)."""
    k = kind.strip().lower()
    if "stream" in k:
        return "stream"
    if "text" in k:
        return "text"
    if "content" in k or "bytes" in k:
        return "content"
    return "json"


def select_auth_kind(kind: str) -> str:
    """Select an auth kind (basic/bearer/digest/hook)."""
    k = kind.strip().lower()
    if "bearer" in k or "token" in k:
        return "bearer"
    if "digest" in k:
        return "digest"
    if "hook" in k:
        return "hook"
    return "basic"


def select_content_kind(kind: str) -> str:
    """Select a content kind (json/data/multipart/bytes)."""
    k = kind.strip().lower()
    if "multipart" in k or "file" in k:
        return "multipart"
    if "data" in k or "form" in k:
        return "data"
    if "bytes" in k or "content" in k:
        return "bytes"
    return "json"


def select_config_kind(kind: str) -> str:
    """Select a config kind (limits/timeout/proxy/verify)."""
    k = kind.strip().lower()
    if "proxy" in k:
        return "proxy"
    if "verify" in k or "ssl" in k or "tls" in k:
        return "verify"
    if "timeout" in k:
        return "timeout"
    return "limits"


_ANTI_DEFS: Dict[str, Dict[str, Tuple[str, ...]]] = {
    "client_not_reused": {
        "affirm": ("client created per request", "client created for every request", "new client on each request", "client not reused"),
        "guard": ("client is reused", "client reused across requests", "client persisted for the client", "shared client used"),
    },
    "unclosed_response": {
        "affirm": ("response not closed", "response left open", "response not consumed", "unclosed response body"),
        "guard": ("response is closed", "response closed after use", "response consumed", "response body read"),
    },
    "missing_timeout": {
        "affirm": ("request sent without a timeout", "request made without a timeout", "no timeout on the request", "request has no timeout"),
        "guard": ("timeout set on request", "request timeout configured", "timeout provided", "timeout on the request"),
    },
    "no_limits": {
        "affirm": ("client configured without concurrency limits", "client with no limits", "no limits on the client", "client lacks concurrency limits"),
        "guard": ("client configured with limits", "concurrency limits set", "limits configured on the client", "client limits set"),
    },
    "unvalidated_ssl": {
        "affirm": ("tls verification disabled", "ssl verification disabled", "cert verification off", "verify disabled without justification"),
        "guard": ("tls verification enabled", "ssl verification enabled", "cert verification on", "verify set to true"),
    },
    "blocking_in_async": {
        "affirm": ("blocking call made inside async code", "blocking call in async code", "sync call inside async code", "blocking call inside async"),
        "guard": ("async call in async code", "non-blocking call used", "await used in async", "async-native call"),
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


def httpx_client_decision(ok: bool) -> dict:
    """Decide the client decision.

    Grounded in the httpx idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"client": bool, "reason": str}``.
    """
    if ok:
        return {"client": True, "reason": "Reuse one Client/AsyncClient per logical client"}
    return {"client": False, "reason": "the client idiom is not satisfied"}


def httpx_transports_decision(ok: bool) -> dict:
    """Decide the transports decision.

    Grounded in the httpx idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"transports": bool, "reason": str}``.
    """
    if ok:
        return {"transports": True, "reason": "Pick a transport matched to the sync or async runtime"}
    return {"transports": False, "reason": "the transports idiom is not satisfied"}


def httpx_requests_decision(ok: bool) -> dict:
    """Decide the requests decision.

    Grounded in the httpx idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"requests": bool, "reason": str}``.
    """
    if ok:
        return {"requests": True, "reason": "Issue requests with explicit methods and URLs"}
    return {"requests": False, "reason": "the requests idiom is not satisfied"}


def httpx_responses_decision(ok: bool) -> dict:
    """Decide the responses decision.

    Grounded in the httpx idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"responses": bool, "reason": str}``.
    """
    if ok:
        return {"responses": True, "reason": "Check status and consume the response body"}
    return {"responses": False, "reason": "the responses idiom is not satisfied"}


def httpx_auth_decision(ok: bool) -> dict:
    """Decide the auth decision.

    Grounded in the httpx idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"auth": bool, "reason": str}``.
    """
    if ok:
        return {"auth": True, "reason": "Apply auth on the client so it is shared across requests"}
    return {"auth": False, "reason": "the auth idiom is not satisfied"}


def httpx_content_decision(ok: bool) -> dict:
    """Decide the content decision.

    Grounded in the httpx idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"content": bool, "reason": str}``.
    """
    if ok:
        return {"content": True, "reason": "Encode request content explicitly (json, data, files)"}
    return {"content": False, "reason": "the content idiom is not satisfied"}


def httpx_config_decision(ok: bool) -> dict:
    """Decide the config decision.

    Grounded in the httpx idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"config": bool, "reason": str}``.
    """
    if ok:
        return {"config": True, "reason": "Set limits and timeouts on the client configuration"}
    return {"config": False, "reason": "the config idiom is not satisfied"}


def httpx_anti_client_not_reused_decision(clean: bool) -> dict:
    """Decide the httpx anti-client_not_reused decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: a Client is created per request instead of reused"}
    return {"clean": False, "reason": "anti-pattern present: a Client is created per request instead of reused"}


def httpx_anti_unclosed_response_decision(clean: bool) -> dict:
    """Decide the httpx anti-unclosed_response decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: a response is not closed or consumed"}
    return {"clean": False, "reason": "anti-pattern present: a response is not closed or consumed"}


def httpx_anti_missing_timeout_decision(clean: bool) -> dict:
    """Decide the httpx anti-missing_timeout decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: a request is sent without a timeout"}
    return {"clean": False, "reason": "anti-pattern present: a request is sent without a timeout"}


def httpx_anti_no_limits_decision(clean: bool) -> dict:
    """Decide the httpx anti-no_limits decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: the client is configured without concurrency limits"}
    return {"clean": False, "reason": "anti-pattern present: the client is configured without concurrency limits"}


def httpx_anti_unvalidated_ssl_decision(clean: bool) -> dict:
    """Decide the httpx anti-unvalidated_ssl decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: TLS verification is disabled without justification"}
    return {"clean": False, "reason": "anti-pattern present: TLS verification is disabled without justification"}


def httpx_anti_blocking_in_async_decision(clean: bool) -> dict:
    """Decide the httpx anti-blocking_in_async decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: a blocking call is made inside async code"}
    return {"clean": False, "reason": "anti-pattern present: a blocking call is made inside async code"}


@dataclass(frozen=True)
class HttpxReview:
    """A deterministic httpx review."""

    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def format_review(review: HttpxReview) -> str:
    """Render the httpx review report."""
    lines = ["# httpx Pattern Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    if review.anti_patterns:
        lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}")
    else:
        lines.append("- anti-patterns: none")
    return "\n".join(lines) + "\n"


@dataclass(frozen=True)
class HttpxPlan:
    """A deterministic httpx plan."""

    concern: str
    area: str
    client_kind: str
    transport_kind: str
    request_kind: str
    response_kind: str
    auth_kind: str
    content_kind: str
    config_kind: str
    idiom: str
    anti_pattern: Optional[str]


def plan_client(
    concern: str,
    client: str = "",
    transport: str = "",
    request: str = "",
    response: str = "",
    auth: str = "",
    content: str = "",
    config: str = "",
) -> HttpxPlan:
    """Compose a deterministic httpx plan from the inputs."""
    area = classify_pattern_area(concern)
    client_text = client or concern
    transport_text = transport or concern
    request_text = request or concern
    response_text = response or concern
    auth_text = auth or concern
    content_text = content or concern
    config_text = config or concern
    hits = detect_anti_pattern(concern + " " + client + " " + config)
    return HttpxPlan(
        concern=concern,
        area=area,
        client_kind=select_client_kind(client_text),
        transport_kind=select_transport_kind(transport_text),
        request_kind=select_request_kind(request_text),
        response_kind=select_response_kind(response_text),
        auth_kind=select_auth_kind(auth_text),
        content_kind=select_content_kind(content_text),
        config_kind=select_config_kind(config_text),
        idiom=select_idiom(area),
        anti_pattern=hits[0] if hits else None,
    )


def format_plan(plan: HttpxPlan) -> str:
    """Render the httpx plan."""
    lines = ["# httpx Client Plan", ""]
    lines.append(f"- concern: {plan.concern}")
    lines.append(f"- area: {plan.area}")
    lines.append(f"- client: {plan.client_kind}")
    lines.append(f"- transport: {plan.transport_kind}")
    lines.append(f"- request: {plan.request_kind}")
    lines.append(f"- response: {plan.response_kind}")
    lines.append(f"- auth: {plan.auth_kind}")
    lines.append(f"- content: {plan.content_kind}")
    lines.append(f"- config: {plan.config_kind}")
    lines.append(f"- idiom: {plan.idiom}")
    if plan.anti_pattern:
        lines.append(f"- WARNING anti-pattern: {plan.anti_pattern}")
    return "\n".join(lines) + "\n"
