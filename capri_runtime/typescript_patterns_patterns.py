"""TypeScript Patterns patterns core (S747).

Deterministic, stdlib-only model of ECC's `typescript-patterns` skill: TypeScript patterns for strict mode, unknown narrowing, type design, async concurrency, error handling, and type-level testing The adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented anti-patterns
  (any_speed, lying_cast, unbounded_concurrency, silent_catch, god_type, all_optional);
* ``TypeScriptPatternsReview`` / ``review_typescript_patterns_code(code)`` -> a deterministic review;
  ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
"AREA_STRICT", "AREA_NARROWING", "AREA_TYPES", "AREA_ASYNC", "AREA_ERRORS", "AREA_PERFORMANCE",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "TypeScriptPatternsReview", "review_typescript_patterns_code", "format_review",
]

AREA_STRICT = "strict_mode"
AREA_NARROWING = "narrowing_safety"
AREA_TYPES = "type_design"
AREA_ASYNC = "async_patterns"
AREA_ERRORS = "error_handling"
AREA_PERFORMANCE = "type_performance"

PATTERN_AREAS: Dict[str, str] = {
    AREA_STRICT: 'Strict mode: the strict compiler baseline with no implicit any and strict null checks',
    AREA_NARROWING: 'Narrowing safety: unknown narrowing, type predicates, and boundary validation',
    AREA_TYPES: 'Type design: interfaces, discriminated unions, brands, and generics',
    AREA_ASYNC: 'Async patterns: Promise.allSettled, unbounded concurrency, and cancellation',
    AREA_ERRORS: 'Error handling: Result types, error context, and boundary failure',
    AREA_PERFORMANCE: 'Type performance: memoization, object renaming, and type-level testing',
}

IDIOMS: Dict[str, str] = {
    AREA_STRICT: 'Keep strict mode as the baseline and treat any as a bug not a tool',
    AREA_NARROWING: 'Validate at the boundary and narrow with unknown plus type predicates',
    AREA_TYPES: 'Design types with discriminated unions and generics that model caller dependencies',
    AREA_ASYNC: 'Fan out with Promise.allSettled and bound concurrency with limits',
    AREA_ERRORS: 'Fail at the boundary and preserve error context with Result types',
    AREA_PERFORMANCE: 'Memoize idempotent work and assert types at the type level',
}

ANTI_PATTERNS: Dict[str, str] = {
    'any_speed': 'any used as a speed hack',
    'lying_cast': 'Cast that bypasses a real check',
    'unbounded_concurrency': 'Unbounded async concurrency',
    'silent_catch': 'Silent error catch',
    'god_type': 'Giant god type for unrelated shapes',
    'all_optional': 'All-optional option object',
}

def _check_any_speed(code: str) -> bool:
    if not re.search(r"any used as a speed hack to silence the compiler", code, re.IGNORECASE):
        return False
    return not re.search(r"unknown with narrowing used instead of any", code, re.IGNORECASE)

def _check_lying_cast(code: str) -> bool:
    if not re.search(r"cast that bypasses a validation check that was never performed", code, re.IGNORECASE):
        return False
    return not re.search(r"validate before casting and keep the cast inside the validating module", code, re.IGNORECASE)

def _check_unbounded_concurrency(code: str) -> bool:
    if not re.search(r"async fan-out with no concurrency bound", code, re.IGNORECASE):
        return False
    return not re.search(r"async fan-out bounded by a concurrency limit", code, re.IGNORECASE)

def _check_silent_catch(code: str) -> bool:
    if not re.search(r"catch block that silently swallows the error", code, re.IGNORECASE):
        return False
    return not re.search(r"catch block that handles or rethrows the error", code, re.IGNORECASE)

def _check_god_type(code: str) -> bool:
    if not re.search(r"single interface modeling several unrelated shapes", code, re.IGNORECASE):
        return False
    return not re.search(r"discriminated union or several interfaces for the unrelated shapes", code, re.IGNORECASE)

def _check_all_optional(code: str) -> bool:
    if not re.search(r"option object where every field is optional", code, re.IGNORECASE):
        return False
    return not re.search(r"option object with required fields the function depends on", code, re.IGNORECASE)


_ANTI_CHECKS = {
    'any_speed': _check_any_speed,
    'lying_cast': _check_lying_cast,
    'unbounded_concurrency': _check_unbounded_concurrency,
    'silent_catch': _check_silent_catch,
    'god_type': _check_god_type,
    'all_optional': _check_all_optional
}

_CLASSIFY_SIGNALS = {
    AREA_STRICT: ['strict mode', 'strict compiler', 'implicit any'],
    AREA_NARROWING: ['narrowing safety', 'unknown narrowing', 'boundary validation'],
    AREA_TYPES: ['type design', 'discriminated unions', 'generics'],
    AREA_ASYNC: ['async patterns', 'promise.allsettled', 'concurrency'],
    AREA_ERRORS: ['error handling', 'result types', 'error context'],
    AREA_PERFORMANCE: ['type performance', 'memoization', 'type-level testing'],
}


def classify_pattern_area(concern: str) -> str:
    """Return the canonical area for a concern string."""
    c = concern.strip().lower()
    for area in (AREA_STRICT, AREA_NARROWING, AREA_TYPES, AREA_ASYNC, AREA_ERRORS, AREA_PERFORMANCE):
        for sig in _CLASSIFY_SIGNALS[area]:
            if sig in c:
                return area
    return AREA_STRICT


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_STRICT])


def detect_anti_pattern(code: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            hits.append(name)
    return sorted(hits)


@dataclass(frozen=True)
class TypeScriptPatternsReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_typescript_patterns_code(code: str) -> TypeScriptPatternsReview:
    area = classify_pattern_area(code)
    return TypeScriptPatternsReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: TypeScriptPatternsReview) -> str:
    lines = ["# TypeScript Patterns Review", ""]
    lines.append(f"area: {review.area}")
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    else:
        lines.append("anti-patterns: none")
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
