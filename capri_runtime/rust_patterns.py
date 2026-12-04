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
"rust_patterns_ownership_decision", "rust_patterns_error_handling_decision", "rust_patterns_enums_decision", "rust_patterns_traits_decision", "rust_patterns_concurrency_decision", "rust_patterns_module_system_decision", "rust_patterns_unsafe_decision", "rust_patterns_anti_unwrap_in_production_decision", "rust_patterns_anti_wildcard_match_decision", "rust_patterns_anti_unnecessary_clone_decision", "rust_patterns_anti_string_when_str_suffices_decision", "rust_patterns_anti_box_dyn_error_in_library_decision", "rust_patterns_anti_ignored_must_use_decision", "rust_patterns_anti_blocking_in_async_decision", "rust_patterns_anti_unsafe_without_safety_decision", ]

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


def rust_patterns_ownership_decision(ok: bool) -> dict:
    """Decide the ownership decision.

    Grounded in the rust_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"ownership": bool, "reason": str}``.
    """
    if ok:
        return {"ownership": True, "reason": "Borrow, don't clone (use &T unless ownership is needed; Cow for flexible ownership)"}
    return {"ownership": False, "reason": "the ownership idiom is not satisfied"}
def rust_patterns_error_handling_decision(ok: bool) -> dict:
    """Decide the error_handling decision.

    Grounded in the rust_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"error_handling": bool, "reason": str}``.
    """
    if ok:
        return {"error_handling": True, "reason": "? over unwrap() (propagate errors; thiserror for libraries, anyhow for apps)"}
    return {"error_handling": False, "reason": "the error_handling idiom is not satisfied"}
def rust_patterns_enums_decision(ok: bool) -> dict:
    """Decide the enums decision.

    Grounded in the rust_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"enums": bool, "reason": str}``.
    """
    if ok:
        return {"enums": True, "reason": "Make illegal states unrepresentable (enums + exhaustive matching, no wildcard)"}
    return {"enums": False, "reason": "the enums idiom is not satisfied"}
def rust_patterns_traits_decision(ok: bool) -> dict:
    """Decide the traits decision.

    Grounded in the rust_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"traits": bool, "reason": str}``.
    """
    if ok:
        return {"traits": True, "reason": "Accept generics, return concrete types (zero-cost abstraction; newtypes for type safety)"}
    return {"traits": False, "reason": "the traits idiom is not satisfied"}
def rust_patterns_concurrency_decision(ok: bool) -> dict:
    """Decide the concurrency decision.

    Grounded in the rust_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"concurrency": bool, "reason": str}``.
    """
    if ok:
        return {"concurrency": True, "reason": "Arc<Mutex<T>> for shared state; channels for message passing; async/await"}
    return {"concurrency": False, "reason": "the concurrency idiom is not satisfied"}
def rust_patterns_module_system_decision(ok: bool) -> dict:
    """Decide the module_system decision.

    Grounded in the rust_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"module_system": bool, "reason": str}``.
    """
    if ok:
        return {"module_system": True, "reason": "Organize by domain; minimal pub surface (pub(crate) for internal APIs)"}
    return {"module_system": False, "reason": "the module_system idiom is not satisfied"}
def rust_patterns_unsafe_decision(ok: bool) -> dict:
    """Decide the unsafe decision.

    Grounded in the rust_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"unsafe": bool, "reason": str}``.
    """
    if ok:
        return {"unsafe": True, "reason": "Justify unsafe with documented Safety invariants; minimize unsafe"}
    return {"unsafe": False, "reason": "the unsafe idiom is not satisfied"}
def rust_patterns_anti_unwrap_in_production_decision(clean: bool) -> dict:
    """Decide the rust_patterns anti-unwrap_in_production decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: .unwrap()"}
    return {"clean": False, "reason": "anti-pattern present: .unwrap()"}
def rust_patterns_anti_wildcard_match_decision(clean: bool) -> dict:
    """Decide the rust_patterns anti-wildcard_match decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: _ =>"}
    return {"clean": False, "reason": "anti-pattern present: _ =>"}
def rust_patterns_anti_unnecessary_clone_decision(clean: bool) -> dict:
    """Decide the rust_patterns anti-unnecessary_clone decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: .clone()"}
    return {"clean": False, "reason": "anti-pattern present: .clone()"}
def rust_patterns_anti_string_when_str_suffices_decision(clean: bool) -> dict:
    """Decide the rust_patterns anti-string_when_str_suffices decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: String)"}
    return {"clean": False, "reason": "anti-pattern present: String)"}
def rust_patterns_anti_box_dyn_error_in_library_decision(clean: bool) -> dict:
    """Decide the rust_patterns anti-box_dyn_error_in_library decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Box<dyn std::error::Error>"}
    return {"clean": False, "reason": "anti-pattern present: Box<dyn std::error::Error>"}
def rust_patterns_anti_ignored_must_use_decision(clean: bool) -> dict:
    """Decide the rust_patterns anti-ignored_must_use decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: let _ ="}
    return {"clean": False, "reason": "anti-pattern present: let _ ="}
def rust_patterns_anti_blocking_in_async_decision(clean: bool) -> dict:
    """Decide the rust_patterns anti-blocking_in_async decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: thread::sleep"}
    return {"clean": False, "reason": "anti-pattern present: thread::sleep"}
def rust_patterns_anti_unsafe_without_safety_decision(clean: bool) -> dict:
    """Decide the rust_patterns anti-unsafe_without_safety decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: unsafe {"}
    return {"clean": False, "reason": "anti-pattern present: unsafe {"}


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
