""".NET patterns core (S410).

Deterministic, stdlib-only model of ECC's `dotnet-patterns` skill:
idiomatic C# and .NET patterns for building robust, performant, and
maintainable applications — immutability and data models, dependency
injection and abstractions, async/await, the options pattern, the
result pattern, the repository pattern with EF Core, middleware and
the request pipeline, minimal APIs, and guard clauses. The skill ships
C# examples; the adoptable deterministic core is the **classification,
idiom selection, anti-pattern detection, and review machinery**:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> the pattern
  area a concern or code snippet belongs to;
* ``IDIOMS`` / ``select_idiom(area)`` -> the recommended technique for an
  area;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> detect documented
  anti-patterns (async void, blocking on async via .Result/.Wait(),
  swallowed exceptions, `new` in constructors, public fields, dynamic
  in business logic, mutable static state, string.Format in loops);
* ``DotnetReview`` / ``review_dotnet_code(code)`` -> a deterministic
  review combining area classification, detected anti-patterns, and
  idiom recommendations;
* ``format_review(review)`` -> render the review report.

The .NET runtime is external; classification and detection are fully
deterministic and testable.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_MODELS", "AREA_DI", "AREA_ASYNC", "AREA_CONFIG",
    "AREA_RESULT", "AREA_REPOSITORY", "AREA_MIDDLEWARE", "AREA_API",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "DotnetReview", "review_dotnet_code", "format_review",
]

AREA_MODELS = "data_models"
AREA_DI = "dependency_injection"
AREA_ASYNC = "async_await"
AREA_CONFIG = "configuration"
AREA_RESULT = "result_pattern"
AREA_REPOSITORY = "repository"
AREA_MIDDLEWARE = "middleware"
AREA_API = "api_endpoints"

PATTERN_AREAS: Dict[str, str] = {
    AREA_MODELS: "immutability, records, init-only properties, value objects",
    AREA_DI: "interface-based dependencies, DI container registration, constructor injection",
    AREA_ASYNC: "async/await, CancellationToken, parallel Task.WhenAll",
    AREA_CONFIG: "options pattern, strongly-typed configuration sections",
    AREA_RESULT: "explicit success/failure result instead of throwing",
    AREA_REPOSITORY: "repository pattern with EF Core, AsNoTracking, Include",
    AREA_MIDDLEWARE: "middleware, request pipeline, InvokeAsync",
    AREA_API: "minimal APIs, route groups, guard clauses, TypedResults",
}

# Recommended technique per area.
IDIOMS: Dict[str, str] = {
    AREA_MODELS: "Prefer immutable records and init-only properties for data models",
    AREA_DI: "Depend on interfaces and register implementations via the DI container with constructor injection",
    AREA_ASYNC: "Use async/await all the way with CancellationToken and Task.WhenAll for parallel work",
    AREA_CONFIG: "Bind configuration to strongly-typed options objects via the options pattern",
    AREA_RESULT: "Return an explicit Result<T> for expected success/failure instead of throwing",
    AREA_REPOSITORY: "Use the repository pattern with EF Core, AsNoTracking for reads, and Include for relations",
    AREA_MIDDLEWARE: "Build middleware with InvokeAsync and a single try/finally for request timing",
    AREA_API: "Use minimal APIs with route groups, guard clauses, and TypedResults",
}

# Anti-pattern -> detection predicate over code text.
def _async_void(code: str) -> bool:
    return bool(re.search(r"async\s+void\s+\w+\s*\(", code, re.IGNORECASE))


def _blocking_on_async(code: str) -> bool:
    return bool(re.search(r"\.Result\b|\.Wait\s*\(", code, re.IGNORECASE)) and bool(
        re.search(r"async|await|Task", code, re.IGNORECASE)
    )


def _swallow_exception(code: str) -> bool:
    return bool(re.search(r"catch\s*\(\s*Exception\b[^)]*\)\s*\{\s*\}", code, re.IGNORECASE))


def _new_in_constructor(code: str) -> bool:
    return bool(re.search(r"public\s+\w+\s*\([^)]*\)\s*\{\s*(this\.\w+\s*=\s*)?new\s+\w+\s*\(", code, re.IGNORECASE))


def _public_fields(code: str) -> bool:
    return bool(re.search(r"public\s+(?!class\b|record\b|interface\b|enum\b|static\b|async\b|void\b|Task\b|Task<|Task\s|async\s)[\w<>\[\],\s]+?\s+\w+\s*;", code, re.IGNORECASE)) and bool(
        re.search(r"public\s+[\w<>\[\],\s]+?\s+\w+\s*;", code, re.IGNORECASE)
    )


def _dynamic_in_logic(code: str) -> bool:
    return bool(re.search(r"\bdynamic\s+\w+\s*=", code, re.IGNORECASE))


def _mutable_static_state(code: str) -> bool:
    return bool(re.search(r"static\s+[\w<>\[\],.]+\s+\w+\s*=\s*(new\s+List|new\s+Dictionary|new\s+HashSet|new\s+ConcurrentDictionary)", code, re.IGNORECASE))


def _string_format_in_loop(code: str) -> bool:
    return bool(re.search(r"(for|foreach)\s*\(", code, re.IGNORECASE)) and bool(
        re.search(r"string\.Format\s*\(", code, re.IGNORECASE)
    )


ANTI_PATTERNS: Dict[str, str] = {
    "async_void": "async void methods (return Task except for event handlers)",
    "blocking_on_async": "blocking on async with .Result or .Wait()",
    "swallow_exception": "catch (Exception) with an empty body",
    "new_in_constructor": "new Service() instantiated inside a constructor instead of DI",
    "public_fields": "public fields instead of properties with accessors",
    "dynamic_in_logic": "dynamic in business logic",
    "mutable_static_state": "mutable static state",
    "string_format_in_loop": "string.Format inside a loop",
}
_ANTI_CHECKS = {
    "async_void": _async_void,
    "blocking_on_async": _blocking_on_async,
    "swallow_exception": _swallow_exception,
    "new_in_constructor": _new_in_constructor,
    "public_fields": _public_fields,
    "dynamic_in_logic": _dynamic_in_logic,
    "mutable_static_state": _mutable_static_state,
    "string_format_in_loop": _string_format_in_loop,
}


def classify_pattern_area(concern: str) -> str:
    """Classify a concern or code snippet into a .NET pattern area.

    Matches keyword signals; defaults to data_models for unrecognized
    input.
    """
    c = concern.strip().lower()
    signals = {
        AREA_MODELS: ("immutability", "record", "init-only", "init only", "value object", "data model", "mutable model", "immutable"),
        AREA_DI: ("dependency injection", "di container", "interface", "constructor injection", "register", "abstraction", "scoped", "addscoped"),
        AREA_ASYNC: ("async await", "async task", "async method", "await", "cancellationtoken", "task.whenall", "parallel", "async/await"),
        AREA_CONFIG: ("options pattern", "configuration", "config", "strongly-typed", "options<", "getsection"),
        AREA_RESULT: ("result pattern", "result<", "success failure", "explicit result", "placeorder"),
        AREA_REPOSITORY: ("repository", "ef core", "asnotracking", "include", "dbcontext", "savechanges"),
        AREA_MIDDLEWARE: ("middleware", "request pipeline", "invokeasync", "requestdelegate", "pipeline"),
        AREA_API: ("minimal api", "minimalapi", "route group", "mapgroup", "mapget", "mappost", "guard clause", "typedresults"),
    }
    for area in (AREA_MODELS, AREA_DI, AREA_ASYNC, AREA_CONFIG,
                 AREA_RESULT, AREA_REPOSITORY, AREA_MIDDLEWARE, AREA_API):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_MODELS


def select_idiom(area: str) -> str:
    """Return the recommended technique for a pattern area."""
    return IDIOMS.get(area, IDIOMS[AREA_MODELS])


def detect_anti_pattern(code: str) -> List[str]:
    """Detect documented .NET anti-patterns in code text."""
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


@dataclass(frozen=True)
class DotnetReview:
    """A deterministic .NET code review."""

    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_dotnet_code(code: str) -> DotnetReview:
    """Review .NET code: classify the area, detect anti-patterns,
    recommend a technique."""
    area = classify_pattern_area(code)
    return DotnetReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: DotnetReview) -> str:
    """Render the .NET code review report."""
    lines = ["# .NET Pattern Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    if review.anti_patterns:
        lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}")
    else:
        lines.append("- anti-patterns: none")
    return "\n".join(lines) + "\n"
