"""requests HTTP-client patterns core (S818).

Deterministic, stdlib-only model of the requests HTTP library. Requests
talks to servers through a **Session** that pools connections and carries
cookies, issues **requests** via top-level methods or a session, handles
**responses** with status/headers/body access, selects **adapters** for the
transport and retries, applies **authentication**, manages **cookies**, and
surfaces **errors** through a typed exception hierarchy.

The adoptable deterministic core is the **classification, idiom selection,
anti-pattern detection, and review machinery**:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> the requests area a
  concern or component belongs to;
* ``IDIOMS`` / ``select_idiom(area)`` -> the recommended technique for an area;
* ``ANTI_PATTERNS`` / ``_ANTI_DEFS`` / ``detect_anti_pattern(text)`` ->
  detect documented requests anti-patterns;
* ``RequestsReview`` / ``format_review(review)`` -> render a deterministic review.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

__all__ = [
    "AREA_SESSIONS",
    "AREA_REQUESTS",
    "AREA_RESPONSES",
    "AREA_ADAPTERS",
    "AREA_AUTH",
    "AREA_COOKIES",
    "AREA_ERRORS",
    "PATTERN_AREAS",
    "IDIOMS",
    "ANTI_PATTERNS",
    "classify_pattern_area",
    "select_idiom",
    "select_session_kind",
    "select_request_kind",
    "select_response_kind",
    "select_adapter_kind",
    "select_auth_kind",
    "select_cookie_kind",
    "select_error_kind",
    "detect_anti_pattern",
    "requests_sessions_decision",
    "requests_requests_decision",
    "requests_responses_decision",
    "requests_adapters_decision",
    "requests_auth_decision",
    "requests_cookies_decision",
    "requests_errors_decision",
    "requests_anti_session_not_reused_decision",
    "requests_anti_unclosed_response_decision",
    "requests_anti_unvalidated_ssl_decision",
    "requests_anti_missing_timeout_decision",
    "requests_anti_bare_except_decision",
    "requests_anti_unbounded_redirect_decision",
    "requests_anti_sensitive_in_url_decision",
    "RequestsReview",
    "format_review",
    "RequestsPlan",
    "plan_http",
    "format_plan",
]

AREA_SESSIONS = "sessions"
AREA_REQUESTS = "requests"
AREA_RESPONSES = "response_handling"
AREA_ADAPTERS = "adapters_transport"
AREA_AUTH = "authentication"
AREA_COOKIES = "cookies"
AREA_ERRORS = "error_handling"

PATTERN_AREAS: Dict[str, str] = {
    AREA_SESSIONS: "Use a Session to pool connections and carry cookies",
    AREA_REQUESTS: "Issue requests through a session or top-level methods",
    AREA_RESPONSES: "Read status, headers, and body from the response",
    AREA_ADAPTERS: "Configure adapters for transport, retries, and pooling",
    AREA_AUTH: "Apply authentication and auth hooks",
    AREA_COOKIES: "Manage cookies via the session cookie jar",
    AREA_ERRORS: "Handle errors through the typed exception hierarchy",
}

IDIOMS: Dict[str, str] = {
    AREA_SESSIONS: "Reuse one Session per logical client",
    AREA_REQUESTS: "Issue requests with explicit methods and parameters",
    AREA_RESPONSES: "Check status and consume the response body",
    AREA_ADAPTERS: "Configure adapters for retries and connection pooling",
    AREA_AUTH: "Apply auth explicitly and prefer hooks for dynamic auth",
    AREA_COOKIES: "Let the session cookie jar manage cookies",
    AREA_ERRORS: "Catch typed exceptions rather than swallowing failures",
}

_CLASSIFY_SIGNALS = {
    AREA_SESSIONS: ("session", "sessions", "session reuse", "connection pool", "connection pooling"),
    AREA_REQUESTS: ("request", "requests", "http request", "send request", "http method"),
    AREA_RESPONSES: ("response", "responses", "status code", "response body", "headers", "json()"),
    AREA_ADAPTERS: ("adapter", "adapters", "transport", "retry", "retries", "connection adapter"),
    AREA_AUTH: ("auth", "authentication", "credentials", "basic auth", "digest"),
    AREA_COOKIES: ("cookie", "cookies", "cookie jar", "cookie handling"),
    AREA_ERRORS: ("error", "errors", "exception", "exceptions", "raise for status", "typed exception"),
}

# Anti-pattern -> problem.
ANTI_PATTERNS: Dict[str, str] = {
    "session_not_reused": "a Session is created per request instead of reused",
    "unclosed_response": "a response is not closed or consumed",
    "unvalidated_ssl": "TLS verification is disabled without justification",
    "missing_timeout": "a request is sent without a timeout",
    "bare_except": "request errors are swallowed by a bare except",
    "unbounded_redirect": "redirects are followed without a bound",
}


def classify_pattern_area(concern: str) -> str:
    """Classify a requests concern into a requests pattern area."""
    c = concern.strip().lower()
    for area in (AREA_SESSIONS, AREA_REQUESTS, AREA_RESPONSES, AREA_ADAPTERS,
                 AREA_AUTH, AREA_COOKIES, AREA_ERRORS):
        if any(sig in c for sig in _CLASSIFY_SIGNALS[area]):
            return area
    return AREA_SESSIONS


def select_idiom(area: str) -> str:
    """Return the recommended technique for a requests area."""
    return IDIOMS.get(area, IDIOMS[AREA_SESSIONS])


def select_session_kind(kind: str) -> str:
    """Select a session kind (shared/per_request/pooled/cached)."""
    k = kind.strip().lower()
    if "per_request" in k or "new" in k:
        return "per_request"
    if "pool" in k:
        return "pooled"
    if "cached" in k or "memo" in k:
        return "cached"
    return "shared"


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
    """Select a response kind (json/text/content/stream)."""
    k = kind.strip().lower()
    if "stream" in k:
        return "stream"
    if "text" in k:
        return "text"
    if "content" in k or "bytes" in k:
        return "content"
    return "json"


def select_adapter_kind(kind: str) -> str:
    """Select an adapter kind (retry/pool/custom/default)."""
    k = kind.strip().lower()
    if "custom" in k:
        return "custom"
    if "retry" in k:
        return "retry"
    if "pool" in k or "maxsize" in k:
        return "pool"
    return "default"


def select_auth_kind(kind: str) -> str:
    """Select an auth kind (basic/digest/token/hook)."""
    k = kind.strip().lower()
    if "digest" in k:
        return "digest"
    if "token" in k or "bearer" in k:
        return "token"
    if "hook" in k:
        return "hook"
    return "basic"


def select_cookie_kind(kind: str) -> str:
    """Select a cookie kind (jar/persistent/manual/none)."""
    k = kind.strip().lower()
    if "persistent" in k or "file" in k:
        return "persistent"
    if "manual" in k:
        return "manual"
    if "none" in k:
        return "none"
    return "jar"


def select_error_kind(kind: str) -> str:
    """Select an error kind (typed/raise_for_status/status/none)."""
    k = kind.strip().lower()
    if "raise" in k or "raise_for_status" in k:
        return "raise"
    if "status" in k:
        return "status"
    if "none" in k:
        return "none"
    return "typed"


_ANTI_DEFS: Dict[str, Dict[str, Tuple[str, ...]]] = {
    "session_not_reused": {
        "affirm": ("session created per request", "session created for every request", "new session on each request", "session not reused"),
        "guard": ("session is reused", "session reused across requests", "session persisted for the client", "shared session used"),
    },
    "unclosed_response": {
        "affirm": ("response not closed", "response left open", "response not consumed", "unclosed response body"),
        "guard": ("response is closed", "response closed after use", "response consumed", "response body read"),
    },
    "unvalidated_ssl": {
        "affirm": ("tls verification disabled", "ssl verification disabled", "cert verification off", "verify disabled without justification"),
        "guard": ("tls verification enabled", "ssl verification enabled", "cert verification on", "verify set to true"),
    },
    "missing_timeout": {
        "affirm": ("request sent without a timeout", "no timeout on the request", "timeout not set on request", "request has no timeout"),
        "guard": ("timeout set on request", "request timeout configured", "timeout provided", "timeout on the request"),
    },
    "bare_except": {
        "affirm": ("request errors swallowed by a bare except", "bare except around a request", "bare except on http errors", "errors swallowed by bare except"),
        "guard": ("typed exception caught", "typed request exceptions", "specific exception handled", "request errors handled explicitly"),
    },
    "unbounded_redirect": {
        "affirm": ("redirects followed without a bound", "redirect limit unbounded", "redirects followed unbounded", "no redirect bound"),
        "guard": ("redirect bound set", "redirect limit configured", "redirects bounded", "max redirects set"),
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


def requests_sessions_decision(ok: bool) -> dict:
    """Decide the sessions decision.

    Grounded in the requests idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"sessions": bool, "reason": str}``.
    """
    if ok:
        return {"sessions": True, "reason": "Reuse one Session per logical client"}
    return {"sessions": False, "reason": "the sessions idiom is not satisfied"}


def requests_requests_decision(ok: bool) -> dict:
    """Decide the requests decision.

    Grounded in the requests idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"requests": bool, "reason": str}``.
    """
    if ok:
        return {"requests": True, "reason": "Issue requests with explicit methods and parameters"}
    return {"requests": False, "reason": "the requests idiom is not satisfied"}


def requests_responses_decision(ok: bool) -> dict:
    """Decide the responses decision.

    Grounded in the requests idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"responses": bool, "reason": str}``.
    """
    if ok:
        return {"responses": True, "reason": "Check status and consume the response body"}
    return {"responses": False, "reason": "the responses idiom is not satisfied"}


def requests_adapters_decision(ok: bool) -> dict:
    """Decide the adapters decision.

    Grounded in the requests idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"adapters": bool, "reason": str}``.
    """
    if ok:
        return {"adapters": True, "reason": "Configure adapters for retries and connection pooling"}
    return {"adapters": False, "reason": "the adapters idiom is not satisfied"}


def requests_auth_decision(ok: bool) -> dict:
    """Decide the auth decision.

    Grounded in the requests idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"auth": bool, "reason": str}``.
    """
    if ok:
        return {"auth": True, "reason": "Apply auth explicitly and prefer hooks for dynamic auth"}
    return {"auth": False, "reason": "the auth idiom is not satisfied"}


def requests_cookies_decision(ok: bool) -> dict:
    """Decide the cookies decision.

    Grounded in the requests idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"cookies": bool, "reason": str}``.
    """
    if ok:
        return {"cookies": True, "reason": "Let the session cookie jar manage cookies"}
    return {"cookies": False, "reason": "the cookies idiom is not satisfied"}


def requests_errors_decision(ok: bool) -> dict:
    """Decide the errors decision.

    Grounded in the requests idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"errors": bool, "reason": str}``.
    """
    if ok:
        return {"errors": True, "reason": "Catch typed exceptions rather than swallowing failures"}
    return {"errors": False, "reason": "the errors idiom is not satisfied"}


def requests_anti_session_not_reused_decision(clean: bool) -> dict:
    """Decide the requests anti-session_not_reused decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: a Session is created per request instead of reused"}
    return {"clean": False, "reason": "anti-pattern present: a Session is created per request instead of reused"}


def requests_anti_unclosed_response_decision(clean: bool) -> dict:
    """Decide the requests anti-unclosed_response decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: a response is not closed or consumed"}
    return {"clean": False, "reason": "anti-pattern present: a response is not closed or consumed"}


def requests_anti_unvalidated_ssl_decision(clean: bool) -> dict:
    """Decide the requests anti-unvalidated_ssl decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: TLS verification is disabled without justification"}
    return {"clean": False, "reason": "anti-pattern present: TLS verification is disabled without justification"}


def requests_anti_missing_timeout_decision(clean: bool) -> dict:
    """Decide the requests anti-missing_timeout decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: a request is sent without a timeout"}
    return {"clean": False, "reason": "anti-pattern present: a request is sent without a timeout"}


def requests_anti_bare_except_decision(clean: bool) -> dict:
    """Decide the requests anti-bare_except decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: request errors are swallowed by a bare except"}
    return {"clean": False, "reason": "anti-pattern present: request errors are swallowed by a bare except"}


def requests_anti_unbounded_redirect_decision(clean: bool) -> dict:
    """Decide the requests anti-unbounded_redirect decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: redirects are followed without a bound"}
    return {"clean": False, "reason": "anti-pattern present: redirects are followed without a bound"}


@dataclass(frozen=True)
class RequestsReview:
    """A deterministic requests review."""

    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def format_review(review: RequestsReview) -> str:
    """Render the requests review report."""
    lines = ["# requests Pattern Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    if review.anti_patterns:
        lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}")
    else:
        lines.append("- anti-patterns: none")
    return "\n".join(lines) + "\n"


@dataclass(frozen=True)
class RequestsPlan:
    """A deterministic requests plan."""

    concern: str
    area: str
    session_kind: str
    request_kind: str
    response_kind: str
    adapter_kind: str
    auth_kind: str
    cookie_kind: str
    error_kind: str
    idiom: str
    anti_pattern: Optional[str]


def plan_http(
    concern: str,
    session: str = "",
    method: str = "",
    response: str = "",
    adapter: str = "",
    auth: str = "",
    cookie: str = "",
    error: str = "",
) -> RequestsPlan:
    """Compose a deterministic requests plan from the inputs."""
    area = classify_pattern_area(concern)
    session_text = session or concern
    method_text = method or concern
    response_text = response or concern
    adapter_text = adapter or concern
    auth_text = auth or concern
    cookie_text = cookie or concern
    error_text = error or concern
    hits = detect_anti_pattern(concern + " " + session + " " + method)
    return RequestsPlan(
        concern=concern,
        area=area,
        session_kind=select_session_kind(session_text),
        request_kind=select_request_kind(method_text),
        response_kind=select_response_kind(response_text),
        adapter_kind=select_adapter_kind(adapter_text),
        auth_kind=select_auth_kind(auth_text),
        cookie_kind=select_cookie_kind(cookie_text),
        error_kind=select_error_kind(error_text),
        idiom=select_idiom(area),
        anti_pattern=hits[0] if hits else None,
    )


def format_plan(plan: RequestsPlan) -> str:
    """Render the requests plan."""
    lines = ["# requests HTTP Plan", ""]
    lines.append(f"- concern: {plan.concern}")
    lines.append(f"- area: {plan.area}")
    lines.append(f"- session: {plan.session_kind}")
    lines.append(f"- method: {plan.request_kind}")
    lines.append(f"- response: {plan.response_kind}")
    lines.append(f"- adapter: {plan.adapter_kind}")
    lines.append(f"- auth: {plan.auth_kind}")
    lines.append(f"- cookies: {plan.cookie_kind}")
    lines.append(f"- errors: {plan.error_kind}")
    lines.append(f"- idiom: {plan.idiom}")
    if plan.anti_pattern:
        lines.append(f"- WARNING anti-pattern: {plan.anti_pattern}")
    return "\n".join(lines) + "\n"
