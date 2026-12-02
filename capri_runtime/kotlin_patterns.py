"""Kotlin development patterns core (S383).

Deterministic, stdlib-only model of ECC's kotlin-patterns skill: idiomatic,
type-safe, maintainable Kotlin. The skill ships code examples, an idiom
reference, and anti-patterns; the adoptable deterministic core is the
**classification, idiom selection, anti-pattern detection, and review
machinery**:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> the Kotlin pattern
  area a concern or code snippet belongs to;
* ``IDIOMS`` / ``select_idiom(area)`` -> the recommended idiom for an area;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> detect documented
  anti-patterns (force-unwrapping ``!!``, mutable state, ``GlobalScope``,
  exception control flow, deeply nested scope functions);
* ``KotlinReview`` / ``review_kotlin_code(code)`` -> a deterministic review
  combining area classification, detected anti-patterns, and idiom
  recommendations;
* ``format_review(review)`` -> render the review report.

The kotlinc/Gradle execution is external; classification and detection are
fully deterministic and testable.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_NULL_SAFETY", "AREA_IMMUTABILITY", "AREA_EXPRESSION_BODIES",
    "AREA_DATA_CLASSES", "AREA_SEALED", "AREA_SCOPE_FUNCTIONS",
    "AREA_EXTENSIONS", "AREA_COROUTINES", "AREA_DELEGATION",
    "AREA_DSL", "AREA_SEQUENCES", "AREA_ERRORS", "AREA_COLLECTIONS",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "KotlinReview", "review_kotlin_code", "format_review",
]

AREA_NULL_SAFETY = "null_safety"
AREA_IMMUTABILITY = "immutability"
AREA_EXPRESSION_BODIES = "expression_bodies"
AREA_DATA_CLASSES = "data_classes"
AREA_SEALED = "sealed_classes"
AREA_SCOPE_FUNCTIONS = "scope_functions"
AREA_EXTENSIONS = "extension_functions"
AREA_COROUTINES = "coroutines"
AREA_DELEGATION = "delegation"
AREA_DSL = "dsl_builders"
AREA_SEQUENCES = "sequences"
AREA_ERRORS = "error_handling"
AREA_COLLECTIONS = "collections"

PATTERN_AREAS: Dict[str, str] = {
    AREA_NULL_SAFETY: "nullable types, safe calls, Elvis operator",
    AREA_IMMUTABILITY: "val over var, immutable collections, copy()",
    AREA_EXPRESSION_BODIES: "expression bodies, expression when",
    AREA_DATA_CLASSES: "data classes, value classes",
    AREA_SEALED: "sealed classes and sealed interfaces",
    AREA_SCOPE_FUNCTIONS: "let/apply/also/run/with scope functions",
    AREA_EXTENSIONS: "extension functions, collection extensions",
    AREA_COROUTINES: "structured concurrency, async/await, Flow",
    AREA_DELEGATION: "property delegation, interface delegation",
    AREA_DSL: "type-safe DSL builders, @DslMarker",
    AREA_SEQUENCES: "Sequence for lazy evaluation",
    AREA_ERRORS: "Result type, require/check, error handling",
    AREA_COLLECTIONS: "idiomatic collection processing",
}

# Recommended idiom per area.
IDIOMS: Dict[str, str] = {
    AREA_NULL_SAFETY: "Non-nullable types by default; safe calls ?. and Elvis ?: instead of !!",
    AREA_IMMUTABILITY: "val over var, immutable collections, transform with copy()",
    AREA_EXPRESSION_BODIES: "Expression bodies and expression when for concise, readable functions",
    AREA_DATA_CLASSES: "data class for value objects; @JvmInline value class for zero-overhead type safety",
    AREA_SEALED: "sealed class/interface for restricted hierarchies with exhaustive when",
    AREA_SCOPE_FUNCTIONS: "Chain safe calls instead of nesting scope functions",
    AREA_EXTENSIONS: "Domain-specific extension functions; scoped extensions to avoid namespace pollution",
    AREA_COROUTINES: "Structured concurrency with coroutineScope/supervisorScope; Flow for reactive streams",
    AREA_DELEGATION: "Property delegation by lazy/observable/map; delegate interfaces by delegate",
    AREA_DSL: "Type-safe builders with @DslMarker and lambda receivers",
    AREA_SEQUENCES: "Use Sequence for large collections and infinite generators",
    AREA_ERRORS: "Result type for domain operations; require/check preconditions; runCatching to chain",
    AREA_COLLECTIONS: "Chained filter/sortedBy/map, groupBy/associateBy/partition for collection work",
}

# Anti-pattern -> detection predicate over code text.
def _force_unwrap(code: str) -> bool:
    return "!!" in code


def _mutable_state(code: str) -> bool:
    if re.search(r"(?m)^\s*var\b", code):
        return True
    return re.search(r"\b(mutableListOf|mutableMapOf|mutableSetOf)\b", code) is not None


def _global_scope(code: str) -> bool:
    return "GlobalScope" in code


def _exception_control_flow(code: str) -> bool:
    return "try" in code and "catch" in code and "throw" in code


def _nested_scope(code: str) -> bool:
    return code.count("?.let {") >= 2


ANTI_PATTERNS: Dict[str, str] = {
    "force_unwrap": "!! force-unwrapping nullable types",
    "mutable_state": "mutable var/mutable collections or global state",
    "global_scope": "GlobalScope ignoring coroutine scope",
    "exception_control_flow": "exceptions used for control flow (try/catch/throw)",
    "nested_scope": "deeply nested scope functions",
}
_ANTI_CHECKS = {
    "force_unwrap": _force_unwrap,
    "mutable_state": _mutable_state,
    "global_scope": _global_scope,
    "exception_control_flow": _exception_control_flow,
    "nested_scope": _nested_scope,
}


def classify_pattern_area(concern: str) -> str:
    """Classify a concern or code snippet into a Kotlin pattern area.

    Matches keyword signals; defaults to null_safety for unrecognized input.
    """
    c = concern.strip().lower()
    signals = {
        AREA_NULL_SAFETY: ("null", "safe call", "elvis", "?.", "nullable", "not null"),
        AREA_IMMUTABILITY: ("immutable", "val over var", "copy(", "mutable", "immutability"),
        AREA_EXPRESSION_BODIES: ("expression body", "expression when", "when expression", "single expression"),
        AREA_DATA_CLASSES: ("data class", "value class", "value object"),
        AREA_SEALED: ("sealed class", "sealed interface", "exhaustive", "hierarchy"),
        AREA_SCOPE_FUNCTIONS: ("scope function", "let", "apply", "also", "run ", "with("),
        AREA_EXTENSIONS: ("extension function", "extension", "this@"),
        AREA_COROUTINES: ("coroutine", "async", "await", "flow", "concurrency", "supervisorscope", "coroutinescope"),
        AREA_DELEGATION: ("delegate", "delegation", "by lazy", "by delegate"),
        AREA_DSL: ("dsl", "dslmarker", "lambda receiver", "builder"),
        AREA_SEQUENCES: ("sequence", "lazy evaluation", "yield("),
        AREA_ERRORS: ("error", "result type", "require", "check", "runcatching", "exception", "precondition"),
        AREA_COLLECTIONS: ("collection", "groupby", "associateby", "partition", "filter", "map "),
    }
    for area in (AREA_NULL_SAFETY, AREA_IMMUTABILITY, AREA_EXPRESSION_BODIES,
                 AREA_DATA_CLASSES, AREA_SEALED, AREA_SCOPE_FUNCTIONS,
                 AREA_EXTENSIONS, AREA_COROUTINES, AREA_DELEGATION, AREA_DSL,
                 AREA_SEQUENCES, AREA_ERRORS, AREA_COLLECTIONS):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_NULL_SAFETY


def select_idiom(area: str) -> str:
    """Return the recommended idiom for a pattern area."""
    return IDIOMS.get(area, IDIOMS[AREA_NULL_SAFETY])


def detect_anti_pattern(code: str) -> List[str]:
    """Detect documented Kotlin anti-patterns in code text."""
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


@dataclass(frozen=True)
class KotlinReview:
    """A deterministic Kotlin code review."""

    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_kotlin_code(code: str) -> KotlinReview:
    """Review Kotlin code: classify the area, detect anti-patterns,
    recommend an idiom."""
    area = classify_pattern_area(code)
    return KotlinReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: KotlinReview) -> str:
    """Render the Kotlin code review report."""
    lines = ["# Kotlin Pattern Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    if review.anti_patterns:
        lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}")
    else:
        lines.append("- anti-patterns: none")
    return "\n".join(lines) + "\n"
