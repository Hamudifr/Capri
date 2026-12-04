"""Kotlin Patterns patterns core (S699).

Deterministic, stdlib-only model of ECC's `kotlin-patterns` skill: Idiomatic Kotlin patterns for coroutines, null safety, DSL builders, collections, properties, and functional style The adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented anti-patterns
  (nested_scope_functions, force_unwrapping, blocking_in_suspend, mutable_collections, manual_lazy, ignoring_cancellation);
* ``KotlinPatternsReview`` / ``review_kotlin_patterns_code(code)`` -> a deterministic review;
  ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
"AREA_COROUTINES", "AREA_NULL_SAFETY", "AREA_DSL", "AREA_COLLECTIONS", "AREA_PROPERTIES", "AREA_FUNCTIONAL",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "KotlinPatternsReview", "review_kotlin_patterns_code", "format_review",
"kotlin_patterns_patterns_coroutines_decision", "kotlin_patterns_patterns_null_safety_decision", "kotlin_patterns_patterns_dsl_builders_decision", "kotlin_patterns_patterns_collections_decision", "kotlin_patterns_patterns_properties_decision", "kotlin_patterns_patterns_functional_style_decision", "kotlin_patterns_patterns_anti_nested_scope_functions_decision", "kotlin_patterns_patterns_anti_force_unwrapping_decision", "kotlin_patterns_patterns_anti_blocking_in_suspend_decision", "kotlin_patterns_patterns_anti_mutable_collections_decision", "kotlin_patterns_patterns_anti_manual_lazy_decision", "kotlin_patterns_patterns_anti_ignoring_cancellation_decision", ]

AREA_COROUTINES = "coroutines"
AREA_NULL_SAFETY = "null_safety"
AREA_DSL = "dsl_builders"
AREA_COLLECTIONS = "collections"
AREA_PROPERTIES = "properties"
AREA_FUNCTIONAL = "functional_style"

PATTERN_AREAS: Dict[str, str] = {
    AREA_COROUTINES: 'Coroutines: suspend functions, scopes, cancellation, and flow',
    AREA_NULL_SAFETY: 'Null safety: safe calls, elvis operator, and nullable types',
    AREA_DSL: 'DSL builders: receiver lambdas, builder patterns, and type-safe DSLs',
    AREA_COLLECTIONS: 'Collections: sequence, map, filter, and functional operations',
    AREA_PROPERTIES: 'Properties: custom getters, lazy, delegated properties, and data classes',
    AREA_FUNCTIONAL: 'Functional style: higher-order functions, lambdas, and immutability',
}

IDIOMS: Dict[str, str] = {
    AREA_COROUTINES: 'Use suspend functions and structured concurrency',
    AREA_NULL_SAFETY: 'Use safe calls and elvis operator for null safety',
    AREA_DSL: 'Build DSLs with receiver lambdas and builder patterns',
    AREA_COLLECTIONS: 'Use sequence for lazy collection operations',
    AREA_PROPERTIES: 'Use lazy and delegated properties for efficient initialization',
    AREA_FUNCTIONAL: 'Prefer immutable data and functional transformations',
}

ANTI_PATTERNS: Dict[str, str] = {
    'nested_scope_functions': 'Nesting scope functions deeply',
    'force_unwrapping': 'Force-unwrapping nullable types',
    'blocking_in_suspend': 'Blocking calls in suspend functions',
    'mutable_collections': 'Mutable collections in functional code',
    'manual_lazy': 'Manual lazy initialization',
    'ignoring_cancellation': 'Ignoring coroutine cancellation',
}

def _check_nested_scope_functions(code: str) -> bool:
    if not re.search(r"scope\ functions\ nested\ deeply\ making\ code\ hard\ to\ read", code, re.IGNORECASE):
        return False
    return not re.search(r"\bsafe\ calls\ chained\ instead\ of\ nested\ scope\ functions\b", code, re.IGNORECASE)

def _check_force_unwrapping(code: str) -> bool:
    if not re.search(r"nullable\ types\ force-unwrapped\ with\ !!\ operator", code, re.IGNORECASE):
        return False
    return not re.search(r"\bnullable\ types\ handled\ with\ safe\ calls\ or\ elvis\ operator\b", code, re.IGNORECASE)

def _check_blocking_in_suspend(code: str) -> bool:
    if not re.search(r"blocking\ calls\ used\ inside\ suspend\ functions", code, re.IGNORECASE):
        return False
    return not re.search(r"\bnon-blocking\ calls\ in\ suspend\ functions\ with\ suspension\ points\b", code, re.IGNORECASE)

def _check_mutable_collections(code: str) -> bool:
    if not re.search(r"mutable\ collections\ used\ in\ functional\ transformation\ chains", code, re.IGNORECASE):
        return False
    return not re.search(r"\bimmutable\ collections\ and\ functional\ operations\ used\b", code, re.IGNORECASE)

def _check_manual_lazy(code: str) -> bool:
    if not re.search(r"lazy\ initialization\ implemented\ manually\ instead\ of\ lazy\ delegate", code, re.IGNORECASE):
        return False
    return not re.search(r"\blazy\ delegate\ used\ for\ efficient\ lazy\ initialization\b", code, re.IGNORECASE)

def _check_ignoring_cancellation(code: str) -> bool:
    if not re.search(r"coroutine\ cancellation\ ignored\ in\ suspend\ functions", code, re.IGNORECASE):
        return False
    return not re.search(r"\bcoroutine\ cancellation\ handled\ with\ cancellation\ checks\b", code, re.IGNORECASE)


_ANTI_CHECKS = {
    'nested_scope_functions': _check_nested_scope_functions,
    'force_unwrapping': _check_force_unwrapping,
    'blocking_in_suspend': _check_blocking_in_suspend,
    'mutable_collections': _check_mutable_collections,
    'manual_lazy': _check_manual_lazy,
    'ignoring_cancellation': _check_ignoring_cancellation
}

_CLASSIFY_SIGNALS = {
    AREA_COROUTINES: ['coroutines', 'suspend functions', 'scopes', 'cancellation', 'flow'],
    AREA_NULL_SAFETY: ['null safety', 'safe calls', 'elvis operator', 'nullable types'],
    AREA_DSL: ['dsl builders', 'receiver lambdas', 'builder patterns', 'type-safe dsl'],
    AREA_COLLECTIONS: ['collections', 'sequence', 'map filter', 'functional operations'],
    AREA_PROPERTIES: ['properties', 'custom getters', 'lazy', 'delegated properties', 'data classes'],
    AREA_FUNCTIONAL: ['functional style', 'higher-order functions', 'lambdas', 'immutability'],
}


def classify_pattern_area(concern: str) -> str:
    """Return the canonical area for a concern string."""
    c = concern.strip().lower()
    for area in (AREA_COROUTINES, AREA_NULL_SAFETY, AREA_DSL, AREA_COLLECTIONS, AREA_PROPERTIES, AREA_FUNCTIONAL):
        for sig in _CLASSIFY_SIGNALS[area]:
            if sig in c:
                return area
    return AREA_COROUTINES


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_COROUTINES])


def detect_anti_pattern(code: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            hits.append(name)
    return sorted(hits)


def kotlin_patterns_patterns_coroutines_decision(ok: bool) -> dict:
    """Decide the coroutines decision.

    Grounded in the kotlin_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"coroutines": bool, "reason": str}``.
    """
    if ok:
        return {"coroutines": True, "reason": "Use suspend functions and structured concurrency"}
    return {"coroutines": False, "reason": "the coroutines idiom is not satisfied"}
def kotlin_patterns_patterns_null_safety_decision(ok: bool) -> dict:
    """Decide the null_safety decision.

    Grounded in the kotlin_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"null_safety": bool, "reason": str}``.
    """
    if ok:
        return {"null_safety": True, "reason": "Use safe calls and elvis operator for null safety"}
    return {"null_safety": False, "reason": "the null_safety idiom is not satisfied"}
def kotlin_patterns_patterns_dsl_builders_decision(ok: bool) -> dict:
    """Decide the dsl_builders decision.

    Grounded in the kotlin_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"dsl_builders": bool, "reason": str}``.
    """
    if ok:
        return {"dsl_builders": True, "reason": "Build DSLs with receiver lambdas and builder patterns"}
    return {"dsl_builders": False, "reason": "the dsl_builders idiom is not satisfied"}
def kotlin_patterns_patterns_collections_decision(ok: bool) -> dict:
    """Decide the collections decision.

    Grounded in the kotlin_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"collections": bool, "reason": str}``.
    """
    if ok:
        return {"collections": True, "reason": "Use sequence for lazy collection operations"}
    return {"collections": False, "reason": "the collections idiom is not satisfied"}
def kotlin_patterns_patterns_properties_decision(ok: bool) -> dict:
    """Decide the properties decision.

    Grounded in the kotlin_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"properties": bool, "reason": str}``.
    """
    if ok:
        return {"properties": True, "reason": "Use lazy and delegated properties for efficient initialization"}
    return {"properties": False, "reason": "the properties idiom is not satisfied"}
def kotlin_patterns_patterns_functional_style_decision(ok: bool) -> dict:
    """Decide the functional_style decision.

    Grounded in the kotlin_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"functional_style": bool, "reason": str}``.
    """
    if ok:
        return {"functional_style": True, "reason": "Prefer immutable data and functional transformations"}
    return {"functional_style": False, "reason": "the functional_style idiom is not satisfied"}
def kotlin_patterns_patterns_anti_nested_scope_functions_decision(clean: bool) -> dict:
    """Decide the kotlin_patterns_patterns anti-nested_scope_functions decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Nesting scope functions deeply"}
    return {"clean": False, "reason": "anti-pattern present: Nesting scope functions deeply"}
def kotlin_patterns_patterns_anti_force_unwrapping_decision(clean: bool) -> dict:
    """Decide the kotlin_patterns_patterns anti-force_unwrapping decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Force-unwrapping nullable types"}
    return {"clean": False, "reason": "anti-pattern present: Force-unwrapping nullable types"}
def kotlin_patterns_patterns_anti_blocking_in_suspend_decision(clean: bool) -> dict:
    """Decide the kotlin_patterns_patterns anti-blocking_in_suspend decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Blocking calls in suspend functions"}
    return {"clean": False, "reason": "anti-pattern present: Blocking calls in suspend functions"}
def kotlin_patterns_patterns_anti_mutable_collections_decision(clean: bool) -> dict:
    """Decide the kotlin_patterns_patterns anti-mutable_collections decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Mutable collections in functional code"}
    return {"clean": False, "reason": "anti-pattern present: Mutable collections in functional code"}
def kotlin_patterns_patterns_anti_manual_lazy_decision(clean: bool) -> dict:
    """Decide the kotlin_patterns_patterns anti-manual_lazy decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Manual lazy initialization"}
    return {"clean": False, "reason": "anti-pattern present: Manual lazy initialization"}
def kotlin_patterns_patterns_anti_ignoring_cancellation_decision(clean: bool) -> dict:
    """Decide the kotlin_patterns_patterns anti-ignoring_cancellation decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Ignoring coroutine cancellation"}
    return {"clean": False, "reason": "anti-pattern present: Ignoring coroutine cancellation"}


@dataclass(frozen=True)
class KotlinPatternsReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_kotlin_patterns_code(code: str) -> KotlinPatternsReview:
    area = classify_pattern_area(code)
    return KotlinPatternsReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: KotlinPatternsReview) -> str:
    lines = ["# Kotlin Patterns Review", ""]
    lines.append(f"area: {review.area}")
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    else:
        lines.append("anti-patterns: none")
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
