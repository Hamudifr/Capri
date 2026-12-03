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
]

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
