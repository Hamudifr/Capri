"""Ktor server patterns core (S413).

Deterministic, stdlib-only model of ECC's `kotlin-ktor-patterns` skill:
Ktor server patterns including routing DSL, plugins, authentication,
Koin dependency injection, kotlinx.serialization, WebSockets, status
pages (error handling), and testApplication testing. The skill ships
Kotlin examples; the adoptable deterministic core is the
**classification, idiom selection, anti-pattern detection, and review**
machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> the pattern
  area a concern or code snippet belongs to;
* ``IDIOMS`` / ``select_idiom(area)`` -> the recommended technique for an
  area;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> detect documented
  anti-patterns (logic in routes, missing request validation, missing
  authentication on write routes, broad exceptions without logging,
  hardcoded JWT secrets, unvalidated route parameters);
* ``KtorReview`` / ``review_ktor_code(code)`` -> a deterministic review
  combining area classification, detected anti-patterns, and idiom
  recommendations;
* ``format_review(review)`` -> render the review report.

The Ktor runtime is external; classification and detection are fully
deterministic and testable.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_STRUCTURE", "AREA_ROUTING", "AREA_SERIALIZATION", "AREA_AUTH",
    "AREA_ERRORS", "AREA_DI", "AREA_WEBSOCKETS", "AREA_TESTING",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "KtorReview", "review_ktor_code", "format_review",
]

AREA_STRUCTURE = "application_structure"
AREA_ROUTING = "routing_dsl"
AREA_SERIALIZATION = "serialization"
AREA_AUTH = "authentication"
AREA_ERRORS = "error_handling"
AREA_DI = "dependency_injection"
AREA_WEBSOCKETS = "websockets"
AREA_TESTING = "testing"

PATTERN_AREAS: Dict[str, str] = {
    AREA_STRUCTURE: "project layout, Application module, entry point, plugin wiring",
    AREA_ROUTING: "routing DSL, route groups, call.receive/respond, parameters",
    AREA_SERIALIZATION: "ContentNegotiation, kotlinx.serialization, @Serializable models",
    AREA_AUTH: "JWT authentication, authenticate blocks, principal extraction",
    AREA_ERRORS: "StatusPages, exception handlers, error responses",
    AREA_DI: "Koin modules, single/inject, dependency wiring",
    AREA_WEBSOCKETS: "WebSockets plugin, webSocket routes, frame handling",
    AREA_TESTING: "testApplication, client, integration tests",
}

# Recommended technique per area.
IDIOMS: Dict[str, str] = {
    AREA_STRUCTURE: "Keep the Application module wiring plugins in a fixed order and separate routes/services/repositories",
    AREA_ROUTING: "Keep routes thin; use call.receive/respond and delegate logic to services",
    AREA_SERIALIZATION: "Install ContentNegotiation with json() and mark models @Serializable",
    AREA_AUTH: "Protect routes with authenticate blocks and extract principals via JWT",
    AREA_ERRORS: "Map exceptions to HTTP responses with StatusPages and log unexpected ones",
    AREA_DI: "Wire dependencies with Koin modules using single/inject",
    AREA_WEBSOCKETS: "Configure the WebSockets plugin with ping/timeout and handle frames in webSocket routes",
    AREA_TESTING: "Use testApplication with a Koin test module for full integration coverage",
}

# Anti-pattern -> detection predicate over code text.
def _logic_in_route(code: str) -> bool:
    # A route handler doing service/repository work directly instead of delegating.
    return bool(re.search(r"\b(get|post|put|delete|patch)\b\s*[({]", code, re.IGNORECASE)) and bool(
        re.search(r"\.(findById|getAll|create|update|delete|save)\s*\(|repository\.|repo\.", code, re.IGNORECASE)
    ) and not bool(re.search(r"by inject|inject<|userService|authService|orderService", code, re.IGNORECASE))


def _missing_validation(code: str) -> bool:
    return bool(re.search(r"call\.receive\s*<", code, re.IGNORECASE)) and not bool(
        re.search(r"require\s*\(|validate\s*\(|\.validate\s*\(|isNotBlank|matches\s*\(", code, re.IGNORECASE)
    )


def _missing_auth(code: str) -> bool:
    return bool(re.search(r"\b(post|put|delete|patch)\b\s*[({]", code, re.IGNORECASE)) and bool(
        re.search(r"call\.receive\s*<|call\.respond", code, re.IGNORECASE)
    ) and not bool(re.search(r"authenticate\s*\(|jwt\s*\(", code, re.IGNORECASE))


def _broad_exception_no_log(code: str) -> bool:
    return bool(re.search(r"exception\s*<\s*Throwable\s*>", code, re.IGNORECASE)) and not bool(
        re.search(r"log\.error|logger\.error|application\.log", code, re.IGNORECASE)
    )


def _hardcoded_secret(code: str) -> bool:
    return bool(re.search(
        r"(jwt\.secret|secret)\s*[:=]\s*['\"][A-Za-z0-9_\-]{16,}['\"]",
        code, re.IGNORECASE,
    ))


def _unvalidated_route_param(code: str) -> bool:
    return bool(re.search(r"call\.parameters\s*\[", code, re.IGNORECASE)) and not bool(
        re.search(r"\?\s*:|return@|orElse|require\s*\(", code, re.IGNORECASE)
    )


ANTI_PATTERNS: Dict[str, str] = {
    "logic_in_route": "business/repository logic inside route handlers (should be in services)",
    "missing_validation": "call.receive without request validation",
    "missing_auth": "write route without an authenticate block",
    "broad_exception_no_log": "StatusPages exception<Throwable> without logging",
    "hardcoded_secret": "hardcoded JWT/secret value instead of a config/env value",
    "unvalidated_route_param": "call.parameters used without a null/missing check",
}
_ANTI_CHECKS = {
    "logic_in_route": _logic_in_route,
    "missing_validation": _missing_validation,
    "missing_auth": _missing_auth,
    "broad_exception_no_log": _broad_exception_no_log,
    "hardcoded_secret": _hardcoded_secret,
    "unvalidated_route_param": _unvalidated_route_param,
}


def classify_pattern_area(concern: str) -> str:
    """Classify a concern or code snippet into a Ktor pattern area.

    Matches keyword signals; defaults to application_structure for
    unrecognized input.
    """
    c = concern.strip().lower()
    signals = {
        AREA_STRUCTURE: ("application structure", "project layout", "application module", "entry point", "plugin wiring", "main()"),
        AREA_ROUTING: ("routing dsl", "routing", "route group", "call.receive", "call.respond", "route(", "parameters"),
        AREA_SERIALIZATION: ("serialization", "content negotiation", "contentnegotiation", "serializable", "kotlinx.serialization", "json"),
        AREA_AUTH: ("authentication", "jwt", "authenticate", "principal", "jwtprincipal", "auth routes"),
        AREA_ERRORS: ("error handling", "status pages", "statuspages", "exception handler", "error response"),
        AREA_DI: ("dependency injection", "koin", "koin module", "single", "inject", "dependency wiring"),
        AREA_WEBSOCKETS: ("websocket", "websockets", "frame", "websocket route", "pingperiod"),
        AREA_TESTING: ("testing", "testapplication", "integration test", "test module", "funspec"),
    }
    for area in (AREA_STRUCTURE, AREA_ROUTING, AREA_SERIALIZATION, AREA_AUTH,
                 AREA_ERRORS, AREA_DI, AREA_WEBSOCKETS, AREA_TESTING):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_STRUCTURE


def select_idiom(area: str) -> str:
    """Return the recommended technique for a pattern area."""
    return IDIOMS.get(area, IDIOMS[AREA_STRUCTURE])


def detect_anti_pattern(code: str) -> List[str]:
    """Detect documented Ktor anti-patterns in code text."""
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


@dataclass(frozen=True)
class KtorReview:
    """A deterministic Ktor code review."""

    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_ktor_code(code: str) -> KtorReview:
    """Review Ktor code: classify the area, detect anti-patterns,
    recommend a technique."""
    area = classify_pattern_area(code)
    return KtorReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: KtorReview) -> str:
    """Render the Ktor code review report."""
    lines = ["# Ktor Pattern Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    if review.anti_patterns:
        lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}")
    else:
        lines.append("- anti-patterns: none")
    return "\n".join(lines) + "\n"
