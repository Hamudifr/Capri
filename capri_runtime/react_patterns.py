"""React 18/19 patterns core (S390).

Deterministic, stdlib-only model of ECC's `react-patterns` skill: hooks
discipline, server/client component boundaries, Suspense + error boundaries,
form actions, data fetching, state-management decision trees, and
accessibility-first composition. The skill ships code examples and prose;
the adoptable deterministic core is the **classification, idiom selection,
anti-pattern detection, and review machinery**:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> the React pattern
  area a concern or code snippet belongs to;
* ``IDIOMS`` / ``select_idiom(area)`` -> the recommended technique for an
  area;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> detect documented
  anti-patterns (derived state in useEffect, side effects in render,
  conditional hooks, useEffect+fetch for application data, unjustified
  React.memo, index keys);
* ``ReactReview`` / ``review_react_code(code)`` -> a deterministic review
  combining area classification, detected anti-patterns, and idiom
  recommendations;
* ``format_review(review)`` -> render the review report.

The React build is external; classification and detection are fully
deterministic and testable.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_RENDER", "AREA_HOOKS", "AREA_STATE", "AREA_RSC", "AREA_SUSPENSE",
    "AREA_FORMS", "AREA_DATA", "AREA_COMPOSITION", "AREA_PERFORMANCE",
    "AREA_A11Y", "AREA_ROUTING",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "ReactReview", "review_react_code", "format_review",
]

AREA_RENDER = "render_purity"
AREA_HOOKS = "hooks_discipline"
AREA_STATE = "state_location"
AREA_RSC = "server_client_components"
AREA_SUSPENSE = "suspense_error_boundaries"
AREA_FORMS = "forms"
AREA_DATA = "data_fetching"
AREA_COMPOSITION = "composition"
AREA_PERFORMANCE = "performance"
AREA_A11Y = "accessibility"
AREA_ROUTING = "routing"

PATTERN_AREAS: Dict[str, str] = {
    AREA_RENDER: "render as a pure function of props and state; derived during render",
    AREA_HOOKS: "top-level hooks, cleanup, functional updaters, memoization discipline",
    AREA_STATE: "useState vs lifted state vs Context vs external store decision tree",
    AREA_RSC: "server/client component boundaries and serializable props",
    AREA_SUSPENSE: "Suspense boundaries close to data; error boundaries class API",
    AREA_FORMS: "React 19 form actions, controlled inputs, complex-form libraries",
    AREA_DATA: "RSC fetch vs TanStack Query vs SWR vs fire-and-forget",
    AREA_COMPOSITION: "children/named slots/compound components/render props",
    AREA_PERFORMANCE: "React.memo when it helps, render cascades, list keys/virtualization",
    AREA_A11Y: "semantic HTML, keyboard reachability, labels, focus management",
    AREA_ROUTING: "router-agnostic composition over router-specific loaders",
}

# Recommended technique per area.
IDIOMS: Dict[str, str] = {
    AREA_RENDER: "Derive values during render instead of storing derived state in useEffect",
    AREA_HOOKS: "Keep hooks top-level, clean up subscriptions, use functional updaters, memoize only when profiled",
    AREA_STATE: "Use useState for one component, lift to nearest ancestor, Context for low-frequency shared state, external store for high-frequency",
    AREA_RSC: "Keep Server Components default; opt into Client Components with use client and pass serializable props",
    AREA_SUSPENSE: "Place Suspense boundaries close to the data; use react-error-boundary for hook-friendly error boundaries",
    AREA_FORMS: "Use React 19 form actions for new code; controlled inputs when the value drives UI; a form library past trivial complexity",
    AREA_DATA: "Use RSC fetch for per-request data, TanStack Query for cache/mutations, SWR for lightweight revalidation",
    AREA_COMPOSITION: "Compose with children, named slots, compound components, or render props instead of inheritance",
    AREA_PERFORMANCE: "Wrap in React.memo only when it re-renders frequently with usually-equal props; split contexts; stable list keys",
    AREA_A11Y: "Render semantic HTML first, ensure keyboard reachability, label all inputs, manage focus",
    AREA_ROUTING: "Keep patterns router-agnostic; follow the router's docs for loaders/actions/nested layouts",
}

# Anti-pattern -> detection predicate over code text.
def _derived_state_in_effect(code: str) -> bool:
    return "useEffect" in code and bool(re.search(r"set[A-Z]\w*\s*\(", code))


def _side_effect_in_render(code: str) -> bool:
    return bool(re.search(r"(?m)^\s*(fetch|axios|setTimeout|setInterval|localStorage)\b", code)) and bool(
        re.search(r"(?m)^\s*(return|const|function|export)", code)
    )


def _conditional_hook(code: str) -> bool:
    return bool(re.search(r"(?m)^\s*(if|for|while)\b.*\buse[A-Z]\w*\s*\(", code))


def _effect_fetch(code: str) -> bool:
    return "useEffect" in code and ("fetch(" in code or "axios" in code)


def _memo_misuse(code: str) -> bool:
    return "React.memo" in code


def _unstable_key(code: str) -> bool:
    return bool(re.search(r"\bkey\s*=\s*\{?\s*(index|i|idx)\b", code))


ANTI_PATTERNS: Dict[str, str] = {
    "derived_state_in_effect": "derived state computed in useEffect instead of during render",
    "side_effect_in_render": "side effects (fetch/timers/storage) in the render body",
    "conditional_hook": "hooks called conditionally inside if/for/while",
    "effect_fetch": "useEffect + fetch for application data (race conditions, no cache)",
    "memo_misuse": "React.memo without a profiled justification",
    "unstable_key": "list key set to an index instead of a stable id",
}
_ANTI_CHECKS = {
    "derived_state_in_effect": _derived_state_in_effect,
    "side_effect_in_render": _side_effect_in_render,
    "conditional_hook": _conditional_hook,
    "effect_fetch": _effect_fetch,
    "memo_misuse": _memo_misuse,
    "unstable_key": _unstable_key,
}


def classify_pattern_area(concern: str) -> str:
    """Classify a concern or code snippet into a React pattern area.

    Matches keyword signals; defaults to render_purity for unrecognized
    input.
    """
    c = concern.strip().lower()
    signals = {
        AREA_RENDER: ("render purity", "pure function", "derived state", "props and state", "derive during render", "render as a pure"),
        AREA_HOOKS: ("hook", "usestate", "useeffect", "usememo", "usecallback", "cleanup", "functional updater"),
        AREA_STATE: ("state location", "lift state", "context", "external store", "zustand", "jotai", "redux"),
        AREA_RSC: ("server component", "client component", "rsc", "use client", "server/client", "serializable props"),
        AREA_SUSPENSE: ("suspense", "error boundary", "skeleton", "react-error-boundary"),
        AREA_FORMS: ("form action", "useactionstate", "controlled input", "<form", " form "),
        AREA_DATA: ("data fetching", "tanstack query", "swr", "usequery", "rsc fetch", "cache"),
        AREA_COMPOSITION: ("composition", "children", "render prop", "compound component", "slot", "function-as-child"),
        AREA_PERFORMANCE: ("performance", "react.memo", "render cascade", "list key", "virtualize", "usesyncexternalstore"),
        AREA_A11Y: ("accessibility", "a11y", "semantic html", "keyboard", "aria", "focus management"),
        AREA_ROUTING: ("routing", "router", "react router", "tanstack router", "nested layout", "loader"),
    }
    for area in (AREA_RENDER, AREA_HOOKS, AREA_STATE, AREA_RSC, AREA_SUSPENSE,
                 AREA_FORMS, AREA_DATA, AREA_COMPOSITION, AREA_PERFORMANCE,
                 AREA_A11Y, AREA_ROUTING):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_RENDER


def select_idiom(area: str) -> str:
    """Return the recommended technique for a pattern area."""
    return IDIOMS.get(area, IDIOMS[AREA_RENDER])


def detect_anti_pattern(code: str) -> List[str]:
    """Detect documented React anti-patterns in code text."""
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


@dataclass(frozen=True)
class ReactReview:
    """A deterministic React code review."""

    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_react_code(code: str) -> ReactReview:
    """Review React code: classify the area, detect anti-patterns,
    recommend a technique."""
    area = classify_pattern_area(code)
    return ReactReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: ReactReview) -> str:
    """Render the React code review report."""
    lines = ["# React Pattern Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    if review.anti_patterns:
        lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}")
    else:
        lines.append("- anti-patterns: none")
    return "\n".join(lines) + "\n"
