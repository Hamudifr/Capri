"""FastAPI Patterns patterns core (S682).

Deterministic, stdlib-only model of ECC's `fastapi-patterns` skill: FastAPI best practices for project structure, Pydantic v2 schemas, dependency injection, async handlers, service layers, and testing The adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented anti-patterns
  (business_logic_in_handler, missing_response_model, sync_in_async, missing_transaction, raw_jwt_parse, unvalidated_input);
* ``FastAPIPatternsReview`` / ``review_fastapi_patterns_code(code)`` -> a deterministic review;
  ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
"AREA_STRUCTURE", "AREA_SCHEMAS", "AREA_DI", "AREA_HANDLERS", "AREA_SERVICES", "AREA_TESTING",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "FastAPIPatternsReview", "review_fastapi_patterns_code", "format_review",
"fastapi_patterns_patterns_project_structure_decision", "fastapi_patterns_patterns_pydantic_schemas_decision", "fastapi_patterns_patterns_dependency_injection_decision", "fastapi_patterns_patterns_async_handlers_decision", "fastapi_patterns_patterns_service_layer_decision", "fastapi_patterns_patterns_testing_decision", "fastapi_patterns_patterns_anti_business_logic_in_handler_decision", "fastapi_patterns_patterns_anti_missing_response_model_decision", "fastapi_patterns_patterns_anti_sync_in_async_decision", "fastapi_patterns_patterns_anti_missing_transaction_decision", "fastapi_patterns_patterns_anti_raw_jwt_parse_decision", "fastapi_patterns_patterns_anti_unvalidated_input_decision", ]

AREA_STRUCTURE = "project_structure"
AREA_SCHEMAS = "pydantic_schemas"
AREA_DI = "dependency_injection"
AREA_HANDLERS = "async_handlers"
AREA_SERVICES = "service_layer"
AREA_TESTING = "testing"

PATTERN_AREAS: Dict[str, str] = {
    AREA_STRUCTURE: 'Project structure: modular routers, settings, and app factory',
    AREA_SCHEMAS: 'Pydantic schemas: typed response_model, validation, and schema composition',
    AREA_DI: 'Dependency injection: Annotated dependencies, type-aliasing, and scoped sessions',
    AREA_HANDLERS: 'Async handlers: async def, non-blocking operations, and concurrency',
    AREA_SERVICES: 'Service layer: transactional service methods with error handling',
    AREA_TESTING: 'Testing: httpx, pytest, and async test patterns',
}

IDIOMS: Dict[str, str] = {
    AREA_STRUCTURE: 'Use modular routers and an app factory pattern',
    AREA_SCHEMAS: 'Declare typed response_model for every endpoint',
    AREA_DI: 'Consolidate dependencies via Annotated type-aliasing',
    AREA_HANDLERS: 'Write async handlers with non-blocking operations',
    AREA_SERVICES: 'Wrap mutations in transactional service methods',
    AREA_TESTING: 'Test with httpx and pytest async patterns',
}

ANTI_PATTERNS: Dict[str, str] = {
    'business_logic_in_handler': 'Business logic in route handlers',
    'missing_response_model': 'No typed response_model',
    'sync_in_async': 'Blocking calls in async handlers',
    'missing_transaction': 'Mutations without transaction boundaries',
    'raw_jwt_parse': 'Parse JWT without defensive casting',
    'unvalidated_input': 'Accept input without Pydantic validation',
}

def _check_business_logic_in_handler(code: str) -> bool:
    if not re.search(r"business\ logic\ placed\ inside\ route\ handlers\ instead\ of\ services", code, re.IGNORECASE):
        return False
    return not re.search(r"\bbusiness\ logic\ placed\ in\ a\ service\ layer\ outside\ handlers\b", code, re.IGNORECASE)

def _check_missing_response_model(code: str) -> bool:
    if not re.search(r"endpoints\ without\ a\ typed\ response_model\ declaration", code, re.IGNORECASE):
        return False
    return not re.search(r"\btyped\ response_model\ declared\ for\ every\ endpoint\b", code, re.IGNORECASE)

def _check_sync_in_async(code: str) -> bool:
    if not re.search(r"blocking\ calls\ used\ inside\ async\ handlers", code, re.IGNORECASE):
        return False
    return not re.search(r"\bnon-blocking\ async\ operations\ in\ async\ handlers\b", code, re.IGNORECASE)

def _check_missing_transaction(code: str) -> bool:
    if not re.search(r"database\ mutations\ without\ transaction\ boundaries", code, re.IGNORECASE):
        return False
    return not re.search(r"\bmutations\ wrapped\ in\ transaction\ boundaries\b", code, re.IGNORECASE)

def _check_raw_jwt_parse(code: str) -> bool:
    if not re.search(r"jwt\ parsed\ without\ defensive\ casting\ for\ payload\ variations", code, re.IGNORECASE):
        return False
    return not re.search(r"\bjwt\ parsed\ defensively\ with\ type\ casting\b", code, re.IGNORECASE)

def _check_unvalidated_input(code: str) -> bool:
    if not re.search(r"input\ accepted\ without\ pydantic\ schema\ validation", code, re.IGNORECASE):
        return False
    return not re.search(r"\binput\ validated\ through\ pydantic\ schemas\b", code, re.IGNORECASE)


_ANTI_CHECKS = {
    'business_logic_in_handler': _check_business_logic_in_handler,
    'missing_response_model': _check_missing_response_model,
    'sync_in_async': _check_sync_in_async,
    'missing_transaction': _check_missing_transaction,
    'raw_jwt_parse': _check_raw_jwt_parse,
    'unvalidated_input': _check_unvalidated_input
}

_CLASSIFY_SIGNALS = {
    AREA_STRUCTURE: ['project structure', 'modular routers', 'app factory', 'settings'],
    AREA_SCHEMAS: ['pydantic schemas', 'typed response_model', 'schema validation', 'response_model'],
    AREA_DI: ['dependency injection', 'annotated dependencies', 'type-aliasing', 'scoped sessions'],
    AREA_HANDLERS: ['async handlers', 'async def', 'non-blocking', 'concurrency'],
    AREA_SERVICES: ['service layer', 'transactional', 'service methods', 'error handling'],
    AREA_TESTING: ['testing', 'httpx', 'pytest', 'async test'],
}


def classify_pattern_area(concern: str) -> str:
    """Return the canonical area for a concern string."""
    c = concern.strip().lower()
    for area in (AREA_STRUCTURE, AREA_SCHEMAS, AREA_DI, AREA_HANDLERS, AREA_SERVICES, AREA_TESTING):
        for sig in _CLASSIFY_SIGNALS[area]:
            if sig in c:
                return area
    return AREA_STRUCTURE


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_STRUCTURE])


def detect_anti_pattern(code: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            hits.append(name)
    return sorted(hits)


def fastapi_patterns_patterns_project_structure_decision(ok: bool) -> dict:
    """Decide the project_structure decision.

    Grounded in the fastapi_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"project_structure": bool, "reason": str}``.
    """
    if ok:
        return {"project_structure": True, "reason": "Use modular routers and an app factory pattern"}
    return {"project_structure": False, "reason": "the project_structure idiom is not satisfied"}
def fastapi_patterns_patterns_pydantic_schemas_decision(ok: bool) -> dict:
    """Decide the pydantic_schemas decision.

    Grounded in the fastapi_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"pydantic_schemas": bool, "reason": str}``.
    """
    if ok:
        return {"pydantic_schemas": True, "reason": "Declare typed response_model for every endpoint"}
    return {"pydantic_schemas": False, "reason": "the pydantic_schemas idiom is not satisfied"}
def fastapi_patterns_patterns_dependency_injection_decision(ok: bool) -> dict:
    """Decide the dependency_injection decision.

    Grounded in the fastapi_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"dependency_injection": bool, "reason": str}``.
    """
    if ok:
        return {"dependency_injection": True, "reason": "Consolidate dependencies via Annotated type-aliasing"}
    return {"dependency_injection": False, "reason": "the dependency_injection idiom is not satisfied"}
def fastapi_patterns_patterns_async_handlers_decision(ok: bool) -> dict:
    """Decide the async_handlers decision.

    Grounded in the fastapi_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"async_handlers": bool, "reason": str}``.
    """
    if ok:
        return {"async_handlers": True, "reason": "Write async handlers with non-blocking operations"}
    return {"async_handlers": False, "reason": "the async_handlers idiom is not satisfied"}
def fastapi_patterns_patterns_service_layer_decision(ok: bool) -> dict:
    """Decide the service_layer decision.

    Grounded in the fastapi_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"service_layer": bool, "reason": str}``.
    """
    if ok:
        return {"service_layer": True, "reason": "Wrap mutations in transactional service methods"}
    return {"service_layer": False, "reason": "the service_layer idiom is not satisfied"}
def fastapi_patterns_patterns_testing_decision(ok: bool) -> dict:
    """Decide the testing decision.

    Grounded in the fastapi_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"testing": bool, "reason": str}``.
    """
    if ok:
        return {"testing": True, "reason": "Test with httpx and pytest async patterns"}
    return {"testing": False, "reason": "the testing idiom is not satisfied"}
def fastapi_patterns_patterns_anti_business_logic_in_handler_decision(clean: bool) -> dict:
    """Decide the fastapi_patterns_patterns anti-business_logic_in_handler decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Business logic in route handlers"}
    return {"clean": False, "reason": "anti-pattern present: Business logic in route handlers"}
def fastapi_patterns_patterns_anti_missing_response_model_decision(clean: bool) -> dict:
    """Decide the fastapi_patterns_patterns anti-missing_response_model decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: No typed response_model"}
    return {"clean": False, "reason": "anti-pattern present: No typed response_model"}
def fastapi_patterns_patterns_anti_sync_in_async_decision(clean: bool) -> dict:
    """Decide the fastapi_patterns_patterns anti-sync_in_async decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Blocking calls in async handlers"}
    return {"clean": False, "reason": "anti-pattern present: Blocking calls in async handlers"}
def fastapi_patterns_patterns_anti_missing_transaction_decision(clean: bool) -> dict:
    """Decide the fastapi_patterns_patterns anti-missing_transaction decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Mutations without transaction boundaries"}
    return {"clean": False, "reason": "anti-pattern present: Mutations without transaction boundaries"}
def fastapi_patterns_patterns_anti_raw_jwt_parse_decision(clean: bool) -> dict:
    """Decide the fastapi_patterns_patterns anti-raw_jwt_parse decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Parse JWT without defensive casting"}
    return {"clean": False, "reason": "anti-pattern present: Parse JWT without defensive casting"}
def fastapi_patterns_patterns_anti_unvalidated_input_decision(clean: bool) -> dict:
    """Decide the fastapi_patterns_patterns anti-unvalidated_input decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Accept input without Pydantic validation"}
    return {"clean": False, "reason": "anti-pattern present: Accept input without Pydantic validation"}


@dataclass(frozen=True)
class FastAPIPatternsReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_fastapi_patterns_code(code: str) -> FastAPIPatternsReview:
    area = classify_pattern_area(code)
    return FastAPIPatternsReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: FastAPIPatternsReview) -> str:
    lines = ["# FastAPI Patterns Review", ""]
    lines.append(f"area: {review.area}")
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    else:
        lines.append("anti-patterns: none")
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
