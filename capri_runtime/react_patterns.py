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
"react_render_purity_decision", ]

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


def react_render_purity_decision(derived_in_render: bool) -> Dict[str, object]:
    """Decide the React render-purity decision.

    Mirrors the render_purity idiom: derive values during render instead
    of storing derived state in useEffect.

    Args:
        derived_in_render: whether derived values are computed during render.

    Returns:
        ``{"pure": bool, "reason": str}``.
    """
    if derived_in_render:
        return {"pure": True, "reason": "derived values computed during render, not stored in state"}
    return {"pure": False, "reason": "derived values stored in useEffect; derive them during render"}


def react_hooks_discipline_decision(disciplined: bool) -> Dict[str, object]:
    """Decide the React hooks-discipline decision.

    Mirrors the hooks_discipline idiom: keep hooks top-level, clean up
    subscriptions, use functional updaters, memoize only when profiled.

    Args:
        disciplined: whether hooks are top-level and cleaned up.

    Returns:
        ``{"disciplined": bool, "reason": str}``.
    """
    if disciplined:
        return {"disciplined": True, "reason": "hooks top-level, subscriptions cleaned up, functional updaters used"}
    return {"disciplined": False, "reason": "hooks not disciplined; keep them top-level and clean up"}


def react_state_location_decision(appropriate: bool) -> Dict[str, object]:
    """Decide the React state-location decision.

    Mirrors the state_location idiom: useState for one component, lift to
    nearest ancestor, Context for low-frequency shared, external store
    for high-frequency.

    Args:
        appropriate: whether state is placed at the right level.

    Returns:
        ``{"placed": bool, "reason": str}``.
    """
    if appropriate:
        return {"placed": True, "reason": "state placed at the right level with the right shared mechanism"}
    return {"placed": False, "reason": "state misplaced; lift to the nearest ancestor or use Context/store"}


def react_server_client_decision(rsc_default: bool) -> Dict[str, object]:
    """Decide the React server/client-component decision.

    Mirrors the server_client_components idiom: keep Server Components
    default; opt into Client Components with use client and serializable
    props.

    Args:
        rsc_default: whether Server Components are the default.

    Returns:
        ``{"rsc_default": bool, "reason": str}``.
    """
    if rsc_default:
        return {"rsc_default": True, "reason": "Server Components default; Client Components opt-in with serializable props"}
    return {"rsc_default": False, "reason": "everything is a client component; keep Server Components the default"}


def react_suspense_boundaries_decision(close_to_data: bool) -> Dict[str, object]:
    """Decide the React suspense/error-boundaries decision.

    Mirrors the suspense_error_boundaries idiom: place Suspense close to
    the data; use react-error-boundary for hook-friendly boundaries.

    Args:
        close_to_data: whether Suspense is placed close to the data.

    Returns:
        ``{"placed": bool, "reason": str}``.
    """
    if close_to_data:
        return {"placed": True, "reason": "Suspense boundaries close to the data, error boundaries via react-error-boundary"}
    return {"placed": False, "reason": "Suspense boundaries far from the data; place them close"}


def react_forms_decision(form_action: bool) -> Dict[str, object]:
    """Decide the React forms decision.

    Mirrors the forms idiom: use React 19 form actions for new code;
    controlled inputs when the value drives UI; a form library past trivial
    complexity.

    Args:
        form_action: whether React 19 form actions are used for new code.

    Returns:
        ``{"form_action": bool, "reason": str}``.
    """
    if form_action:
        return {"form_action": True, "reason": "React 19 form actions for new code, controlled inputs when needed"}
    return {"form_action": False, "reason": "new forms not on React 19 form actions; adopt them"}


def react_data_fetching_decision(appropriate: bool) -> Dict[str, object]:
    """Decide the React data-fetching decision.

    Mirrors the data_fetching idiom: RSC fetch for per-request data,
    TanStack Query for cache/mutations, SWR for lightweight revalidation.

    Args:
        appropriate: whether the fetching tool matches the need.

    Returns:
        ``{"appropriate": bool, "reason": str}``.
    """
    if appropriate:
        return {"appropriate": True, "reason": "per-request data via RSC fetch, cache/mutations via TanStack Query"}
    return {"appropriate": False, "reason": "fetching tool mismatched; use RSC fetch or TanStack Query appropriately"}


def react_composition_decision(composed: bool) -> Dict[str, object]:
    """Decide the React composition decision.

    Mirrors the composition idiom: compose with children, named slots,
    compound components, or render props instead of inheritance.

    Args:
        composed: whether composition is used instead of inheritance.

    Returns:
        ``{"composed": bool, "reason": str}``.
    """
    if composed:
        return {"composed": True, "reason": "components composed via children/slots/compound components"}
    return {"composed": False, "reason": "relying on inheritance; compose via children and compound components"}


def react_performance_decision(profiled_memo: bool) -> Dict[str, object]:
    """Decide the React performance decision.

    Mirrors the performance idiom: wrap in React.memo only when it
    re-renders frequently with usually-equal props; split contexts;
    stable list keys.

    Args:
        profiled_memo: whether memoization is driven by profiling.

    Returns:
        ``{"profiled": bool, "reason": str}``.
    """
    if profiled_memo:
        return {"profiled": True, "reason": "React.memo applied only after profiling, with split contexts"}
    return {"profiled": False, "reason": "memoization not driven by profiling; profile before wrapping"}


def react_a11y_decision(semantic: bool) -> Dict[str, object]:
    """Decide the React accessibility decision.

    Mirrors the accessibility idiom: render semantic HTML first, ensure
    keyboard reachability, label all inputs, manage focus.

    Args:
        semantic: whether semantic HTML and labels are used.

    Returns:
        ``{"semantic": bool, "reason": str}``.
    """
    if semantic:
        return {"semantic": True, "reason": "semantic HTML, keyboard reach, labeled inputs, focus managed"}
    return {"semantic": False, "reason": "non-semantic markup; render semantic HTML and label inputs"}


def react_routing_decision(router_agnostic: bool) -> Dict[str, object]:
    """Decide the React routing decision.

    Mirrors the routing idiom: keep patterns router-agnostic; follow the
    router's docs for loaders/actions/nested layouts.

    Args:
        router_agnostic: whether routing patterns stay router-agnostic.

    Returns:
        ``{"router_agnostic": bool, "reason": str}``.
    """
    if router_agnostic:
        return {"router_agnostic": True, "reason": "routing patterns kept router-agnostic per the router's docs"}
    return {"router_agnostic": False, "reason": "router-specific patterns leaked; keep them router-agnostic"}


def react_anti_conditional_hook_decision(top_level: bool) -> Dict[str, object]:
    """Decide the React anti-conditional-hook decision.

    Args:
        top_level: whether hooks are unconditionally top-level.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if top_level:
        return {"clean": True, "reason": "hooks are unconditionally top-level, not conditionally called"}
    return {"clean": False, "reason": "hooks called conditionally; keep them top-level unconditionally"}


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
