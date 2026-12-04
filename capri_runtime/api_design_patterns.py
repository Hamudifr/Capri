"""REST API design patterns core (S396).

Deterministic, stdlib-only model of ECC's `api-design` skill: resource
naming, HTTP methods and status codes, response envelopes, pagination,
filtering/sorting/search, auth and rate limiting, and versioning for
production REST APIs. The skill ships examples and tables; the adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, and review machinery**:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> the API
  design area a concern or code snippet belongs to;
* ``IDIOMS`` / ``select_idiom(area)`` -> the recommended technique for an
  area;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> detect documented
  anti-patterns (verb in URL, singular resource, snake_case URL, 200 for
  everything, 200 for created, 500 for validation, offset pagination on
  large data, missing versioning, missing rate limiting);
* ``ApiDesignReview`` / ``review_api_design(code)`` -> a deterministic
  review combining area classification, detected anti-patterns, and idiom
  recommendations;
* ``format_review(review)`` -> render the review report.

The API runtime is external; classification and detection are fully
deterministic and testable.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_RESOURCES", "AREA_METHODS", "AREA_RESPONSE", "AREA_PAGINATION",
    "AREA_FILTERING", "AREA_AUTH", "AREA_VERSIONING",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "ApiDesignReview", "review_api_design", "format_review",
"resource_naming_decision", ]

AREA_RESOURCES = "resource_design"
AREA_METHODS = "methods_status_codes"
AREA_RESPONSE = "response_format"
AREA_PAGINATION = "pagination"
AREA_FILTERING = "filtering_sorting_search"
AREA_AUTH = "auth_rate_limiting"
AREA_VERSIONING = "versioning"

PATTERN_AREAS: Dict[str, str] = {
    AREA_RESOURCES: "plural, kebab-case nouns, sub-resources, verbs sparingly",
    AREA_METHODS: "idempotent/safe method semantics; semantic status codes",
    AREA_RESPONSE: "data/meta/links envelope; standard error shape with code/message/details",
    AREA_PAGINATION: "offset for small/admin; cursor for feeds and large datasets",
    AREA_FILTERING: "bracket-notation operators, sort prefixes, sparse fieldsets, full-text search",
    AREA_AUTH: "bearer/API-key tokens; resource-level and role-based authorization; rate limit tiers",
    AREA_VERSIONING: "URL path versioning, deprecation timeline, Sunset header",
}

# Recommended technique per area.
IDIOMS: Dict[str, str] = {
    AREA_RESOURCES: "Use plural, kebab-case noun URLs and reserve verbs for non-CRUD actions",
    AREA_METHODS: "Match method to semantics and return the correct status code (201, 204, 400, 422, 429)",
    AREA_RESPONSE: "Wrap success in a data/meta/links envelope and errors in a code/message/details shape",
    AREA_PAGINATION: "Use cursor pagination for feeds and large datasets, offset for admin tables",
    AREA_FILTERING: "Use bracket notation for operators, a - prefix for descending sort, and sparse fieldsets",
    AREA_AUTH: "Use bearer or API-key tokens and enforce resource-level and role-based authorization",
    AREA_VERSIONING: "Version via the URL path, keep at most two active versions, and use a Sunset header",
}

# Anti-pattern -> detection predicate over code text.
def _verb_in_url(code: str) -> bool:
    return bool(re.search(r"/(?:get|post|put|delete|update|create|remove)\w*(?:s)?(?:/|\s|$)", code, re.IGNORECASE))


def _singular_resource(code: str) -> bool:
    # a resource segment after the version that is not plural (does not end in "s")
    for m in re.finditer(r"/api/v\d+/([a-z][a-z0-9-]*)", code, re.IGNORECASE):
        seg = m.group(1).lower()
        if seg != "auth" and not seg.endswith("s"):
            return True
    return False


def _snake_case_url(code: str) -> bool:
    return bool(re.search(r"/[a-z]+_[a-z]+", code))


def _status_200_for_everything(code: str) -> bool:
    return bool(re.search(r"\"status\"\s*:\s*200", code)) and bool(re.search(r"\"success\"\s*:\s*false", code))


def _status_200_created(code: str) -> bool:
    return bool(re.search(r"\b(create|post)\w*\s*\([^)]*\)\s*\{", code, re.IGNORECASE)) and bool(
        re.search(r"status\s*:\s*200", code)
    ) and "201" not in code


def _status_500_validation(code: str) -> bool:
    return bool(re.search(r"status\s*:\s*500", code)) and bool(
        re.search(r"\b(validat|invalid|malformed|bad request)\w*", code, re.IGNORECASE)
    )


def _offset_large(code: str) -> bool:
    return bool(re.search(r"OFFSET\s+\d{4,}", code, re.IGNORECASE))


def _missing_versioning(code: str) -> bool:
    # an /api/ path that is not followed by a version segment (v1, v2, ...)
    return bool(re.search(r"/api/(?!v\d)[a-zA-Z]", code))


def _missing_rate_limit(code: str) -> bool:
    return bool(re.search(r"\b(rate|throttle|limit)\w*", code, re.IGNORECASE)) and "429" not in code and "Retry-After" not in code


ANTI_PATTERNS: Dict[str, str] = {
    "verb_in_url": "verb (get/post/etc.) in the URL instead of a noun resource",
    "singular_resource": "singular resource name instead of plural",
    "snake_case_url": "snake_case in URLs instead of kebab-case",
    "status_200_for_everything": "returning 200 for errors instead of semantic status codes",
    "status_200_created": "returning 200 for created resources instead of 201 with Location",
    "status_500_validation": "returning 500 for validation errors instead of 400/422",
    "offset_large": "offset pagination with a large OFFSET on large datasets",
    "missing_versioning": "API path without versioning",
    "missing_rate_limit": "rate-limited endpoint without a 429/Retry-After response",
}
_ANTI_CHECKS = {
    "verb_in_url": _verb_in_url,
    "singular_resource": _singular_resource,
    "snake_case_url": _snake_case_url,
    "status_200_for_everything": _status_200_for_everything,
    "status_200_created": _status_200_created,
    "status_500_validation": _status_500_validation,
    "offset_large": _offset_large,
    "missing_versioning": _missing_versioning,
    "missing_rate_limit": _missing_rate_limit,
}


def classify_pattern_area(concern: str) -> str:
    """Classify a concern or code snippet into an API design area.

    Matches keyword signals; defaults to resource_design for unrecognized
    input.
    """
    c = concern.strip().lower()
    signals = {
        AREA_RESOURCES: ("resource", "url structure", "naming", "kebab-case", "sub-resource", "plural", "resource naming"),
        AREA_METHODS: ("http method", "status code", "idempotent", "method semantics", "201", "204", "422"),
        AREA_RESPONSE: ("response format", "envelope", "error response", "data wrapper", "error shape", "pagination meta"),
        AREA_PAGINATION: ("pagination", "cursor", "offset", "has_next", "next_cursor", "per_page"),
        AREA_FILTERING: ("filtering", "sorting", "search", "sparse fieldset", "full-text", "bracket notation", "sort param"),
        AREA_AUTH: ("auth", "authorization", "bearer", "api key", "rate limiting", "rate limit tier", "token"),
        AREA_VERSIONING: ("versioning", "version", "sunset", "deprecation", "api/v1", "api/v2"),
    }
    for area in (AREA_RESOURCES, AREA_METHODS, AREA_RESPONSE, AREA_PAGINATION,
                 AREA_FILTERING, AREA_AUTH, AREA_VERSIONING):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_RESOURCES


def select_idiom(area: str) -> str:
    """Return the recommended technique for an API design area."""
    return IDIOMS.get(area, IDIOMS[AREA_RESOURCES])


def detect_anti_pattern(code: str) -> List[str]:
    """Detect documented API design anti-patterns in code text."""
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


def resource_naming_decision(plural: bool) -> Dict[str, object]:
    """Decide the api_design resource-naming decision.

    Mirrors the resource-design idiom: use plural, kebab-case noun URLs
    and reserve verbs for non-CRUD actions.

    Args:
        plural: whether the resource name is plural.

    Returns:
        ``{"plural": bool, "reason": str}``.
    """
    if plural:
        return {"plural": True, "reason": "plural kebab-case noun resource; verbs reserved for non-CRUD actions"}
    return {"plural": False, "reason": "singular resource name; use a plural kebab-case noun"}


def method_semantics_decision(matched: bool) -> Dict[str, object]:
    """Decide the api_design method-semantics decision.

    Mirrors the methods area: match the HTTP method to its semantics and
    return the correct status code (201, 204, 400, 422, 429).

    Args:
        matched: whether the method matches its semantics.

    Returns:
        ``{"matched": bool, "reason": str}``.
    """
    if matched:
        return {"matched": True, "reason": "method matches its semantics with the correct status code"}
    return {"matched": False, "reason": "method does not match its semantics; return a semantic status code"}


def response_envelope_decision(enveloped: bool) -> Dict[str, object]:
    """Decide the api_design response-envelope decision.

    Mirrors the response area: wrap success in a data/meta/links envelope
    and errors in a code/message/details shape.

    Args:
        enveloped: whether the response uses the standard envelope.

    Returns:
        ``{"enveloped": bool, "reason": str}``.
    """
    if enveloped:
        return {"enveloped": True, "reason": "success wrapped in data/meta/links, errors in code/message/details"}
    return {"enveloped": False, "reason": "response lacks the standard envelope; wrap success and errors"}


def pagination_strategy_decision(cursor: bool) -> Dict[str, object]:
    """Decide the api_design pagination-strategy decision.

    Mirrors the pagination area: use cursor pagination for feeds and large
    datasets, offset for small/admin tables.

    Args:
        cursor: whether cursor pagination is used for feeds/large data.

    Returns:
        ``{"cursor": bool, "reason": str}``.
    """
    if cursor:
        return {"cursor": True, "reason": "cursor pagination for feeds and large datasets"}
    return {"cursor": False, "reason": "offset pagination is fine for small/admin tables only"}


def filtering_notation_decision(bracket: bool) -> Dict[str, object]:
    """Decide the api_design filtering-notation decision.

    Mirrors the filtering area: bracket notation for operators, a ``-``
    prefix for descending sort, and sparse fieldsets.

    Args:
        bracket: whether bracket notation is used for operators.

    Returns:
        ``{"bracket": bool, "reason": str}``.
    """
    if bracket:
        return {"bracket": True, "reason": "bracket notation for operators, - prefix for sort, sparse fieldsets"}
    return {"bracket": False, "reason": "filtering lacks bracket notation; use operators and sparse fieldsets"}


def auth_token_decision(token: bool) -> Dict[str, object]:
    """Decide the api_design auth-token decision.

    Mirrors the auth area: use bearer or API-key tokens and enforce
    resource-level and role-based authorization.

    Args:
        token: whether a bearer/API-key token is used with resource/role authz.

    Returns:
        ``{"token": bool, "reason": str}``.
    """
    if token:
        return {"token": True, "reason": "bearer or API-key token with resource-level and role-based authorization"}
    return {"token": False, "reason": "missing token auth; add a bearer/API-key token and authorization"}


def versioning_strategy_decision(path_versioned: bool) -> Dict[str, object]:
    """Decide the api_design versioning-strategy decision.

    Mirrors the versioning area: version via the URL path, keep at most
    two active versions, and use a Sunset header.

    Args:
        path_versioned: whether the API is versioned via the URL path.

    Returns:
        ``{"versioned": bool, "reason": str}``.
    """
    if path_versioned:
        return {"versioned": True, "reason": "URL-path versioning with a Sunset header and a deprecation timeline"}
    return {"versioned": False, "reason": "API path is unversioned; version via the URL path"}


def status_code_decision(code: str) -> Dict[str, object]:
    """Decide the api_design status-code decision.

    Mirrors the status-code rules: 201 for created, 204 for no content,
    400/422 for validation, 429 for rate limiting.

    Args:
        code: the HTTP status code.

    Returns:
        ``{"code": str, "reason": str}``.
    """
    norm = code.strip()
    choices = {
        "201": "201 Created for a newly created resource, with a Location header",
        "204": "204 No Content for a successful no-body response",
        "400": "400 Bad Request for malformed input",
        "422": "422 Unprocessable Entity for semantically invalid input",
        "429": "429 Too Many Requests for rate limiting, with Retry-After",
    }
    if norm in choices:
        return {"code": norm, "reason": choices[norm]}
    return {"code": norm, "reason": f"status {norm} is not semantic; use 201/204/400/422/429"}


def url_verb_decision(has_verb: bool) -> Dict[str, object]:
    """Decide the api_design url-verb decision (anti-pattern verb_in_url).

    Args:
        has_verb: whether a verb (get/post/etc.) appears in the URL.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if has_verb:
        return {"clean": False, "reason": "verb in the URL; use a noun resource instead"}
    return {"clean": True, "reason": "URL is a noun resource with no verb"}


def resource_plural_decision(plural: bool) -> Dict[str, object]:
    """Decide the api_design resource-plural decision (anti-pattern singular_resource).

    Args:
        plural: whether the resource segment is plural.

    Returns:
        ``{"plural": bool, "reason": str}``.
    """
    if plural:
        return {"plural": True, "reason": "resource segment is plural"}
    return {"plural": False, "reason": "singular resource segment; use a plural noun"}


def pagination_offset_decision(large_offset: bool) -> Dict[str, object]:
    """Decide the api_design pagination-offset decision (anti-pattern offset_large).

    Args:
        large_offset: whether a large OFFSET is used on a large dataset.

    Returns:
        ``{"safe": bool, "reason": str}``.
    """
    if large_offset:
        return {"safe": False, "reason": "large OFFSET on a large dataset; use cursor pagination"}
    return {"safe": True, "reason": "offset pagination is bounded for a small/admin dataset"}


def rate_limit_response_decision(has_429: bool) -> Dict[str, object]:
    """Decide the api_design rate-limit-response decision (anti-pattern missing_rate_limit).

    Args:
        has_429: whether the endpoint returns 429/Retry-After.

    Returns:
        ``{"limited": bool, "reason": str}``.
    """
    if has_429:
        return {"limited": True, "reason": "rate-limited endpoint returns 429 with a Retry-After header"}
    return {"limited": False, "reason": "rate-limited endpoint lacks a 429/Retry-After response"}


@dataclass(frozen=True)
class ApiDesignReview:
    """A deterministic API design review."""

    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_api_design(code: str) -> ApiDesignReview:
    """Review API design: classify the area, detect anti-patterns,
    recommend a technique."""
    area = classify_pattern_area(code)
    return ApiDesignReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: ApiDesignReview) -> str:
    """Render the API design review report."""
    lines = ["# API Design Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    if review.anti_patterns:
        lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}")
    else:
        lines.append("- anti-patterns: none")
    return "\n".join(lines) + "\n"
