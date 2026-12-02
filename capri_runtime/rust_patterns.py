"""Rust development patterns core (S372).

Deterministic, stdlib-only model of ECC's rust-patterns skill: idiomatic Rust
patterns and best practices for ownership, error handling, enums, traits,
concurrency, unsafe, and crate structure. The skill ships code examples and
guidance; the adoptable deterministic core is the **classification, idiom
selection, anti-pattern detection, and review machinery**:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> the Rust pattern
  area a concern or code snippet belongs to;
* ``IDIOMS`` / ``select_idiom(area)`` -> the recommended idiom for an area;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> detect documented
  anti-patterns (unwrap in production, wildcard match, unnecessary clone, ...);
* ``RustReview`` / ``review_rust_code(code)`` -> a deterministic review
  combining the area classification, detected anti-patterns, and idiom
  recommendations;
* ``format_review(review)`` -> render the review report.

The cargo/rustc execution is external; the classification and detection are
fully deterministic and testable.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

__all__ = [
    "AREA_OWNERSHIP", "AREA_ERROR", "AREA_ENUMS", "AREA_TRAITS",
    "AREA_CONCURRENCY", "AREA_MODULE", "AREA_UNSAFE",
    "PATTERN_AREAS",
    "IDIOMS",
    "ANTI_PATTERNS",
    "classify_pattern_area",
    "select_idiom",
    "detect_anti_pattern",
    "RustReview",
    "review_rust_code",
    "format_review",
]

AREA_OWNERSHIP = "ownership"
AREA_ERROR = "error_handling"
AREA_ENUMS = "enums"
AREA_TRAITS = "traits"
AREA_CONCURRENCY = "concurrency"
AREA_MODULE = "module_system"
AREA_UNSAFE = "unsafe"

PATTERN_AREAS: Dict[str, str] = {
    AREA_OWNERSHIP: "ownership and borrowing",
    AREA_ERROR: "Result/? error propagation",
    AREA_ENUMS: "enums and exhaustive pattern matching",
    AREA_TRAITS: "traits and generics",
    AREA_CONCURRENCY: "safe concurrency (Arc/Mutex, channels, async)",
    AREA_MODULE: "module system and crate structure",
    AREA_UNSAFE: "unsafe code boundaries",
}

# Recommended idiom per area (from the Quick Reference table).
IDIOMS: Dict[str, str] = {
    AREA_OWNERSHIP: "Borrow, don't clone (use &T unless ownership is needed; Cow for flexible ownership)",
    AREA_ERROR: "? over unwrap() (propagate errors; thiserror for libraries, anyhow for apps)",
    AREA_ENUMS: "Make illegal states unrepresentable (enums + exhaustive matching, no wildcard)",
    AREA_TRAITS: "Accept generics, return concrete types (zero-cost abstraction; newtypes for type safety)",
    AREA_CONCURRENCY: "Arc<Mutex<T>> for shared state; channels for message passing; async/await",
    AREA_MODULE: "Organize by domain; minimal pub surface (pub(crate) for internal APIs)",
    AREA_UNSAFE: "Justify unsafe with documented Safety invariants; minimize unsafe",
}

# Anti-pattern -> detection signal (substring in code).
ANTI_PATTERNS: Dict[str, str] = {
    "unwrap_in_production": ".unwrap()",
    "wildcard_match": "_ =>",
    "unnecessary_clone": ".clone()",
    "string_when_str_suffices": "String)",
    "box_dyn_error_in_library": "Box<dyn std::error::Error>",
    "ignored_must_use": "let _ =",
    "blocking_in_async": "thread::sleep",
    "unsafe_without_safety": "unsafe {",
}


def classify_pattern_area(concern: str) -> str:
    """Classify a concern or code snippet into a Rust pattern area.

    Matches keyword signals; defaults to ownership for unrecognized input.
    """
    c = concern.strip().lower()
    signals = {
        AREA_UNSAFE: ("unsafe", "safety"),
        AREA_CONCURRENCY: ("arc", "mutex", "channel", "async", "thread", "spawn", "concurr"),
        AREA_ERROR: ("result", "error", "unwrap", "thiserror", "anyhow", "?"),
        AREA_ENUMS: ("enum", "match", "variant", "pattern match"),
        AREA_TRAITS: ("trait", "generic", "newtype", "bound"),
        AREA_MODULE: ("module", "crate", "pub", "visibility", "re-export"),
        AREA_OWNERSHIP: ("ownership", "borrow", "clone", "cow", "reference", "&"),
    }
    # Order matters: check more specific areas first.
    for area in (AREA_UNSAFE, AREA_CONCURRENCY, AREA_ERROR, AREA_ENUMS,
                 AREA_TRAITS, AREA_MODULE, AREA_OWNERSHIP):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_OWNERSHIP


def select_idiom(area: str) -> str:
    """Return the recommended idiom for a pattern area."""
    return IDIOMS.get(area, IDIOMS[AREA_OWNERSHIP])


def detect_anti_pattern(code: str) -> List[str]:
    """Detect documented anti-patterns in Rust code text.

    Returns a list of anti-pattern names found (empty when none). ``unsafe {``
    is only flagged when not accompanied by a ``// SAFETY`` comment.
    """
    found: List[str] = []
    for name, signal in ANTI_PATTERNS.items():
        if signal in code:
            if name == "unsafe_without_safety":
                if "// SAFETY" not in code and "# Safety" not in code:
                    found.append(name)
            else:
                found.append(name)
    return found


@dataclass(frozen=True)
class RustReview:
    """A deterministic Rust code review."""

    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_rust_code(code: str) -> RustReview:
    """Review Rust code: classify the area, detect anti-patterns, recommend an
    idiom."""
    area = classify_pattern_area(code)
    return RustReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: RustReview) -> str:
    """Render the Rust code review report."""
    lines = ["# Rust Pattern Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    if review.anti_patterns:
        lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}")
    else:
        lines.append("- anti-patterns: none")
    return "\n".join(lines) + "\n"
