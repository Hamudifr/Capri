"""FastAPI patterns core (S404).

Deterministic, stdlib-only model of ECC's `fastapi-patterns` skill:
project structure, app factory/lifespan, pydantic-settings configuration,
Pydantic v2 schemas, dependency injection, router/endpoint design,
service layer, and testing with httpx/pytest for production-grade FastAPI
apps. The skill ships Python examples; the adoptable deterministic core
is the **classification, idiom selection, anti-pattern detection, and
review machinery**:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> the pattern
  area a concern or code snippet belongs to;
* ``IDIOMS`` / ``select_idiom(area)`` -> the recommended technique for an
  area;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> detect documented
  anti-patterns (business logic in route handlers, sync DB calls in async
  routes, no response_model, missing deterministic ordering, broad
  exception handling, auth/authz conflated);
* ``FastAPIReview`` / ``review_fastapi_code(code)`` -> a deterministic
  review combining area classification, detected anti-patterns, and
  idiom recommendations;
* ``format_review(review)`` -> render the review report.

The FastAPI runtime is external; classification and detection are fully
deterministic and testable.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_STRUCTURE", "AREA_FACTORY", "AREA_CONFIG", "AREA_SCHEMAS",
    "AREA_DEPS", "AREA_ROUTERS", "AREA_SERVICES", "AREA_TESTING",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "FastAPIReview", "review_fastapi_code", "format_review",
"fastapi_patterns_project_structure_decision", "fastapi_patterns_app_factory_decision", "fastapi_patterns_configuration_decision", "fastapi_patterns_pydantic_schemas_decision", "fastapi_patterns_dependency_injection_decision", "fastapi_patterns_router_endpoints_decision", "fastapi_patterns_service_layer_decision", "fastapi_patterns_testing_decision", "fastapi_patterns_anti_logic_in_handler_decision", "fastapi_patterns_anti_sync_db_in_async_decision", "fastapi_patterns_anti_no_response_model_decision", "fastapi_patterns_anti_missing_ordering_decision", "fastapi_patterns_anti_broad_exception_decision", "fastapi_patterns_anti_auth_conflation_decision", ]

AREA_STRUCTURE = "project_structure"
AREA_FACTORY = "app_factory"
AREA_CONFIG = "configuration"
AREA_SCHEMAS = "pydantic_schemas"
AREA_DEPS = "dependency_injection"
AREA_ROUTERS = "router_endpoints"
AREA_SERVICES = "service_layer"
AREA_TESTING = "testing"

PATTERN_AREAS: Dict[str, str] = {
    AREA_STRUCTURE: "project layout: app, routers, models, schemas, services, tests",
    AREA_FACTORY: "app factory, lifespan, middleware wiring",
    AREA_CONFIG: "pydantic-settings configuration from .env",
    AREA_SCHEMAS: "Pydantic v2 request/response schemas and validators",
    AREA_DEPS: "shared dependencies, DB session, current-user injection",
    AREA_ROUTERS: "router/endpoint design, response models, status codes",
    AREA_SERVICES: "transactional service layer, business logic isolation",
    AREA_TESTING: "httpx/pytest fixtures, dependency overrides, ASGI transport",
}

# Recommended technique per area.
IDIOMS: Dict[str, str] = {
    AREA_STRUCTURE: "Separate app, routers, models, schemas, services, and tests into clear packages",
    AREA_FACTORY: "Build the app in a create_app factory with an async lifespan that manages startup/shutdown",
    AREA_CONFIG: "Use pydantic-settings to load typed configuration from a .env file",
    AREA_SCHEMAS: "Use Pydantic v2 schemas with Field constraints and model_validator for cross-field checks",
    AREA_DEPS: "Consolidate dependencies with Annotated type aliases and isolate auth from authorization",
    AREA_ROUTERS: "Keep routes thin, declare typed response_model, and enforce deterministic ordering on pagination",
    AREA_SERVICES: "Put business logic in a transactional service layer and catch structural DB errors there",
    AREA_TESTING: "Test with httpx ASGITransport, override dependencies, and use async pytest fixtures",
}

# Anti-pattern -> detection predicate over code text.
def _logic_in_handler(code: str) -> bool:
    return bool(re.search(r"@router\.(get|post|put|patch|delete)\s*\(", code, re.IGNORECASE)) and bool(
        re.search(r"\b(bcrypt\.hash|db\.add|await\s+db\.commit|\.query\(|select\()", code, re.IGNORECASE)
    )


def _sync_db_in_async(code: str) -> bool:
    return bool(re.search(r"\basync\s+def\b", code)) and bool(
        re.search(r"db\.query\(|(?<!Async)Session\s*=\s*Depends", code, re.IGNORECASE)
    )


def _no_response_model(code: str) -> bool:
    return bool(re.search(r"@router\.(get|post|put|patch|delete)\s*\([^)]*\)", code, re.IGNORECASE)) and not bool(
        re.search(r"response_model", code, re.IGNORECASE)
    )


def _missing_ordering(code: str) -> bool:
    return bool(re.search(r"\.offset\s*\(\s*skip\s*\)\.limit\s*\(\s*limit\s*\)", code, re.IGNORECASE)) and not bool(
        re.search(r"order_by", code, re.IGNORECASE)
    )


def _broad_exception(code: str) -> bool:
    return bool(re.search(r"except\s+Exception\s*:", code, re.IGNORECASE))


def _auth_conflation(code: str) -> bool:
    return bool(re.search(r"status\.HTTP_403_FORBIDDEN|403", code, re.IGNORECASE)) and bool(
        re.search(r"get_current_user|current_user", code, re.IGNORECASE)
    )


ANTI_PATTERNS: Dict[str, str] = {
    "logic_in_handler": "business logic inside route handlers (should be in the service layer)",
    "sync_db_in_async": "sync DB calls in async routes (blocks the event loop)",
    "no_response_model": "route without a typed response_model (PII/data leak risk)",
    "missing_ordering": "offset/limit pagination without deterministic ordering",
    "broad_exception": "broad except Exception handling",
    "auth_conflation": "authorization checks conflated with authentication",
}
_ANTI_CHECKS = {
    "logic_in_handler": _logic_in_handler,
    "sync_db_in_async": _sync_db_in_async,
    "no_response_model": _no_response_model,
    "missing_ordering": _missing_ordering,
    "broad_exception": _broad_exception,
    "auth_conflation": _auth_conflation,
}


def classify_pattern_area(concern: str) -> str:
    """Classify a concern or code snippet into a FastAPI pattern area.

    Matches keyword signals; defaults to project_structure for
    unrecognized input.
    """
    c = concern.strip().lower()
    signals = {
        AREA_STRUCTURE: ("project structure", "project layout", "directory layout", "app package", "folder layout"),
        AREA_FACTORY: ("app factory", "create_app", "lifespan", "middleware", "startup", "shutdown"),
        AREA_CONFIG: ("configuration", "pydantic-settings", "settings", "env file", "config.py"),
        AREA_SCHEMAS: ("pydantic", "schema", "model_validator", "field", "emailstr", "response schema"),
        AREA_DEPS: ("dependency injection", "dependency", "depends", "db session", "current user", "get_db"),
        AREA_ROUTERS: ("router", "endpoint", "response_model", "route", "status code", "apirouter"),
        AREA_SERVICES: ("service layer", "service", "business logic", "transaction", "userservice"),
        AREA_TESTING: ("testing", "httpx", "pytest", "asgitransport", "fixture", "override"),
    }
    for area in (AREA_STRUCTURE, AREA_FACTORY, AREA_CONFIG, AREA_SCHEMAS,
                 AREA_DEPS, AREA_ROUTERS, AREA_SERVICES, AREA_TESTING):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_STRUCTURE


def select_idiom(area: str) -> str:
    """Return the recommended technique for a pattern area."""
    return IDIOMS.get(area, IDIOMS[AREA_STRUCTURE])


def detect_anti_pattern(code: str) -> List[str]:
    """Detect documented FastAPI anti-patterns in code text."""
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


def fastapi_patterns_project_structure_decision(ok: bool) -> dict:
    """Decide the project_structure decision.

    Grounded in the fastapi_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"project_structure": bool, "reason": str}``.
    """
    if ok:
        return {"project_structure": True, "reason": "Separate app, routers, models, schemas, services, and tests into clear packages"}
    return {"project_structure": False, "reason": "the project_structure idiom is not satisfied"}
def fastapi_patterns_app_factory_decision(ok: bool) -> dict:
    """Decide the app_factory decision.

    Grounded in the fastapi_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"app_factory": bool, "reason": str}``.
    """
    if ok:
        return {"app_factory": True, "reason": "Build the app in a create_app factory with an async lifespan that manages startup/shutdown"}
    return {"app_factory": False, "reason": "the app_factory idiom is not satisfied"}
def fastapi_patterns_configuration_decision(ok: bool) -> dict:
    """Decide the configuration decision.

    Grounded in the fastapi_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"configuration": bool, "reason": str}``.
    """
    if ok:
        return {"configuration": True, "reason": "Use pydantic-settings to load typed configuration from a .env file"}
    return {"configuration": False, "reason": "the configuration idiom is not satisfied"}
def fastapi_patterns_pydantic_schemas_decision(ok: bool) -> dict:
    """Decide the pydantic_schemas decision.

    Grounded in the fastapi_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"pydantic_schemas": bool, "reason": str}``.
    """
    if ok:
        return {"pydantic_schemas": True, "reason": "Use Pydantic v2 schemas with Field constraints and model_validator for cross-field checks"}
    return {"pydantic_schemas": False, "reason": "the pydantic_schemas idiom is not satisfied"}
def fastapi_patterns_dependency_injection_decision(ok: bool) -> dict:
    """Decide the dependency_injection decision.

    Grounded in the fastapi_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"dependency_injection": bool, "reason": str}``.
    """
    if ok:
        return {"dependency_injection": True, "reason": "Consolidate dependencies with Annotated type aliases and isolate auth from authorization"}
    return {"dependency_injection": False, "reason": "the dependency_injection idiom is not satisfied"}
def fastapi_patterns_router_endpoints_decision(ok: bool) -> dict:
    """Decide the router_endpoints decision.

    Grounded in the fastapi_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"router_endpoints": bool, "reason": str}``.
    """
    if ok:
        return {"router_endpoints": True, "reason": "Keep routes thin, declare typed response_model, and enforce deterministic ordering on pagination"}
    return {"router_endpoints": False, "reason": "the router_endpoints idiom is not satisfied"}
def fastapi_patterns_service_layer_decision(ok: bool) -> dict:
    """Decide the service_layer decision.

    Grounded in the fastapi_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"service_layer": bool, "reason": str}``.
    """
    if ok:
        return {"service_layer": True, "reason": "Put business logic in a transactional service layer and catch structural DB errors there"}
    return {"service_layer": False, "reason": "the service_layer idiom is not satisfied"}
def fastapi_patterns_testing_decision(ok: bool) -> dict:
    """Decide the testing decision.

    Grounded in the fastapi_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"testing": bool, "reason": str}``.
    """
    if ok:
        return {"testing": True, "reason": "Test with httpx ASGITransport, override dependencies, and use async pytest fixtures"}
    return {"testing": False, "reason": "the testing idiom is not satisfied"}
def fastapi_patterns_anti_logic_in_handler_decision(clean: bool) -> dict:
    """Decide the fastapi_patterns anti-logic_in_handler decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: business logic inside route handlers (should be in the service layer)"}
    return {"clean": False, "reason": "anti-pattern present: business logic inside route handlers (should be in the service layer)"}
def fastapi_patterns_anti_sync_db_in_async_decision(clean: bool) -> dict:
    """Decide the fastapi_patterns anti-sync_db_in_async decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: sync DB calls in async routes (blocks the event loop)"}
    return {"clean": False, "reason": "anti-pattern present: sync DB calls in async routes (blocks the event loop)"}
def fastapi_patterns_anti_no_response_model_decision(clean: bool) -> dict:
    """Decide the fastapi_patterns anti-no_response_model decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: route without a typed response_model (PII/data leak risk)"}
    return {"clean": False, "reason": "anti-pattern present: route without a typed response_model (PII/data leak risk)"}
def fastapi_patterns_anti_missing_ordering_decision(clean: bool) -> dict:
    """Decide the fastapi_patterns anti-missing_ordering decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: offset/limit pagination without deterministic ordering"}
    return {"clean": False, "reason": "anti-pattern present: offset/limit pagination without deterministic ordering"}
def fastapi_patterns_anti_broad_exception_decision(clean: bool) -> dict:
    """Decide the fastapi_patterns anti-broad_exception decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: broad except Exception handling"}
    return {"clean": False, "reason": "anti-pattern present: broad except Exception handling"}
def fastapi_patterns_anti_auth_conflation_decision(clean: bool) -> dict:
    """Decide the fastapi_patterns anti-auth_conflation decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: authorization checks conflated with authentication"}
    return {"clean": False, "reason": "anti-pattern present: authorization checks conflated with authentication"}


@dataclass(frozen=True)
class FastAPIReview:
    """A deterministic FastAPI code review."""

    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_fastapi_code(code: str) -> FastAPIReview:
    """Review FastAPI code: classify the area, detect anti-patterns,
    recommend a technique."""
    area = classify_pattern_area(code)
    return FastAPIReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: FastAPIReview) -> str:
    """Render the FastAPI code review report."""
    lines = ["# FastAPI Pattern Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    if review.anti_patterns:
        lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}")
    else:
        lines.append("- anti-patterns: none")
    return "\n".join(lines) + "\n"
