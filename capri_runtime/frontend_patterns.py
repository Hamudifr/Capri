"""Frontend development patterns core (S392).

Deterministic, stdlib-only model of ECC's `frontend-patterns` skill:
component composition, custom hooks, state management, performance
optimization, forms, error boundaries, animation, and accessibility for
React / Next.js frontends. The skill ships code examples and prose; the
adoptable deterministic core is the **classification, idiom selection,
anti-pattern detection, and review machinery**:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> the frontend
  pattern area a concern or code snippet belongs to;
* ``IDIOMS`` / ``select_idiom(area)`` -> the recommended technique for an
  area;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> detect documented
  anti-patterns (derived state in useEffect, inline refetch function,
  unjustified memoization, index keys, missing error boundary, in-place
  array sort, uncontrolled form input);
* ``FrontendReview`` / ``review_frontend_code(code)`` -> a deterministic
  review combining area classification, detected anti-patterns, and idiom
  recommendations;
* ``format_review(review)`` -> render the review report.

The frontend build is external; classification and detection are fully
deterministic and testable.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_COMPONENTS", "AREA_HOOKS", "AREA_STATE", "AREA_PERFORMANCE",
    "AREA_FORMS", "AREA_ERROR", "AREA_ANIMATION", "AREA_A11Y",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "FrontendReview", "review_frontend_code", "format_review",
"frontend_patterns_component_patterns_decision", "frontend_patterns_custom_hooks_decision", "frontend_patterns_state_management_decision", "frontend_patterns_performance_decision", "frontend_patterns_forms_decision", "frontend_patterns_error_boundary_decision", "frontend_patterns_animation_decision", "frontend_patterns_accessibility_decision", "frontend_patterns_anti_derived_state_in_effect_decision", "frontend_patterns_anti_inline_refetch_decision", "frontend_patterns_anti_unjustified_memo_decision", "frontend_patterns_anti_index_key_decision", "frontend_patterns_anti_in_place_sort_decision", "frontend_patterns_anti_uncontrolled_input_decision", ]

AREA_COMPONENTS = "component_patterns"
AREA_HOOKS = "custom_hooks"
AREA_STATE = "state_management"
AREA_PERFORMANCE = "performance"
AREA_FORMS = "forms"
AREA_ERROR = "error_boundary"
AREA_ANIMATION = "animation"
AREA_A11Y = "accessibility"

PATTERN_AREAS: Dict[str, str] = {
    AREA_COMPONENTS: "composition over inheritance, compound components, render props",
    AREA_HOOKS: "custom hooks: state, async data, debounce, referentially-stable refetch",
    AREA_STATE: "useState/useReducer, Context + reducer, Zustand",
    AREA_PERFORMANCE: "memoization, code splitting, lazy loading, virtualization",
    AREA_FORMS: "controlled inputs, validation, Zod schemas",
    AREA_ERROR: "error boundary with getDerivedStateFromError + componentDidCatch",
    AREA_ANIMATION: "Framer Motion animations, AnimatePresence",
    AREA_A11Y: "keyboard navigation, focus management, ARIA roles",
}

# Recommended technique per area.
IDIOMS: Dict[str, str] = {
    AREA_COMPONENTS: "Compose with children, compound components, or render props instead of inheritance",
    AREA_HOOKS: "Keep custom hooks referentially stable; keep the latest fetcher/options in refs to avoid refetch loops",
    AREA_STATE: "Use useState for local state, useReducer for complex state, Context + reducer for shared state",
    AREA_PERFORMANCE: "Memoize only when profiled, split code with lazy + Suspense, virtualize long lists",
    AREA_FORMS: "Use controlled inputs with validation; prefer Zod schemas for form validation",
    AREA_ERROR: "Wrap components in an error boundary with getDerivedStateFromError and componentDidCatch",
    AREA_ANIMATION: "Use Framer Motion with AnimatePresence for enter/exit animations",
    AREA_A11Y: "Implement keyboard navigation, manage focus, and use semantic ARIA roles",
}

# Anti-pattern -> detection predicate over code text.
def _derived_state_in_effect(code: str) -> bool:
    return "useEffect" in code and bool(re.search(r"set[A-Z]\w*\s*\(", code))


def _inline_refetch(code: str) -> bool:
    # inline fetcher/options not kept in refs -> refetch re-runs each render
    if "useQuery" in code:
        return True
    return "useEffect" in code and "useRef" not in code and "fetch(" in code


def _unjustified_memo(code: str) -> bool:
    return "useMemo" in code or "useCallback" in code or "React.memo" in code


def _index_key(code: str) -> bool:
    return bool(re.search(r"\bkey\s*=\s*\{?\s*(index|i|idx)\b", code))


def _in_place_sort(code: str) -> bool:
    return bool(re.search(r"\.sort\s*\(", code)) and "[..." not in code and "slice" not in code


def _uncontrolled_input(code: str) -> bool:
    return bool(re.search(r"<input[^>]*\s(?:placeholder|type)\s*=", code)) and "value" not in code and "onChange" not in code


ANTI_PATTERNS: Dict[str, str] = {
    "derived_state_in_effect": "derived state computed in useEffect instead of during render",
    "inline_refetch": "inline fetcher/options not kept in refs, causing refetch to re-run each render",
    "unjustified_memo": "memoization without a profiled justification",
    "index_key": "list key set to an index instead of a stable id",
    "in_place_sort": "Array.prototype.sort mutating the source array in place",
    "uncontrolled_input": "uncontrolled form input without value/onChange",
}
_ANTI_CHECKS = {
    "derived_state_in_effect": _derived_state_in_effect,
    "inline_refetch": _inline_refetch,
    "unjustified_memo": _unjustified_memo,
    "index_key": _index_key,
    "in_place_sort": _in_place_sort,
    "uncontrolled_input": _uncontrolled_input,
}


def classify_pattern_area(concern: str) -> str:
    """Classify a concern or code snippet into a frontend pattern area.

    Matches keyword signals; defaults to component_patterns for
    unrecognized input.
    """
    c = concern.strip().lower()
    signals = {
        AREA_COMPONENTS: ("composition", "compound component", "render prop", "children", "card", "props", "component pattern"),
        AREA_HOOKS: ("custom hook", "usetoggle", "usequery", "usedebounce", "hook pattern", "refetch"),
        AREA_STATE: ("state management", "usestate", "usereducer", "context", "zustand", "reducer", "provider"),
        AREA_PERFORMANCE: ("performance", "memoization", "usememo", "usecallback", "react.memo", "code splitting", "lazy", "virtualization", "virtualizer"),
        AREA_FORMS: ("form", "controlled input", "validation", "zod", "form validation", "form handling"),
        AREA_ERROR: ("error boundary", "errorboundary", "getderivedstatefromerror", "componentdidcatch", "fallback"),
        AREA_ANIMATION: ("animation", "framer motion", "animatepresence", "motion", "transition"),
        AREA_A11Y: ("accessibility", "a11y", "keyboard navigation", "focus management", "aria", "role", "combobox"),
    }
    for area in (AREA_COMPONENTS, AREA_HOOKS, AREA_STATE, AREA_PERFORMANCE,
                 AREA_FORMS, AREA_ERROR, AREA_ANIMATION, AREA_A11Y):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_COMPONENTS


def select_idiom(area: str) -> str:
    """Return the recommended technique for a pattern area."""
    return IDIOMS.get(area, IDIOMS[AREA_COMPONENTS])


def detect_anti_pattern(code: str) -> List[str]:
    """Detect documented frontend anti-patterns in code text."""
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


def frontend_patterns_component_patterns_decision(ok: bool) -> dict:
    """Decide the component_patterns decision.

    Grounded in the frontend_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"component_patterns": bool, "reason": str}``.
    """
    if ok:
        return {"component_patterns": True, "reason": "Compose with children, compound components, or render props instead of inheritance"}
    return {"component_patterns": False, "reason": "the component_patterns idiom is not satisfied"}
def frontend_patterns_custom_hooks_decision(ok: bool) -> dict:
    """Decide the custom_hooks decision.

    Grounded in the frontend_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"custom_hooks": bool, "reason": str}``.
    """
    if ok:
        return {"custom_hooks": True, "reason": "Keep custom hooks referentially stable; keep the latest fetcher/options in refs to avoid refetch loops"}
    return {"custom_hooks": False, "reason": "the custom_hooks idiom is not satisfied"}
def frontend_patterns_state_management_decision(ok: bool) -> dict:
    """Decide the state_management decision.

    Grounded in the frontend_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"state_management": bool, "reason": str}``.
    """
    if ok:
        return {"state_management": True, "reason": "Use useState for local state, useReducer for complex state, Context + reducer for shared state"}
    return {"state_management": False, "reason": "the state_management idiom is not satisfied"}
def frontend_patterns_performance_decision(ok: bool) -> dict:
    """Decide the performance decision.

    Grounded in the frontend_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"performance": bool, "reason": str}``.
    """
    if ok:
        return {"performance": True, "reason": "Memoize only when profiled, split code with lazy + Suspense, virtualize long lists"}
    return {"performance": False, "reason": "the performance idiom is not satisfied"}
def frontend_patterns_forms_decision(ok: bool) -> dict:
    """Decide the forms decision.

    Grounded in the frontend_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"forms": bool, "reason": str}``.
    """
    if ok:
        return {"forms": True, "reason": "Use controlled inputs with validation; prefer Zod schemas for form validation"}
    return {"forms": False, "reason": "the forms idiom is not satisfied"}
def frontend_patterns_error_boundary_decision(ok: bool) -> dict:
    """Decide the error_boundary decision.

    Grounded in the frontend_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"error_boundary": bool, "reason": str}``.
    """
    if ok:
        return {"error_boundary": True, "reason": "Wrap components in an error boundary with getDerivedStateFromError and componentDidCatch"}
    return {"error_boundary": False, "reason": "the error_boundary idiom is not satisfied"}
def frontend_patterns_animation_decision(ok: bool) -> dict:
    """Decide the animation decision.

    Grounded in the frontend_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"animation": bool, "reason": str}``.
    """
    if ok:
        return {"animation": True, "reason": "Use Framer Motion with AnimatePresence for enter/exit animations"}
    return {"animation": False, "reason": "the animation idiom is not satisfied"}
def frontend_patterns_accessibility_decision(ok: bool) -> dict:
    """Decide the accessibility decision.

    Grounded in the frontend_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"accessibility": bool, "reason": str}``.
    """
    if ok:
        return {"accessibility": True, "reason": "Implement keyboard navigation, manage focus, and use semantic ARIA roles"}
    return {"accessibility": False, "reason": "the accessibility idiom is not satisfied"}
def frontend_patterns_anti_derived_state_in_effect_decision(clean: bool) -> dict:
    """Decide the frontend_patterns anti-derived_state_in_effect decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: derived state computed in useEffect instead of during render"}
    return {"clean": False, "reason": "anti-pattern present: derived state computed in useEffect instead of during render"}
def frontend_patterns_anti_inline_refetch_decision(clean: bool) -> dict:
    """Decide the frontend_patterns anti-inline_refetch decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: inline fetcher/options not kept in refs, causing refetch to re-run each render"}
    return {"clean": False, "reason": "anti-pattern present: inline fetcher/options not kept in refs, causing refetch to re-run each render"}
def frontend_patterns_anti_unjustified_memo_decision(clean: bool) -> dict:
    """Decide the frontend_patterns anti-unjustified_memo decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: memoization without a profiled justification"}
    return {"clean": False, "reason": "anti-pattern present: memoization without a profiled justification"}
def frontend_patterns_anti_index_key_decision(clean: bool) -> dict:
    """Decide the frontend_patterns anti-index_key decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: list key set to an index instead of a stable id"}
    return {"clean": False, "reason": "anti-pattern present: list key set to an index instead of a stable id"}
def frontend_patterns_anti_in_place_sort_decision(clean: bool) -> dict:
    """Decide the frontend_patterns anti-in_place_sort decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Array.prototype.sort mutating the source array in place"}
    return {"clean": False, "reason": "anti-pattern present: Array.prototype.sort mutating the source array in place"}
def frontend_patterns_anti_uncontrolled_input_decision(clean: bool) -> dict:
    """Decide the frontend_patterns anti-uncontrolled_input decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: uncontrolled form input without value/onChange"}
    return {"clean": False, "reason": "anti-pattern present: uncontrolled form input without value/onChange"}


@dataclass(frozen=True)
class FrontendReview:
    """A deterministic frontend code review."""

    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_frontend_code(code: str) -> FrontendReview:
    """Review frontend code: classify the area, detect anti-patterns,
    recommend a technique."""
    area = classify_pattern_area(code)
    return FrontendReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: FrontendReview) -> str:
    """Render the frontend code review report."""
    lines = ["# Frontend Pattern Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    if review.anti_patterns:
        lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}")
    else:
        lines.append("- anti-patterns: none")
    return "\n".join(lines) + "\n"
