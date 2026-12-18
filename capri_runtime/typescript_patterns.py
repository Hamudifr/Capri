"""TypeScript development patterns core (S382).

Deterministic, stdlib-only model of ECC's typescript-patterns skill: strict,
type-safe, maintainable TypeScript. The skill ships code examples, an idiom
guide, and anti-patterns; the adoptable deterministic core is the
**classification, idiom selection, anti-pattern detection, and review
machinery**:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> the TypeScript
  pattern area a concern or code snippet belongs to;
* ``IDIOMS`` / ``select_idiom(area)`` -> the recommended idiom for an area;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> detect documented
  anti-patterns (``any`` as a speed hack, enum usage, silent catch, promise
  chains, barrel exports);
* ``TypeScriptReview`` / ``review_typescript_code(code)`` -> a deterministic
  review combining area classification, detected anti-patterns, and idiom
  recommendations;
* ``format_review(review)`` -> render the review report.

The tsc/eslint execution is external; classification and detection are fully
deterministic and testable.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_STRICTNESS", "AREA_TYPE_DESIGN", "AREA_NARROWING", "AREA_ERRORS",
    "AREA_ASYNC", "AREA_MODULES", "AREA_DEPENDENCIES", "AREA_PERFORMANCE",
    "AREA_TYPE_TESTING", "AREA_NULL",
    "PATTERN_AREAS",
    "IDIOMS",
    "ANTI_PATTERNS",
    "classify_pattern_area",
    "select_idiom",
    "detect_anti_pattern",
    "TypeScriptReview",
    "review_typescript_code",
    "format_review",
"typescript_patterns_strictness_decision", "typescript_patterns_type_design_decision", "typescript_patterns_narrowing_decision", "typescript_patterns_error_handling_decision", "typescript_patterns_async__decision", "typescript_patterns_modules_decision", "typescript_patterns_dependencies_decision", "typescript_patterns_performance_decision", "typescript_patterns_type_testing_decision", "typescript_patterns_null_undefined_decision", "typescript_patterns_anti_any_as_speed_hack_decision", "typescript_patterns_anti_enum_usage_decision", "typescript_patterns_anti_silent_catch_decision", "typescript_patterns_anti_promise_chains_decision", "typescript_patterns_anti_barrel_exports_decision", ]

AREA_STRICTNESS = "strictness"
AREA_TYPE_DESIGN = "type_design"
AREA_NARROWING = "narrowing"
AREA_ERRORS = "error_handling"
AREA_ASYNC = "async"
AREA_MODULES = "modules"
AREA_DEPENDENCIES = "dependencies"
AREA_PERFORMANCE = "performance"
AREA_TYPE_TESTING = "type_testing"
AREA_NULL = "null_undefined"

PATTERN_AREAS: Dict[str, str] = {
    AREA_STRICTNESS: "strict compiler configuration",
    AREA_TYPE_DESIGN: "interfaces, unions, generics, brands",
    AREA_NARROWING: "type predicates, assertion functions, boundary validation",
    AREA_ERRORS: "Result types, error context, fail at the boundary",
    AREA_ASYNC: "Promise.allSettled, bounded concurrency, timeouts/cancellation",
    AREA_MODULES: "module boundaries, named exports, barrels",
    AREA_DEPENDENCIES: "diagnose-then-add, runtime validation, compiler speed",
    AREA_PERFORMANCE: "types are free, avoid re-copying, memoize",
    AREA_TYPE_TESTING: "type-level tests, satisfies",
    AREA_NULL: "T | undefined discipline",
}

# Recommended idiom per area.
IDIOMS: Dict[str, str] = {
    AREA_STRICTNESS: "Strict mode is the baseline: strict, noUncheckedIndexedAccess, exactOptionalPropertyTypes",
    AREA_TYPE_DESIGN: "interface for shapes, type for unions/tuples; discriminated unions as the default state machine",
    AREA_NARROWING: "Validate at the boundary, trust inside; type predicates and assertion functions over casts",
    AREA_ERRORS: "Fail at the boundary, handle at the edge; Result types for expected failures; preserve error cause",
    AREA_ASYNC: "Promise.allSettled for independent fan-out; bound concurrency; thread AbortSignal for cancellation",
    AREA_MODULES: "Small named modules; explicit named exports; avoid barrel bloat and circular imports",
    AREA_DEPENDENCIES: "Diagnose then add; prefer built-ins; runtime validation bridges untrusted data to types",
    AREA_PERFORMANCE: "Types are free, structures are not; spread at the point of change; memoize idempotent computation",
    AREA_TYPE_TESTING: "Assert the types, not just the runtime; use satisfies to preserve intent",
    AREA_NULL: "Use T | undefined and check explicitly; avoid deep ?. chains and truthiness checks",
}

# Anti-pattern -> detection signal (substring in code).
ANTI_PATTERNS: Dict[str, str] = {
    "any_as_speed_hack": "as any",
    "enum_usage": "enum ",
    "silent_catch": "catch {}",
    "promise_chains": ".then(",
    "barrel_exports": "export *",
}


def classify_pattern_area(concern: str) -> str:
    """Classify a concern or code snippet into a TypeScript pattern area.

    Matches keyword signals; defaults to type_design for unrecognized input.
    """
    c = concern.strip().lower()
    signals = {
        AREA_STRICTNESS: ("strict", "tsconfig", "nouncheckedindexedaccess", "compiler option", "noimplicitany"),
        AREA_TYPE_DESIGN: ("interface", "union", "generic", "brand", "discriminated", "type alias", "mapped type"),
        AREA_NARROWING: ("narrow", "type predicate", "assertion function", "isrecord", "validate at the boundary", "unknown"),
        AREA_ERRORS: ("error", "result type", "try/catch", "catch", "throw", "cause", "expected failure"),
        AREA_ASYNC: ("async", "await", "promise", "allsettled", "concurrency", "abortsignal", "timeout"),
        AREA_MODULES: ("module", "export", "import", "barrel", "boundary", "circular"),
        AREA_DEPENDENCIES: ("dependency", "import", "zod", "schema", "runtime validation", "build"),
        AREA_PERFORMANCE: ("performance", "memoize", "cache", "spread", "hot path", "cost"),
        AREA_TYPE_TESTING: ("type test", "expecttypeof", "satisfies", "type-level"),
        AREA_NULL: ("undefined", "null", "optional chaining", "truthiness", "not found"),
    }
    # Order matters: check more specific areas first.
    for area in (AREA_STRICTNESS, AREA_TYPE_DESIGN, AREA_NARROWING, AREA_ERRORS,
                 AREA_ASYNC, AREA_MODULES, AREA_DEPENDENCIES, AREA_PERFORMANCE,
                 AREA_TYPE_TESTING, AREA_NULL):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_TYPE_DESIGN


def select_idiom(area: str) -> str:
    """Return the recommended idiom for a pattern area."""
    return IDIOMS.get(area, IDIOMS[AREA_TYPE_DESIGN])


def detect_anti_pattern(code: str) -> List[str]:
    """Detect documented TypeScript anti-patterns in code text."""
    found: List[str] = []
    for name, signal in ANTI_PATTERNS.items():
        if signal in code:
            found.append(name)
    return found


def typescript_patterns_strictness_decision(ok: bool) -> dict:
    """Decide the strictness decision.

    Grounded in the typescript_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"strictness": bool, "reason": str}``.
    """
    if ok:
        return {"strictness": True, "reason": "Strict mode is the baseline: strict, noUncheckedIndexedAccess, exactOptionalPropertyTypes"}
    return {"strictness": False, "reason": "the strictness idiom is not satisfied"}
def typescript_patterns_type_design_decision(ok: bool) -> dict:
    """Decide the type_design decision.

    Grounded in the typescript_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"type_design": bool, "reason": str}``.
    """
    if ok:
        return {"type_design": True, "reason": "interface for shapes, type for unions/tuples; discriminated unions as the default state machine"}
    return {"type_design": False, "reason": "the type_design idiom is not satisfied"}
def typescript_patterns_narrowing_decision(ok: bool) -> dict:
    """Decide the narrowing decision.

    Grounded in the typescript_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"narrowing": bool, "reason": str}``.
    """
    if ok:
        return {"narrowing": True, "reason": "Validate at the boundary, trust inside; type predicates and assertion functions over casts"}
    return {"narrowing": False, "reason": "the narrowing idiom is not satisfied"}
def typescript_patterns_error_handling_decision(ok: bool) -> dict:
    """Decide the error_handling decision.

    Grounded in the typescript_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"error_handling": bool, "reason": str}``.
    """
    if ok:
        return {"error_handling": True, "reason": "Fail at the boundary, handle at the edge; Result types for expected failures; preserve error cause"}
    return {"error_handling": False, "reason": "the error_handling idiom is not satisfied"}
def typescript_patterns_async__decision(ok: bool) -> dict:
    """Decide the async decision.

    Grounded in the typescript_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"async": bool, "reason": str}``.
    """
    if ok:
        return {"async": True, "reason": "Promise.allSettled for independent fan-out; bound concurrency; thread AbortSignal for cancellation"}
    return {"async": False, "reason": "the async idiom is not satisfied"}
def typescript_patterns_modules_decision(ok: bool) -> dict:
    """Decide the modules decision.

    Grounded in the typescript_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"modules": bool, "reason": str}``.
    """
    if ok:
        return {"modules": True, "reason": "Small named modules; explicit named exports; avoid barrel bloat and circular imports"}
    return {"modules": False, "reason": "the modules idiom is not satisfied"}
def typescript_patterns_dependencies_decision(ok: bool) -> dict:
    """Decide the dependencies decision.

    Grounded in the typescript_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"dependencies": bool, "reason": str}``.
    """
    if ok:
        return {"dependencies": True, "reason": "Diagnose then add; prefer built-ins; runtime validation bridges untrusted data to types"}
    return {"dependencies": False, "reason": "the dependencies idiom is not satisfied"}
def typescript_patterns_performance_decision(ok: bool) -> dict:
    """Decide the performance decision.

    Grounded in the typescript_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"performance": bool, "reason": str}``.
    """
    if ok:
        return {"performance": True, "reason": "Types are free, structures are not; spread at the point of change; memoize idempotent computation"}
    return {"performance": False, "reason": "the performance idiom is not satisfied"}
def typescript_patterns_type_testing_decision(ok: bool) -> dict:
    """Decide the type_testing decision.

    Grounded in the typescript_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"type_testing": bool, "reason": str}``.
    """
    if ok:
        return {"type_testing": True, "reason": "Assert the types, not just the runtime; use satisfies to preserve intent"}
    return {"type_testing": False, "reason": "the type_testing idiom is not satisfied"}
def typescript_patterns_null_undefined_decision(ok: bool) -> dict:
    """Decide the null_undefined decision.

    Grounded in the typescript_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"null_undefined": bool, "reason": str}``.
    """
    if ok:
        return {"null_undefined": True, "reason": "Use T | undefined and check explicitly; avoid deep ?. chains and truthiness checks"}
    return {"null_undefined": False, "reason": "the null_undefined idiom is not satisfied"}
def typescript_patterns_anti_any_as_speed_hack_decision(clean: bool) -> dict:
    """Decide the typescript_patterns anti-any_as_speed_hack decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: as any"}
    return {"clean": False, "reason": "anti-pattern present: as any"}
def typescript_patterns_anti_enum_usage_decision(clean: bool) -> dict:
    """Decide the typescript_patterns anti-enum_usage decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: enum "}
    return {"clean": False, "reason": "anti-pattern present: enum "}
def typescript_patterns_anti_silent_catch_decision(clean: bool) -> dict:
    """Decide the typescript_patterns anti-silent_catch decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: catch {}"}
    return {"clean": False, "reason": "anti-pattern present: catch {}"}
def typescript_patterns_anti_promise_chains_decision(clean: bool) -> dict:
    """Decide the typescript_patterns anti-promise_chains decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: .then("}
    return {"clean": False, "reason": "anti-pattern present: .then("}
def typescript_patterns_anti_barrel_exports_decision(clean: bool) -> dict:
    """Decide the typescript_patterns anti-barrel_exports decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: export *"}
    return {"clean": False, "reason": "anti-pattern present: export *"}


@dataclass(frozen=True)
class TypeScriptReview:
    """A deterministic TypeScript code review."""

    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_typescript_code(code: str) -> TypeScriptReview:
    """Review TypeScript code: classify the area, detect anti-patterns,
    recommend an idiom."""
    area = classify_pattern_area(code)
    return TypeScriptReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: TypeScriptReview) -> str:
    """Render the TypeScript code review report."""
    lines = ["# TypeScript Pattern Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    if review.anti_patterns:
        lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}")
    else:
        lines.append("- anti-patterns: none")
    return "\n".join(lines) + "\n"
