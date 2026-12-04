"""boto3 AWS-SDK patterns core (S820).

Deterministic, stdlib-only model of the boto3 AWS SDK for Python. boto3
builds on a **session** that resolves region, credentials, and profile,
creates **clients** and **resources** for AWS services, paginates large
**pagination** results, uses **waiters** for polling, performs common
**S3 operations**, and reports failures through a typed **error** hierarchy.

The adoptable deterministic core is the **classification, idiom selection,
anti-pattern detection, and review machinery**:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> the boto3 area a
  concern or component belongs to;
* ``IDIOMS`` / ``select_idiom(area)`` -> the recommended technique for an area;
* ``ANTI_PATTERNS`` / ``_ANTI_DEFS`` / ``detect_anti_pattern(text)`` ->
  detect documented boto3 anti-patterns;
* ``Boto3Review`` / ``format_review(review)`` -> render a deterministic review.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

__all__ = [
    "AREA_SESSIONS",
    "AREA_CLIENTS",
    "AREA_RESOURCES",
    "AREA_PAGINATION",
    "AREA_WAITERS",
    "AREA_S3",
    "AREA_ERRORS",
    "PATTERN_AREAS",
    "IDIOMS",
    "ANTI_PATTERNS",
    "classify_pattern_area",
    "select_idiom",
    "select_session_kind",
    "select_client_kind",
    "select_resource_kind",
    "select_page_kind",
    "select_waiter_kind",
    "select_s3_kind",
    "select_error_kind",
    "detect_anti_pattern",
    "boto3_sessions_decision",
    "boto3_clients_decision",
    "boto3_resources_decision",
    "boto3_pagination_decision",
    "boto3_waiters_decision",
    "boto3_s3_decision",
    "boto3_errors_decision",
    "boto3_anti_hardcoded_credentials_decision",
    "boto3_anti_unpaginated_query_decision",
    "boto3_anti_missing_region_decision",
    "boto3_anti_unbounded_retry_decision",
    "boto3_anti_resource_without_waiter_decision",
    "boto3_anti_silent_except_decision",
    "Boto3Review",
    "format_review",
    "Boto3Plan",
    "plan_aws",
    "format_plan",
]

AREA_SESSIONS = "sessions"
AREA_CLIENTS = "clients"
AREA_RESOURCES = "resources"
AREA_PAGINATION = "pagination"
AREA_WAITERS = "waiters"
AREA_S3 = "s3_operations"
AREA_ERRORS = "error_handling"

PATTERN_AREAS: Dict[str, str] = {
    AREA_SESSIONS: "Build a Session to resolve region and credentials",
    AREA_CLIENTS: "Create low-level service clients",
    AREA_RESOURCES: "Create high-level resource objects",
    AREA_PAGINATION: "Paginate large result sets",
    AREA_WAITERS: "Poll for resource state with waiters",
    AREA_S3: "Operate on S3 objects and buckets",
    AREA_ERRORS: "Handle AWS service errors through the exception hierarchy",
}

IDIOMS: Dict[str, str] = {
    AREA_SESSIONS: "Reuse one Session to resolve credentials and region",
    AREA_CLIENTS: "Create clients from a shared session",
    AREA_RESOURCES: "Use resources for oriented, higher-level calls",
    AREA_PAGINATION: "Page through results instead of fetching once",
    AREA_WAITERS: "Wait on conditions with waiters rather than manual polling",
    AREA_S3: "Use S3 client/resource helpers for object operations",
    AREA_ERRORS: "Catch typed ClientError exceptions, not bare excepts",
}

_CLASSIFY_SIGNALS = {
    AREA_SESSIONS: ("session", "sessions", "boto3 session", "aws session", "profile"),
    AREA_CLIENTS: ("client", "clients", "boto3 client", "service client", "low-level client"),
    AREA_RESOURCES: ("resource", "resources", "boto3 resource", "high-level resource", "resource object"),
    AREA_PAGINATION: ("pagination", "paginate", "page", "pages", "paginated"),
    AREA_WAITERS: ("waiter", "waiters", "wait for condition", "poll", "get_waiter"),
    AREA_S3: ("s3", "bucket", "object", "s3 operation", "s3 object"),
    AREA_ERRORS: ("error", "errors", "exception", "clienterror", "botocore exception", "error handling"),
}

# Anti-pattern -> problem.
ANTI_PATTERNS: Dict[str, str] = {
    "hardcoded_credentials": "AWS credentials are hardcoded in source",
    "unpaginated_query": "a large query is fetched without pagination",
    "missing_region": "a client is created without a region",
    "unbounded_retry": "retries are applied without a bound",
    "resource_without_waiter": "a long-running resource has no waiter",
    "silent_except": "AWS errors are swallowed by a silent except",
}


def classify_pattern_area(concern: str) -> str:
    """Classify a boto3 concern into a boto3 pattern area."""
    c = concern.strip().lower()
    for area in (AREA_SESSIONS, AREA_CLIENTS, AREA_RESOURCES, AREA_PAGINATION,
                 AREA_WAITERS, AREA_S3, AREA_ERRORS):
        if any(sig in c for sig in _CLASSIFY_SIGNALS[area]):
            return area
    return AREA_SESSIONS


def select_idiom(area: str) -> str:
    """Return the recommended technique for a boto3 area."""
    return IDIOMS.get(area, IDIOMS[AREA_SESSIONS])


def select_session_kind(kind: str) -> str:
    """Select a session kind (shared/profile/env/scoped)."""
    k = kind.strip().lower()
    if "profile" in k:
        return "profile"
    if "env" in k:
        return "env"
    if "scoped" in k:
        return "scoped"
    return "shared"


def select_client_kind(kind: str) -> str:
    """Select a client kind (low_level/typed/shared/scoped)."""
    k = kind.strip().lower()
    if "typed" in k:
        return "typed"
    if "scoped" in k:
        return "scoped"
    if "shared" in k:
        return "shared"
    return "low_level"


def select_resource_kind(kind: str) -> str:
    """Select a resource kind (high_level/oriented/shared/scoped)."""
    k = kind.strip().lower()
    if "oriented" in k:
        return "oriented"
    if "shared" in k:
        return "shared"
    if "scoped" in k:
        return "scoped"
    return "high_level"


def select_page_kind(kind: str) -> str:
    """Select a page kind (paginate/limit/scan/none)."""
    k = kind.strip().lower()
    if "limit" in k:
        return "limit"
    if "scan" in k:
        return "scan"
    if "none" in k:
        return "none"
    return "paginate"


def select_waiter_kind(kind: str) -> str:
    """Select a waiter kind (poll/timeout/none/manual)."""
    k = kind.strip().lower()
    if "timeout" in k:
        return "timeout"
    if "none" in k or "manual" in k:
        return "none"
    if "manual" in k:
        return "manual"
    return "poll"


def select_s3_kind(kind: str) -> str:
    """Select an s3 kind (object/bucket/transfer/client)."""
    k = kind.strip().lower()
    if "bucket" in k:
        return "bucket"
    if "transfer" in k or "upload" in k or "download" in k:
        return "transfer"
    if "client" in k:
        return "client"
    return "object"


def select_error_kind(kind: str) -> str:
    """Select an error kind (typed/client_error/retry/none)."""
    k = kind.strip().lower()
    if "retry" in k:
        return "retry"
    if "none" in k:
        return "none"
    if "clienterror" in k or "client_error" in k:
        return "client_error"
    return "typed"


_ANTI_DEFS: Dict[str, Dict[str, Tuple[str, ...]]] = {
    "hardcoded_credentials": {
        "affirm": ("aws credentials hardcoded in source", "credentials hardcoded", "hardcoded aws credentials", "secret key hardcoded"),
        "guard": ("credentials from the environment", "credentials resolved externally", "iam role used", "credentials injected at runtime"),
    },
    "unpaginated_query": {
        "affirm": ("large query fetched without pagination", "query fetched without pagination", "unpaginated large query", "results fetched without pagination"),
        "guard": ("query paginated", "results paginated", "pagination applied to the query", "paged through the results"),
    },
    "missing_region": {
        "affirm": ("client created without a region", "client without a region", "no region on the client", "region missing from the client"),
        "guard": ("region set on the client", "client with a region", "region configured", "region specified on the client"),
    },
    "unbounded_retry": {
        "affirm": ("retries applied without a bound", "retry without a bound", "unbounded retry policy", "retries without a bound"),
        "guard": ("retry bounded", "bounded retry policy", "retry with a bound", "retries limited"),
    },
    "resource_without_waiter": {
        "affirm": ("long-running resource has no waiter", "resource without a waiter", "resource lacks a waiter", "no waiter on the resource"),
        "guard": ("resource has a waiter", "waiter attached to the resource", "waiter configured", "resource waits with a waiter"),
    },
    "silent_except": {
        "affirm": ("aws errors swallowed by a silent except", "errors swallowed silently", "silent except on aws errors", "aws exception swallowed silently"),
        "guard": ("typed exception caught", "aws errors handled explicitly", "clienterror handled", "errors logged and handled"),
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


def boto3_sessions_decision(ok: bool) -> dict:
    """Decide the sessions decision.

    Grounded in the boto3 idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"sessions": bool, "reason": str}``.
    """
    if ok:
        return {"sessions": True, "reason": "Reuse one Session to resolve credentials and region"}
    return {"sessions": False, "reason": "the sessions idiom is not satisfied"}


def boto3_clients_decision(ok: bool) -> dict:
    """Decide the clients decision.

    Grounded in the boto3 idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"clients": bool, "reason": str}``.
    """
    if ok:
        return {"clients": True, "reason": "Create clients from a shared session"}
    return {"clients": False, "reason": "the clients idiom is not satisfied"}


def boto3_resources_decision(ok: bool) -> dict:
    """Decide the resources decision.

    Grounded in the boto3 idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"resources": bool, "reason": str}``.
    """
    if ok:
        return {"resources": True, "reason": "Use resources for oriented, higher-level calls"}
    return {"resources": False, "reason": "the resources idiom is not satisfied"}


def boto3_pagination_decision(ok: bool) -> dict:
    """Decide the pagination decision.

    Grounded in the boto3 idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"pagination": bool, "reason": str}``.
    """
    if ok:
        return {"pagination": True, "reason": "Page through results instead of fetching once"}
    return {"pagination": False, "reason": "the pagination idiom is not satisfied"}


def boto3_waiters_decision(ok: bool) -> dict:
    """Decide the waiters decision.

    Grounded in the boto3 idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"waiters": bool, "reason": str}``.
    """
    if ok:
        return {"waiters": True, "reason": "Wait on conditions with waiters rather than manual polling"}
    return {"waiters": False, "reason": "the waiters idiom is not satisfied"}


def boto3_s3_decision(ok: bool) -> dict:
    """Decide the s3 decision.

    Grounded in the boto3 idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"s3": bool, "reason": str}``.
    """
    if ok:
        return {"s3": True, "reason": "Use S3 client/resource helpers for object operations"}
    return {"s3": False, "reason": "the s3 idiom is not satisfied"}


def boto3_errors_decision(ok: bool) -> dict:
    """Decide the errors decision.

    Grounded in the boto3 idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"errors": bool, "reason": str}``.
    """
    if ok:
        return {"errors": True, "reason": "Catch typed ClientError exceptions, not bare excepts"}
    return {"errors": False, "reason": "the errors idiom is not satisfied"}


def boto3_anti_hardcoded_credentials_decision(clean: bool) -> dict:
    """Decide the boto3 anti-hardcoded_credentials decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: AWS credentials are hardcoded in source"}
    return {"clean": False, "reason": "anti-pattern present: AWS credentials are hardcoded in source"}


def boto3_anti_unpaginated_query_decision(clean: bool) -> dict:
    """Decide the boto3 anti-unpaginated_query decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: a large query is fetched without pagination"}
    return {"clean": False, "reason": "anti-pattern present: a large query is fetched without pagination"}


def boto3_anti_missing_region_decision(clean: bool) -> dict:
    """Decide the boto3 anti-missing_region decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: a client is created without a region"}
    return {"clean": False, "reason": "anti-pattern present: a client is created without a region"}


def boto3_anti_unbounded_retry_decision(clean: bool) -> dict:
    """Decide the boto3 anti-unbounded_retry decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: retries are applied without a bound"}
    return {"clean": False, "reason": "anti-pattern present: retries are applied without a bound"}


def boto3_anti_resource_without_waiter_decision(clean: bool) -> dict:
    """Decide the boto3 anti-resource_without_waiter decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: a long-running resource has no waiter"}
    return {"clean": False, "reason": "anti-pattern present: a long-running resource has no waiter"}


def boto3_anti_silent_except_decision(clean: bool) -> dict:
    """Decide the boto3 anti-silent_except decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: AWS errors are swallowed by a silent except"}
    return {"clean": False, "reason": "anti-pattern present: AWS errors are swallowed by a silent except"}


@dataclass(frozen=True)
class Boto3Review:
    """A deterministic boto3 review."""

    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def format_review(review: Boto3Review) -> str:
    """Render the boto3 review report."""
    lines = ["# boto3 Pattern Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    if review.anti_patterns:
        lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}")
    else:
        lines.append("- anti-patterns: none")
    return "\n".join(lines) + "\n"


@dataclass(frozen=True)
class Boto3Plan:
    """A deterministic boto3 plan."""

    concern: str
    area: str
    session_kind: str
    client_kind: str
    resource_kind: str
    page_kind: str
    waiter_kind: str
    s3_kind: str
    error_kind: str
    idiom: str
    anti_pattern: Optional[str]


def plan_aws(
    concern: str,
    session: str = "",
    client: str = "",
    resource: str = "",
    page: str = "",
    waiter: str = "",
    s3: str = "",
    error: str = "",
) -> Boto3Plan:
    """Compose a deterministic boto3 plan from the inputs."""
    area = classify_pattern_area(concern)
    session_text = session or concern
    client_text = client or concern
    resource_text = resource or concern
    page_text = page or concern
    waiter_text = waiter or concern
    s3_text = s3 or concern
    error_text = error or concern
    hits = detect_anti_pattern(concern + " " + session + " " + error)
    return Boto3Plan(
        concern=concern,
        area=area,
        session_kind=select_session_kind(session_text),
        client_kind=select_client_kind(client_text),
        resource_kind=select_resource_kind(resource_text),
        page_kind=select_page_kind(page_text),
        waiter_kind=select_waiter_kind(waiter_text),
        s3_kind=select_s3_kind(s3_text),
        error_kind=select_error_kind(error_text),
        idiom=select_idiom(area),
        anti_pattern=hits[0] if hits else None,
    )


def format_plan(plan: Boto3Plan) -> str:
    """Render the boto3 plan."""
    lines = ["# boto3 AWS Plan", ""]
    lines.append(f"- concern: {plan.concern}")
    lines.append(f"- area: {plan.area}")
    lines.append(f"- session: {plan.session_kind}")
    lines.append(f"- client: {plan.client_kind}")
    lines.append(f"- resource: {plan.resource_kind}")
    lines.append(f"- page: {plan.page_kind}")
    lines.append(f"- waiter: {plan.waiter_kind}")
    lines.append(f"- s3: {plan.s3_kind}")
    lines.append(f"- error: {plan.error_kind}")
    lines.append(f"- idiom: {plan.idiom}")
    if plan.anti_pattern:
        lines.append(f"- WARNING anti-pattern: {plan.anti_pattern}")
    return "\n".join(lines) + "\n"
