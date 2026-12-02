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
]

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
