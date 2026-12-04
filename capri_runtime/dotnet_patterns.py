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
"dotnet_data_models_decision", ]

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


def dotnet_data_models_decision(immutable_records: bool) -> Dict[str, object]:
    """Decide the .NET data-models decision.

    Mirrors the data_models idiom: prefer immutable records and
    init-only properties for data models.

    Args:
        immutable_records: whether data models are immutable records.

    Returns:
        ``{"immutable": bool, "reason": str}``.
    """
    if immutable_records:
        return {"immutable": True, "reason": "data models as immutable records with init-only properties"}
    return {"immutable": False, "reason": "mutable data models; prefer immutable records and init-only properties"}


def dotnet_dependency_injection_decision(interface_injected: bool) -> Dict[str, object]:
    """Decide the .NET dependency-injection decision.

    Mirrors the dependency_injection idiom: depend on interfaces and
    register implementations via the DI container with constructor
    injection.

    Args:
        interface_injected: whether dependencies are interface-based and constructor-injected.

    Returns:
        ``{"interface_injected": bool, "reason": str}``.
    """
    if interface_injected:
        return {"interface_injected": True, "reason": "dependencies on interfaces, registered via DI, constructor-injected"}
    return {"interface_injected": False, "reason": "concrete dependencies or field injection; depend on interfaces"}


def dotnet_async_await_decision(token_aware: bool) -> Dict[str, object]:
    """Decide the .NET async/await decision.

    Mirrors the async_await idiom: use async/await all the way with
    CancellationToken and Task.WhenAll for parallel work.

    Args:
        token_aware: whether async/await flows with CancellationToken and Task.WhenAll.

    Returns:
        ``{"token_aware": bool, "reason": str}``.
    """
    if token_aware:
        return {"token_aware": True, "reason": "async/await all the way with CancellationToken and Task.WhenAll"}
    return {"token_aware": False, "reason": "async not token-aware; add CancellationToken and Task.WhenAll"}


def dotnet_configuration_decision(typed_options: bool) -> Dict[str, object]:
    """Decide the .NET configuration decision.

    Mirrors the configuration idiom: bind configuration to strongly-typed
    options objects via the options pattern.

    Args:
        typed_options: whether config binds to typed options objects.

    Returns:
        ``{"typed_options": bool, "reason": str}``.
    """
    if typed_options:
        return {"typed_options": True, "reason": "config bound to strongly-typed options via the options pattern"}
    return {"typed_options": False, "reason": "config read ad-hoc; bind it to typed options objects"}


def dotnet_result_pattern_decision(explicit_result: bool) -> Dict[str, object]:
    """Decide the .NET result-pattern decision.

    Mirrors the result_pattern idiom: return an explicit Result<T> for
    expected success/failure instead of throwing.

    Args:
        explicit_result: whether expected failures return Result<T>.

    Returns:
        ``{"explicit_result": bool, "reason": str}``.
    """
    if explicit_result:
        return {"explicit_result": True, "reason": "expected success/failure returned as an explicit Result<T>"}
    return {"explicit_result": False, "reason": "expected failures thrown; return an explicit Result<T>"}


def dotnet_repository_decision(no_tracking: bool) -> Dict[str, object]:
    """Decide the .NET repository decision.

    Mirrors the repository idiom: use the repository pattern with EF
    Core, AsNoTracking for reads, and Include for relations.

    Args:
        no_tracking: whether reads use AsNoTracking.

    Returns:
        ``{"no_tracking": bool, "reason": str}``.
    """
    if no_tracking:
        return {"no_tracking": True, "reason": "repository pattern with EF Core, AsNoTracking reads, Include for relations"}
    return {"no_tracking": False, "reason": "reads not AsNoTracking; use the repository pattern with AsNoTracking"}


def dotnet_middleware_decision(invoke_async: bool) -> Dict[str, object]:
    """Decide the .NET middleware decision.

    Mirrors the middleware idiom: build middleware with InvokeAsync and a
    single try/finally for request timing.

    Args:
        invoke_async: whether middleware uses InvokeAsync with try/finally timing.

    Returns:
        ``{"invoke_async": bool, "reason": str}``.
    """
    if invoke_async:
        return {"invoke_async": True, "reason": "middleware uses InvokeAsync with a single try/finally for timing"}
    return {"invoke_async": False, "reason": "middleware not InvokeAsync-based; use it with try/finally timing"}


def dotnet_api_endpoints_decision(minimal_typed: bool) -> Dict[str, object]:
    """Decide the .NET API-endpoints decision.

    Mirrors the api_endpoints idiom: use minimal APIs with route groups,
    guard clauses, and TypedResults.

    Args:
        minimal_typed: whether endpoints use minimal APIs with TypedResults.

    Returns:
        ``{"minimal_typed": bool, "reason": str}``.
    """
    if minimal_typed:
        return {"minimal_typed": True, "reason": "minimal APIs with route groups, guard clauses, and TypedResults"}
    return {"minimal_typed": False, "reason": "endpoints not minimal/typed; use minimal APIs with TypedResults"}


def dotnet_anti_async_void_decision(async_task: bool) -> Dict[str, object]:
    """Decide the .NET anti-async-void decision.

    Args:
        async_task: whether async methods return Task, not void.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if async_task:
        return {"clean": True, "reason": "async methods return Task, not void"}
    return {"clean": False, "reason": "async void used; return Task instead"}


def dotnet_anti_blocking_on_async_decision(non_blocking: bool) -> Dict[str, object]:
    """Decide the .NET anti-blocking-on-async decision.

    Args:
        non_blocking: whether code does not block on async.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if non_blocking:
        return {"clean": True, "reason": "no blocking calls on async results"}
    return {"clean": False, "reason": "blocking on async; await instead of blocking"}


def dotnet_anti_new_in_constructor_decision(injected: bool) -> Dict[str, object]:
    """Decide the .NET anti-new-in-constructor decision.

    Args:
        injected: whether dependencies are injected, not newed in the constructor.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if injected:
        return {"clean": True, "reason": "dependencies injected, not constructed in the constructor"}
    return {"clean": False, "reason": "dependencies newed in the constructor; inject them"}


def dotnet_anti_public_fields_decision(properties: bool) -> Dict[str, object]:
    """Decide the .NET anti-public-fields decision.

    Args:
        properties: whether state uses properties, not public fields.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if properties:
        return {"clean": True, "reason": "state exposed via properties, not public fields"}
    return {"clean": False, "reason": "public fields used; expose state via properties"}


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
