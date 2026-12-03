"""Rust Patterns patterns core (S734).

Deterministic, stdlib-only model of ECC's `rust-patterns` skill: Idiomatic Rust patterns for ownership and borrowing, error handling, enums, traits and generics, safe concurrency, and minimal public surfaces The adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented anti-patterns
  (unnecessary_clone, unwrap_in_production, panic_errors, non_exhaustive_match, shared_mutex_abuse, leaky_pub_surface);
* ``RustPatternsReview`` / ``review_rust_patterns_code(code)`` -> a deterministic review;
  ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
"AREA_OWNERSHIP", "AREA_ERRORS", "AREA_ENUMS", "AREA_TRAITS", "AREA_CONCURRENCY", "AREA_API",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "RustPatternsReview", "review_rust_patterns_code", "format_review",
]

AREA_OWNERSHIP = "ownership_borrowing"
AREA_ERRORS = "error_handling"
AREA_ENUMS = "enums_patterns"
AREA_TRAITS = "traits_generics"
AREA_CONCURRENCY = "safe_concurrency"
AREA_API = "pub_surface"

PATTERN_AREAS: Dict[str, str] = {
    AREA_OWNERSHIP: 'Ownership and borrowing: references when possible, ownership when needed, and Cow for flexibility',
    AREA_ERRORS: 'Error handling: Result with question marks, thiserror for libraries, and anyhow for applications',
    AREA_ENUMS: 'Enums and patterns: exhaustive matching to make illegal states unrepresentable',
    AREA_TRAITS: 'Traits and generics: zero-cost abstraction and trait design',
    AREA_CONCURRENCY: 'Safe concurrency: Arc, Mutex, channels, and async/await',
    AREA_API: 'Pub surface: minimal public API organized by domain',
}

IDIOMS: Dict[str, str] = {
    AREA_OWNERSHIP: 'Pass references when possible and take ownership only when needed',
    AREA_ERRORS: 'Propagate errors with Result and question marks and never unwrap in production',
    AREA_ENUMS: 'Use enums and exhaustive matching to make illegal states unrepresentable',
    AREA_TRAITS: 'Design traits for zero-cost abstraction and use generics where they fit',
    AREA_CONCURRENCY: 'Share with Arc and Mutex pass messages through channels and use async await',
    AREA_API: 'Keep the pub surface minimal and organized by domain',
}

ANTI_PATTERNS: Dict[str, str] = {
    'unnecessary_clone': 'Unnecessary cloning to appease the borrow checker',
    'unwrap_in_production': 'unwrap() in production code',
    'panic_errors': 'Panics instead of Result',
    'non_exhaustive_match': 'Non-exhaustive pattern matching',
    'shared_mutex_abuse': 'Shared mutable state without Arc',
    'leaky_pub_surface': 'Over-exposed public API',
}

def _check_unnecessary_clone(code: str) -> bool:
    if not re.search(r"unnecessary\ cloning\ used\ to\ appease\ the\ borrow\ checker", code, re.IGNORECASE):
        return False
    return not re.search(r"\breferences\ used\ instead\ of\ unnecessary\ cloning\b", code, re.IGNORECASE)

def _check_unwrap_in_production(code: str) -> bool:
    if not re.search(r"unwrap\ called\ in\ production\ code\ paths", code, re.IGNORECASE):
        return False
    return not re.search(r"\berrors\ propagated\ with\ question\ marks\ instead\ of\ unwrap\b", code, re.IGNORECASE)

def _check_panic_errors(code: str) -> bool:
    if not re.search(r"panics\ used\ instead\ of\ result\ based\ error\ handling", code, re.IGNORECASE):
        return False
    return not re.search(r"\bresult\ based\ error\ handling\ used\ instead\ of\ panics\b", code, re.IGNORECASE)

def _check_non_exhaustive_match(code: str) -> bool:
    if not re.search(r"non\ exhaustive\ pattern\ matching\ leaving\ variants\ unhandled", code, re.IGNORECASE):
        return False
    return not re.search(r"\bexhaustive\ pattern\ matching\ covering\ all\ variants\b", code, re.IGNORECASE)

def _check_shared_mutex_abuse(code: str) -> bool:
    if not re.search(r"shared\ mutable\ state\ used\ without\ arc\ or\ mutex\ protection", code, re.IGNORECASE):
        return False
    return not re.search(r"\bshared\ state\ protected\ with\ arc\ and\ mutex\b", code, re.IGNORECASE)

def _check_leaky_pub_surface(code: str) -> bool:
    if not re.search(r"public\ api\ exposed\ beyond\ the\ minimal\ domain\ surface", code, re.IGNORECASE):
        return False
    return not re.search(r"\bpublic\ api\ kept\ minimal\ and\ organized\ by\ domain\b", code, re.IGNORECASE)


_ANTI_CHECKS = {
    'unnecessary_clone': _check_unnecessary_clone,
    'unwrap_in_production': _check_unwrap_in_production,
    'panic_errors': _check_panic_errors,
    'non_exhaustive_match': _check_non_exhaustive_match,
    'shared_mutex_abuse': _check_shared_mutex_abuse,
    'leaky_pub_surface': _check_leaky_pub_surface
}

_CLASSIFY_SIGNALS = {
    AREA_OWNERSHIP: ['ownership and borrowing', 'borrow checker', 'ownership borrowing'],
    AREA_ERRORS: ['error handling', 'thiserror anyhow', 'result propagation'],
    AREA_ENUMS: ['enums patterns', 'exhaustive matching', 'illegal states'],
    AREA_TRAITS: ['traits generics', 'zero cost abstraction', 'trait design'],
    AREA_CONCURRENCY: ['safe concurrency', 'arc and mutex', 'async await'],
    AREA_API: ['pub surface', 'minimal pub', 'crate layout'],
}


def classify_pattern_area(concern: str) -> str:
    """Return the canonical area for a concern string."""
    c = concern.strip().lower()
    for area in (AREA_OWNERSHIP, AREA_ERRORS, AREA_ENUMS, AREA_TRAITS, AREA_CONCURRENCY, AREA_API):
        for sig in _CLASSIFY_SIGNALS[area]:
            if sig in c:
                return area
    return AREA_OWNERSHIP


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_OWNERSHIP])


def detect_anti_pattern(code: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            hits.append(name)
    return sorted(hits)


@dataclass(frozen=True)
class RustPatternsReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_rust_patterns_code(code: str) -> RustPatternsReview:
    area = classify_pattern_area(code)
    return RustPatternsReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: RustPatternsReview) -> str:
    lines = ["# Rust Patterns Review", ""]
    lines.append(f"area: {review.area}")
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    else:
        lines.append("anti-patterns: none")
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
