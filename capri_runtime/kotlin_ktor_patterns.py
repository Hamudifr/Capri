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
"kotlin_ktor_patterns_application_structure_decision", "kotlin_ktor_patterns_routing_dsl_decision", "kotlin_ktor_patterns_serialization_decision", "kotlin_ktor_patterns_authentication_decision", "kotlin_ktor_patterns_error_handling_decision", "kotlin_ktor_patterns_dependency_injection_decision", "kotlin_ktor_patterns_websockets_decision", "kotlin_ktor_patterns_testing_decision", "kotlin_ktor_patterns_anti_logic_in_route_decision", "kotlin_ktor_patterns_anti_missing_validation_decision", "kotlin_ktor_patterns_anti_missing_auth_decision", "kotlin_ktor_patterns_anti_broad_exception_no_log_decision", "kotlin_ktor_patterns_anti_hardcoded_secret_decision", "kotlin_ktor_patterns_anti_unvalidated_route_param_decision", ]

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


def kotlin_ktor_patterns_application_structure_decision(ok: bool) -> dict:
    """Decide the application_structure decision.

    Grounded in the kotlin_ktor_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"application_structure": bool, "reason": str}``.
    """
    if ok:
        return {"application_structure": True, "reason": "Keep the Application module wiring plugins in a fixed order and separate routes/services/repositories"}
    return {"application_structure": False, "reason": "the application_structure idiom is not satisfied"}
def kotlin_ktor_patterns_routing_dsl_decision(ok: bool) -> dict:
    """Decide the routing_dsl decision.

    Grounded in the kotlin_ktor_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"routing_dsl": bool, "reason": str}``.
    """
    if ok:
        return {"routing_dsl": True, "reason": "Keep routes thin; use call.receive/respond and delegate logic to services"}
    return {"routing_dsl": False, "reason": "the routing_dsl idiom is not satisfied"}
def kotlin_ktor_patterns_serialization_decision(ok: bool) -> dict:
    """Decide the serialization decision.

    Grounded in the kotlin_ktor_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"serialization": bool, "reason": str}``.
    """
    if ok:
        return {"serialization": True, "reason": "Install ContentNegotiation with json() and mark models @Serializable"}
    return {"serialization": False, "reason": "the serialization idiom is not satisfied"}
def kotlin_ktor_patterns_authentication_decision(ok: bool) -> dict:
    """Decide the authentication decision.

    Grounded in the kotlin_ktor_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"authentication": bool, "reason": str}``.
    """
    if ok:
        return {"authentication": True, "reason": "Protect routes with authenticate blocks and extract principals via JWT"}
    return {"authentication": False, "reason": "the authentication idiom is not satisfied"}
def kotlin_ktor_patterns_error_handling_decision(ok: bool) -> dict:
    """Decide the error_handling decision.

    Grounded in the kotlin_ktor_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"error_handling": bool, "reason": str}``.
    """
    if ok:
        return {"error_handling": True, "reason": "Map exceptions to HTTP responses with StatusPages and log unexpected ones"}
    return {"error_handling": False, "reason": "the error_handling idiom is not satisfied"}
def kotlin_ktor_patterns_dependency_injection_decision(ok: bool) -> dict:
    """Decide the dependency_injection decision.

    Grounded in the kotlin_ktor_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"dependency_injection": bool, "reason": str}``.
    """
    if ok:
        return {"dependency_injection": True, "reason": "Wire dependencies with Koin modules using single/inject"}
    return {"dependency_injection": False, "reason": "the dependency_injection idiom is not satisfied"}
def kotlin_ktor_patterns_websockets_decision(ok: bool) -> dict:
    """Decide the websockets decision.

    Grounded in the kotlin_ktor_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"websockets": bool, "reason": str}``.
    """
    if ok:
        return {"websockets": True, "reason": "Configure the WebSockets plugin with ping/timeout and handle frames in webSocket routes"}
    return {"websockets": False, "reason": "the websockets idiom is not satisfied"}
def kotlin_ktor_patterns_testing_decision(ok: bool) -> dict:
    """Decide the testing decision.

    Grounded in the kotlin_ktor_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"testing": bool, "reason": str}``.
    """
    if ok:
        return {"testing": True, "reason": "Use testApplication with a Koin test module for full integration coverage"}
    return {"testing": False, "reason": "the testing idiom is not satisfied"}
def kotlin_ktor_patterns_anti_logic_in_route_decision(clean: bool) -> dict:
    """Decide the kotlin_ktor_patterns anti-logic_in_route decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: business/repository logic inside route handlers (should be in services)"}
    return {"clean": False, "reason": "anti-pattern present: business/repository logic inside route handlers (should be in services)"}
def kotlin_ktor_patterns_anti_missing_validation_decision(clean: bool) -> dict:
    """Decide the kotlin_ktor_patterns anti-missing_validation decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: call.receive without request validation"}
    return {"clean": False, "reason": "anti-pattern present: call.receive without request validation"}
def kotlin_ktor_patterns_anti_missing_auth_decision(clean: bool) -> dict:
    """Decide the kotlin_ktor_patterns anti-missing_auth decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: write route without an authenticate block"}
    return {"clean": False, "reason": "anti-pattern present: write route without an authenticate block"}
def kotlin_ktor_patterns_anti_broad_exception_no_log_decision(clean: bool) -> dict:
    """Decide the kotlin_ktor_patterns anti-broad_exception_no_log decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: StatusPages exception<Throwable> without logging"}
    return {"clean": False, "reason": "anti-pattern present: StatusPages exception<Throwable> without logging"}
def kotlin_ktor_patterns_anti_hardcoded_secret_decision(clean: bool) -> dict:
    """Decide the kotlin_ktor_patterns anti-hardcoded_secret decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: hardcoded JWT/secret value instead of a config/env value"}
    return {"clean": False, "reason": "anti-pattern present: hardcoded JWT/secret value instead of a config/env value"}
def kotlin_ktor_patterns_anti_unvalidated_route_param_decision(clean: bool) -> dict:
    """Decide the kotlin_ktor_patterns anti-unvalidated_route_param decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: call.parameters used without a null/missing check"}
    return {"clean": False, "reason": "anti-pattern present: call.parameters used without a null/missing check"}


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
