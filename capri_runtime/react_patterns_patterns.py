"""React Patterns patterns core (S727).

Deterministic, stdlib-only model of ECC's `react-patterns` skill: React 18/19 patterns including render purity, hooks discipline, state location, server and client component boundaries, Suspense, and form actions The adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented anti-patterns
  (derived_state_effect, conditional_hooks, premature_memoization, client_import_server, root_suspense, uncontrolled_form_state);
* ``ReactPatternsReview`` / ``review_react_patterns_code(code)`` -> a deterministic review;
  ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
"AREA_RENDER", "AREA_HOOKS", "AREA_STATE", "AREA_RSC", "AREA_SUSPENSE", "AREA_FORMS",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "ReactPatternsReview", "review_react_patterns_code", "format_review",
"react_patterns_patterns_render_purity_decision", "react_patterns_patterns_hooks_discipline_decision", "react_patterns_patterns_state_location_decision", "react_patterns_patterns_rsc_boundaries_decision", "react_patterns_patterns_suspense_boundaries_decision", "react_patterns_patterns_form_actions_decision", "react_patterns_patterns_anti_derived_state_effect_decision", "react_patterns_patterns_anti_conditional_hooks_decision", "react_patterns_patterns_anti_premature_memoization_decision", "react_patterns_patterns_anti_client_import_server_decision", "react_patterns_patterns_anti_root_suspense_decision", "react_patterns_patterns_anti_uncontrolled_form_state_decision", ]

AREA_RENDER = "render_purity"
AREA_HOOKS = "hooks_discipline"
AREA_STATE = "state_location"
AREA_RSC = "rsc_boundaries"
AREA_SUSPENSE = "suspense_boundaries"
AREA_FORMS = "form_actions"

PATTERN_AREAS: Dict[str, str] = {
    AREA_RENDER: 'Render purity: render as a pure function of props and state with derived values in render',
    AREA_HOOKS: 'Hooks discipline: top-level hooks, cleanup, and memoization only when proven',
    AREA_STATE: 'State location: useState, lifted state, context, and stores by the decision tree',
    AREA_RSC: 'RSC boundaries: server and client component boundaries with serializable props',
    AREA_SUSPENSE: 'Suspense boundaries: Suspense and error boundaries placed close to the data',
    AREA_FORMS: 'Form actions: React 19 form actions and controlled inputs',
}

IDIOMS: Dict[str, str] = {
    AREA_RENDER: 'Derive values during render and keep render a pure function of props and state',
    AREA_HOOKS: 'Call hooks at the top level clean up every subscription and memoize only when proven',
    AREA_STATE: 'Place state by the decision tree and resist context or stores until duplication appears',
    AREA_RSC: 'Compose server and client components via children and pass serializable props',
    AREA_SUSPENSE: 'Place Suspense close to the data and wrap with error boundaries',
    AREA_FORMS: 'Use React 19 form actions with useActionState for new forms',
}

ANTI_PATTERNS: Dict[str, str] = {
    'derived_state_effect': 'Derived state synced in useEffect',
    'conditional_hooks': 'Hooks called conditionally',
    'premature_memoization': 'Premature memoization without profiling',
    'client_import_server': 'Client component importing a server component',
    'root_suspense': 'Suspense boundary at the route root',
    'uncontrolled_form_state': 'Form state outside form actions',
}

def _check_derived_state_effect(code: str) -> bool:
    if not re.search(r"derived\ state\ synced\ in\ use\ effect\ instead\ of\ derived\ during\ render", code, re.IGNORECASE):
        return False
    return not re.search(r"\bvalues\ derived\ during\ render\ instead\ of\ synced\ in\ use\ effect\b", code, re.IGNORECASE)

def _check_conditional_hooks(code: str) -> bool:
    if not re.search(r"hooks\ called\ conditionally\ inside\ branches\ or\ loops", code, re.IGNORECASE):
        return False
    return not re.search(r"\bhooks\ called\ unconditionally\ at\ the\ top\ level\b", code, re.IGNORECASE)

def _check_premature_memoization(code: str) -> bool:
    if not re.search(r"memoization\ added\ prematurely\ without\ profiler\ proof", code, re.IGNORECASE):
        return False
    return not re.search(r"\bmemoization\ added\ only\ after\ profiler\ proof\b", code, re.IGNORECASE)

def _check_client_import_server(code: str) -> bool:
    if not re.search(r"client\ component\ importing\ a\ server\ component\ directly", code, re.IGNORECASE):
        return False
    return not re.search(r"\bserver\ components\ composed\ via\ children\ instead\ of\ imported\b", code, re.IGNORECASE)

def _check_root_suspense(code: str) -> bool:
    if not re.search(r"suspense\ boundary\ placed\ at\ the\ route\ root\ instead\ of\ near\ the\ data", code, re.IGNORECASE):
        return False
    return not re.search(r"\bsuspense\ boundary\ placed\ near\ the\ data\b", code, re.IGNORECASE)

def _check_uncontrolled_form_state(code: str) -> bool:
    if not re.search(r"form\ state\ managed\ outside\ react\ form\ actions", code, re.IGNORECASE):
        return False
    return not re.search(r"\bform\ state\ managed\ with\ react\ form\ actions\b", code, re.IGNORECASE)


_ANTI_CHECKS = {
    'derived_state_effect': _check_derived_state_effect,
    'conditional_hooks': _check_conditional_hooks,
    'premature_memoization': _check_premature_memoization,
    'client_import_server': _check_client_import_server,
    'root_suspense': _check_root_suspense,
    'uncontrolled_form_state': _check_uncontrolled_form_state
}

_CLASSIFY_SIGNALS = {
    AREA_RENDER: ['render purity', 'pure function', 'derived values'],
    AREA_HOOKS: ['hooks discipline', 'top level hooks', 'hook cleanup'],
    AREA_STATE: ['state location', 'lifted state', 'state decision tree'],
    AREA_RSC: ['rsc boundaries', 'server client components', 'serializable props'],
    AREA_SUSPENSE: ['suspense boundaries', 'error boundaries', 'near the data'],
    AREA_FORMS: ['form actions', 'react actions', 'controlled inputs'],
}


def classify_pattern_area(concern: str) -> str:
    """Return the canonical area for a concern string."""
    c = concern.strip().lower()
    for area in (AREA_RENDER, AREA_HOOKS, AREA_STATE, AREA_RSC, AREA_SUSPENSE, AREA_FORMS):
        for sig in _CLASSIFY_SIGNALS[area]:
            if sig in c:
                return area
    return AREA_RENDER


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_RENDER])


def detect_anti_pattern(code: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            hits.append(name)
    return sorted(hits)


def react_patterns_patterns_render_purity_decision(ok: bool) -> dict:
    """Decide the render_purity decision.

    Grounded in the react_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"render_purity": bool, "reason": str}``.
    """
    if ok:
        return {"render_purity": True, "reason": "Derive values during render and keep render a pure function of props and state"}
    return {"render_purity": False, "reason": "the render_purity idiom is not satisfied"}
def react_patterns_patterns_hooks_discipline_decision(ok: bool) -> dict:
    """Decide the hooks_discipline decision.

    Grounded in the react_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"hooks_discipline": bool, "reason": str}``.
    """
    if ok:
        return {"hooks_discipline": True, "reason": "Call hooks at the top level clean up every subscription and memoize only when proven"}
    return {"hooks_discipline": False, "reason": "the hooks_discipline idiom is not satisfied"}
def react_patterns_patterns_state_location_decision(ok: bool) -> dict:
    """Decide the state_location decision.

    Grounded in the react_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"state_location": bool, "reason": str}``.
    """
    if ok:
        return {"state_location": True, "reason": "Place state by the decision tree and resist context or stores until duplication appears"}
    return {"state_location": False, "reason": "the state_location idiom is not satisfied"}
def react_patterns_patterns_rsc_boundaries_decision(ok: bool) -> dict:
    """Decide the rsc_boundaries decision.

    Grounded in the react_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"rsc_boundaries": bool, "reason": str}``.
    """
    if ok:
        return {"rsc_boundaries": True, "reason": "Compose server and client components via children and pass serializable props"}
    return {"rsc_boundaries": False, "reason": "the rsc_boundaries idiom is not satisfied"}
def react_patterns_patterns_suspense_boundaries_decision(ok: bool) -> dict:
    """Decide the suspense_boundaries decision.

    Grounded in the react_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"suspense_boundaries": bool, "reason": str}``.
    """
    if ok:
        return {"suspense_boundaries": True, "reason": "Place Suspense close to the data and wrap with error boundaries"}
    return {"suspense_boundaries": False, "reason": "the suspense_boundaries idiom is not satisfied"}
def react_patterns_patterns_form_actions_decision(ok: bool) -> dict:
    """Decide the form_actions decision.

    Grounded in the react_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"form_actions": bool, "reason": str}``.
    """
    if ok:
        return {"form_actions": True, "reason": "Use React 19 form actions with useActionState for new forms"}
    return {"form_actions": False, "reason": "the form_actions idiom is not satisfied"}
def react_patterns_patterns_anti_derived_state_effect_decision(clean: bool) -> dict:
    """Decide the react_patterns_patterns anti-derived_state_effect decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Derived state synced in useEffect"}
    return {"clean": False, "reason": "anti-pattern present: Derived state synced in useEffect"}
def react_patterns_patterns_anti_conditional_hooks_decision(clean: bool) -> dict:
    """Decide the react_patterns_patterns anti-conditional_hooks decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Hooks called conditionally"}
    return {"clean": False, "reason": "anti-pattern present: Hooks called conditionally"}
def react_patterns_patterns_anti_premature_memoization_decision(clean: bool) -> dict:
    """Decide the react_patterns_patterns anti-premature_memoization decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Premature memoization without profiling"}
    return {"clean": False, "reason": "anti-pattern present: Premature memoization without profiling"}
def react_patterns_patterns_anti_client_import_server_decision(clean: bool) -> dict:
    """Decide the react_patterns_patterns anti-client_import_server decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Client component importing a server component"}
    return {"clean": False, "reason": "anti-pattern present: Client component importing a server component"}
def react_patterns_patterns_anti_root_suspense_decision(clean: bool) -> dict:
    """Decide the react_patterns_patterns anti-root_suspense decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Suspense boundary at the route root"}
    return {"clean": False, "reason": "anti-pattern present: Suspense boundary at the route root"}
def react_patterns_patterns_anti_uncontrolled_form_state_decision(clean: bool) -> dict:
    """Decide the react_patterns_patterns anti-uncontrolled_form_state decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Form state outside form actions"}
    return {"clean": False, "reason": "anti-pattern present: Form state outside form actions"}


@dataclass(frozen=True)
class ReactPatternsReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_react_patterns_code(code: str) -> ReactPatternsReview:
    area = classify_pattern_area(code)
    return ReactPatternsReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: ReactPatternsReview) -> str:
    lines = ["# React Patterns Review", ""]
    lines.append(f"area: {review.area}")
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    else:
        lines.append("anti-patterns: none")
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
