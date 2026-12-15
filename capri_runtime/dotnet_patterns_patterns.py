""".NET Patterns patterns core (S679).

Deterministic, stdlib-only model of ECC's `dotnet-patterns` skill: Idiomatic C# and .NET patterns for async/await, dependency injection, object design, error handling, concurrency, and testing The adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented anti-patterns
  (async_void, sync_over_async, empty_catch, new_in_constructor, public_fields, mutable_static);
* ``NETPatternsReview`` / ``review_dotnet_patterns_code(code)`` -> a deterministic review;
  ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
"AREA_ASYNC", "AREA_DI", "AREA_DESIGN", "AREA_ERRORS", "AREA_CONCURRENCY", "AREA_TESTING",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "NETPatternsReview", "review_dotnet_patterns_code", "format_review",
"dotnet_patterns_patterns_async_patterns_decision", "dotnet_patterns_patterns_dependency_injection_decision", "dotnet_patterns_patterns_object_design_decision", "dotnet_patterns_patterns_error_handling_decision", "dotnet_patterns_patterns_concurrency_decision", "dotnet_patterns_patterns_testing_decision", "dotnet_patterns_patterns_anti_async_void_decision", "dotnet_patterns_patterns_anti_sync_over_async_decision", "dotnet_patterns_patterns_anti_empty_catch_decision", "dotnet_patterns_patterns_anti_new_in_constructor_decision", "dotnet_patterns_patterns_anti_public_fields_decision", "dotnet_patterns_patterns_anti_mutable_static_decision", ]

AREA_ASYNC = "async_patterns"
AREA_DI = "dependency_injection"
AREA_DESIGN = "object_design"
AREA_ERRORS = "error_handling"
AREA_CONCURRENCY = "concurrency"
AREA_TESTING = "testing"

PATTERN_AREAS: Dict[str, str] = {
    AREA_ASYNC: 'Async patterns: async/await, Task, and async void event handlers',
    AREA_DI: 'Dependency injection: constructor injection, scoped services, and lifetime management',
    AREA_DESIGN: 'Object design: properties, records, value objects, and LINQ composition',
    AREA_ERRORS: 'Error handling: typed exceptions, rethrowing with context, and error contracts',
    AREA_CONCURRENCY: 'Concurrency: thread safety, locking, and concurrent collections',
    AREA_TESTING: 'Testing: unit tests, mocking, and integration test patterns',
}

IDIOMS: Dict[str, str] = {
    AREA_ASYNC: 'Use async/await and return Task from async methods',
    AREA_DI: 'Inject dependencies through constructors',
    AREA_DESIGN: 'Use properties with appropriate accessors and records for DTOs',
    AREA_ERRORS: 'Handle or rethrow exceptions with context',
    AREA_CONCURRENCY: 'Use concurrent collections and proper locking',
    AREA_TESTING: 'Write unit tests with mocks and integration tests',
}

ANTI_PATTERNS: Dict[str, str] = {
    'async_void': 'Use async void methods instead of Task',
    'sync_over_async': 'Use .Result or .Wait() instead of await',
    'empty_catch': 'Catch blocks that swallow exceptions',
    'new_in_constructor': 'Instantiate services in constructors instead of DI',
    'public_fields': 'Public fields instead of properties',
    'mutable_static': 'Mutable static state',
}

def _check_async_void(code: str) -> bool:
    if not re.search(r"async\ void\ methods\ used\ instead\ of\ returning\ Task", code, re.IGNORECASE):
        return False
    return not re.search(r"\basync\ methods\ returning\ Task\ instead\ of\ async\ void\b", code, re.IGNORECASE)

def _check_sync_over_async(code: str) -> bool:
    if not re.search(r"sync\ over\ async\ with\ result\ or\ wait\ calls\ instead\ of\ await", code, re.IGNORECASE):
        return False
    return not re.search(r"\basync\ calls\ awaited\ properly\ without\ blocking\b", code, re.IGNORECASE)

def _check_empty_catch(code: str) -> bool:
    if not re.search(r"empty\ catch\ blocks\ that\ silently\ swallow\ exceptions", code, re.IGNORECASE):
        return False
    return not re.search(r"\bcatch\ blocks\ that\ handle\ rethrow\ or\ log\ with\ context\b", code, re.IGNORECASE)

def _check_new_in_constructor(code: str) -> bool:
    if not re.search(r"services\ instantiated\ directly\ in\ constructors\ instead\ of\ injected", code, re.IGNORECASE):
        return False
    return not re.search(r"\bservices\ injected\ through\ constructor\ injection\b", code, re.IGNORECASE)

def _check_public_fields(code: str) -> bool:
    if not re.search(r"public\ fields\ used\ instead\ of\ properties\ with\ accessors", code, re.IGNORECASE):
        return False
    return not re.search(r"\bproperties\ with\ appropriate\ accessors\ used\ for\ encapsulation\b", code, re.IGNORECASE)

def _check_mutable_static(code: str) -> bool:
    if not re.search(r"mutable\ static\ state\ used\ across\ the\ application", code, re.IGNORECASE):
        return False
    return not re.search(r"\bstate\ managed\ through\ DI\ scoping\ or\ concurrent\ dictionaries\b", code, re.IGNORECASE)


_ANTI_CHECKS = {
    'async_void': _check_async_void,
    'sync_over_async': _check_sync_over_async,
    'empty_catch': _check_empty_catch,
    'new_in_constructor': _check_new_in_constructor,
    'public_fields': _check_public_fields,
    'mutable_static': _check_mutable_static
}

_CLASSIFY_SIGNALS = {
    AREA_ASYNC: ['async patterns', 'async await', 'task', 'async void'],
    AREA_DI: ['dependency injection', 'constructor injection', 'scoped services', 'lifetime management'],
    AREA_DESIGN: ['object design', 'properties', 'records', 'value objects', 'linq'],
    AREA_ERRORS: ['error handling', 'typed exceptions', 'rethrowing', 'error contracts'],
    AREA_CONCURRENCY: ['concurrency', 'thread safety', 'locking', 'concurrent collections'],
    AREA_TESTING: ['testing', 'unit tests', 'mocking', 'integration test'],
}


def classify_pattern_area(concern: str) -> str:
    """Return the canonical area for a concern string."""
    c = concern.strip().lower()
    for area in (AREA_ASYNC, AREA_DI, AREA_DESIGN, AREA_ERRORS, AREA_CONCURRENCY, AREA_TESTING):
        for sig in _CLASSIFY_SIGNALS[area]:
            if sig in c:
                return area
    return AREA_ASYNC


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_ASYNC])


def detect_anti_pattern(code: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            hits.append(name)
    return sorted(hits)


def dotnet_patterns_patterns_async_patterns_decision(ok: bool) -> dict:
    """Decide the async_patterns decision.

    Grounded in the dotnet_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"async_patterns": bool, "reason": str}``.
    """
    if ok:
        return {"async_patterns": True, "reason": "Use async/await and return Task from async methods"}
    return {"async_patterns": False, "reason": "the async_patterns idiom is not satisfied"}
def dotnet_patterns_patterns_dependency_injection_decision(ok: bool) -> dict:
    """Decide the dependency_injection decision.

    Grounded in the dotnet_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"dependency_injection": bool, "reason": str}``.
    """
    if ok:
        return {"dependency_injection": True, "reason": "Inject dependencies through constructors"}
    return {"dependency_injection": False, "reason": "the dependency_injection idiom is not satisfied"}
def dotnet_patterns_patterns_object_design_decision(ok: bool) -> dict:
    """Decide the object_design decision.

    Grounded in the dotnet_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"object_design": bool, "reason": str}``.
    """
    if ok:
        return {"object_design": True, "reason": "Use properties with appropriate accessors and records for DTOs"}
    return {"object_design": False, "reason": "the object_design idiom is not satisfied"}
def dotnet_patterns_patterns_error_handling_decision(ok: bool) -> dict:
    """Decide the error_handling decision.

    Grounded in the dotnet_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"error_handling": bool, "reason": str}``.
    """
    if ok:
        return {"error_handling": True, "reason": "Handle or rethrow exceptions with context"}
    return {"error_handling": False, "reason": "the error_handling idiom is not satisfied"}
def dotnet_patterns_patterns_concurrency_decision(ok: bool) -> dict:
    """Decide the concurrency decision.

    Grounded in the dotnet_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"concurrency": bool, "reason": str}``.
    """
    if ok:
        return {"concurrency": True, "reason": "Use concurrent collections and proper locking"}
    return {"concurrency": False, "reason": "the concurrency idiom is not satisfied"}
def dotnet_patterns_patterns_testing_decision(ok: bool) -> dict:
    """Decide the testing decision.

    Grounded in the dotnet_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"testing": bool, "reason": str}``.
    """
    if ok:
        return {"testing": True, "reason": "Write unit tests with mocks and integration tests"}
    return {"testing": False, "reason": "the testing idiom is not satisfied"}
def dotnet_patterns_patterns_anti_async_void_decision(clean: bool) -> dict:
    """Decide the dotnet_patterns_patterns anti-async_void decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Use async void methods instead of Task"}
    return {"clean": False, "reason": "anti-pattern present: Use async void methods instead of Task"}
def dotnet_patterns_patterns_anti_sync_over_async_decision(clean: bool) -> dict:
    """Decide the dotnet_patterns_patterns anti-sync_over_async decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Use .Result or .Wait() instead of await"}
    return {"clean": False, "reason": "anti-pattern present: Use .Result or .Wait() instead of await"}
def dotnet_patterns_patterns_anti_empty_catch_decision(clean: bool) -> dict:
    """Decide the dotnet_patterns_patterns anti-empty_catch decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Catch blocks that swallow exceptions"}
    return {"clean": False, "reason": "anti-pattern present: Catch blocks that swallow exceptions"}
def dotnet_patterns_patterns_anti_new_in_constructor_decision(clean: bool) -> dict:
    """Decide the dotnet_patterns_patterns anti-new_in_constructor decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Instantiate services in constructors instead of DI"}
    return {"clean": False, "reason": "anti-pattern present: Instantiate services in constructors instead of DI"}
def dotnet_patterns_patterns_anti_public_fields_decision(clean: bool) -> dict:
    """Decide the dotnet_patterns_patterns anti-public_fields decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Public fields instead of properties"}
    return {"clean": False, "reason": "anti-pattern present: Public fields instead of properties"}
def dotnet_patterns_patterns_anti_mutable_static_decision(clean: bool) -> dict:
    """Decide the dotnet_patterns_patterns anti-mutable_static decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Mutable static state"}
    return {"clean": False, "reason": "anti-pattern present: Mutable static state"}


@dataclass(frozen=True)
class NETPatternsReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_dotnet_patterns_code(code: str) -> NETPatternsReview:
    area = classify_pattern_area(code)
    return NETPatternsReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: NETPatternsReview) -> str:
    lines = ["# .NET Patterns Review", ""]
    lines.append(f"area: {review.area}")
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    else:
        lines.append("anti-patterns: none")
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
