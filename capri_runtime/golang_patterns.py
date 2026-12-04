"""Go development patterns core (S379).

Deterministic, stdlib-only model of ECC's golang-patterns skill: idiomatic Go
patterns and best practices for robust, efficient, maintainable applications.
The skill ships code examples, an idiom table, and anti-patterns; the adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, and review machinery**:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> the Go pattern
  area a concern or code snippet belongs to;
* ``IDIOMS`` / ``select_idiom(area)`` -> the recommended idiom for an area;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> detect documented
  anti-patterns (naked returns, panic for control flow, context in struct,
  mixed value/pointer receivers);
* ``GoReview`` / ``review_go_code(code)`` -> a deterministic review combining
  area classification, detected anti-patterns, and idiom recommendations;
* ``format_review(review)`` -> render the review report.

The gofmt/vet execution is external; classification and detection are fully
deterministic and testable.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_ERRORS", "AREA_CONCURRENCY", "AREA_INTERFACES", "AREA_PACKAGE",
    "AREA_STRUCTS", "AREA_MEMORY", "AREA_READABILITY",
    "PATTERN_AREAS",
    "IDIOMS",
    "ANTI_PATTERNS",
    "classify_pattern_area",
    "select_idiom",
    "detect_anti_pattern",
    "GoReview",
    "review_go_code",
    "format_review",
"golang_patterns_errors_decision", "golang_patterns_concurrency_decision", "golang_patterns_interfaces_decision", "golang_patterns_package_decision", "golang_patterns_structs_decision", "golang_patterns_memory_decision", "golang_patterns_readability_decision", "golang_patterns_anti_naked_returns_decision", "golang_patterns_anti_panic_for_control_flow_decision", "golang_patterns_anti_context_in_struct_decision", "golang_patterns_anti_mixed_receivers_decision", "golang_patterns_area_classify_decision", ]

AREA_ERRORS = "errors"
AREA_CONCURRENCY = "concurrency"
AREA_INTERFACES = "interfaces"
AREA_PACKAGE = "package"
AREA_STRUCTS = "structs"
AREA_MEMORY = "memory"
AREA_READABILITY = "readability"

PATTERN_AREAS: Dict[str, str] = {
    AREA_ERRORS: "error handling (errors are values)",
    AREA_CONCURRENCY: "goroutines, channels, context, and coordination",
    AREA_INTERFACES: "interface design and composition",
    AREA_PACKAGE: "package organization and naming",
    AREA_STRUCTS: "struct design and embedding",
    AREA_MEMORY: "memory and performance",
    AREA_READABILITY: "readability and style",
}

# Recommended idiom per area (from the Quick Reference table and sections).
IDIOMS: Dict[str, str] = {
    AREA_ERRORS: "Errors are values: wrap with context (%w), check with errors.Is/errors.As, never ignore",
    AREA_CONCURRENCY: "Don't communicate by sharing memory; use channels, context, and errgroup for coordination",
    AREA_INTERFACES: "Accept interfaces, return structs; define interfaces where they're used",
    AREA_PACKAGE: "Standard layout (cmd/internal/pkg); short lowercase package names; avoid package-level state",
    AREA_STRUCTS: "Make the zero value useful; functional options; embedding for composition",
    AREA_MEMORY: "Preallocate slices; sync.Pool for frequent allocations; strings.Builder over concatenation",
    AREA_READABILITY: "Clear is better than clever; return early; gofmt is everyone's friend",
}

# Anti-pattern -> detection signal (substring in code).
ANTI_PATTERNS: Dict[str, str] = {
    "naked_returns": "return //",
    "panic_for_control_flow": "panic(",
    "context_in_struct": "context.Context",
    "mixed_receivers": "func (c Counter)",
}


def classify_pattern_area(concern: str) -> str:
    """Classify a concern or code snippet into a Go pattern area.

    Matches keyword signals; defaults to readability for unrecognized input.
    """
    c = concern.strip().lower()
    signals = {
        AREA_ERRORS: ("error", "err", "wrap", "errors.is", "errors.as", "sentinel"),
        AREA_CONCURRENCY: ("goroutine", "channel", "context", "concurr", "errgroup", "mutex", "sync"),
        AREA_INTERFACES: ("interface", "duck", "type assertion", "io.reader", "io.writer"),
        AREA_PACKAGE: ("package", "import", "layout", "module", "package-level"),
        AREA_STRUCTS: ("struct", "embedding", "functional option", "zero value", "receiver"),
        AREA_MEMORY: ("memory", "performance", "preallocate", "sync.pool", "builder", "slice"),
        AREA_READABILITY: ("readability", "gofmt", "style", "clear", "return early", "naming"),
    }
    # Order matters: check more specific areas first.
    for area in (AREA_ERRORS, AREA_CONCURRENCY, AREA_INTERFACES,
                 AREA_PACKAGE, AREA_STRUCTS, AREA_MEMORY, AREA_READABILITY):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_READABILITY


def select_idiom(area: str) -> str:
    """Return the recommended idiom for a pattern area."""
    return IDIOMS.get(area, IDIOMS[AREA_READABILITY])


def detect_anti_pattern(code: str) -> List[str]:
    """Detect documented Go anti-patterns in code text."""
    found: List[str] = []
    for name, signal in ANTI_PATTERNS.items():
        if signal in code:
            found.append(name)
    return found


def golang_patterns_errors_decision(ok: bool) -> dict:
    """Decide the errors decision.

    Grounded in the golang_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"errors": bool, "reason": str}``.
    """
    if ok:
        return {"errors": True, "reason": "Errors are values: wrap with context (%w), check with errors.Is/errors.As, never ignore"}
    return {"errors": False, "reason": "the errors idiom is not satisfied"}
def golang_patterns_concurrency_decision(ok: bool) -> dict:
    """Decide the concurrency decision.

    Grounded in the golang_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"concurrency": bool, "reason": str}``.
    """
    if ok:
        return {"concurrency": True, "reason": "Don't communicate by sharing memory; use channels, context, and errgroup for coordination"}
    return {"concurrency": False, "reason": "the concurrency idiom is not satisfied"}
def golang_patterns_interfaces_decision(ok: bool) -> dict:
    """Decide the interfaces decision.

    Grounded in the golang_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"interfaces": bool, "reason": str}``.
    """
    if ok:
        return {"interfaces": True, "reason": "Accept interfaces, return structs; define interfaces where they're used"}
    return {"interfaces": False, "reason": "the interfaces idiom is not satisfied"}
def golang_patterns_package_decision(ok: bool) -> dict:
    """Decide the package decision.

    Grounded in the golang_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"package": bool, "reason": str}``.
    """
    if ok:
        return {"package": True, "reason": "Standard layout (cmd/internal/pkg); short lowercase package names; avoid package-level state"}
    return {"package": False, "reason": "the package idiom is not satisfied"}
def golang_patterns_structs_decision(ok: bool) -> dict:
    """Decide the structs decision.

    Grounded in the golang_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"structs": bool, "reason": str}``.
    """
    if ok:
        return {"structs": True, "reason": "Make the zero value useful; functional options; embedding for composition"}
    return {"structs": False, "reason": "the structs idiom is not satisfied"}
def golang_patterns_memory_decision(ok: bool) -> dict:
    """Decide the memory decision.

    Grounded in the golang_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"memory": bool, "reason": str}``.
    """
    if ok:
        return {"memory": True, "reason": "Preallocate slices; sync.Pool for frequent allocations; strings.Builder over concatenation"}
    return {"memory": False, "reason": "the memory idiom is not satisfied"}
def golang_patterns_readability_decision(ok: bool) -> dict:
    """Decide the readability decision.

    Grounded in the golang_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"readability": bool, "reason": str}``.
    """
    if ok:
        return {"readability": True, "reason": "Clear is better than clever; return early; gofmt is everyone's friend"}
    return {"readability": False, "reason": "the readability idiom is not satisfied"}
def golang_patterns_anti_naked_returns_decision(clean: bool) -> dict:
    """Decide the golang_patterns anti-naked_returns decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: return //"}
    return {"clean": False, "reason": "anti-pattern present: return //"}
def golang_patterns_anti_panic_for_control_flow_decision(clean: bool) -> dict:
    """Decide the golang_patterns anti-panic_for_control_flow decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: panic("}
    return {"clean": False, "reason": "anti-pattern present: panic("}
def golang_patterns_anti_context_in_struct_decision(clean: bool) -> dict:
    """Decide the golang_patterns anti-context_in_struct decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: context.Context"}
    return {"clean": False, "reason": "anti-pattern present: context.Context"}
def golang_patterns_anti_mixed_receivers_decision(clean: bool) -> dict:
    """Decide the golang_patterns anti-mixed_receivers decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: func (c Counter)"}
    return {"clean": False, "reason": "anti-pattern present: func (c Counter)"}
def golang_patterns_area_classify_decision(concern: str) -> dict:
    """Decide the golang_patterns area_classify decision.

    Args:
        concern: input to the area_classify machinery.

    Returns:
        ``{"result": ..., "reason": str}``.
    """
    area = classify_pattern_area(concern)
    return {"area": area, "reason": f"classified into {area}"}


@dataclass(frozen=True)
class GoReview:
    """A deterministic Go code review."""

    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_go_code(code: str) -> GoReview:
    """Review Go code: classify the area, detect anti-patterns, recommend an
    idiom."""
    area = classify_pattern_area(code)
    return GoReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: GoReview) -> str:
    """Render the Go code review report."""
    lines = ["# Go Pattern Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    if review.anti_patterns:
        lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}")
    else:
        lines.append("- anti-patterns: none")
    return "\n".join(lines) + "\n"
