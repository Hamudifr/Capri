"""Frontend Patterns patterns core (S683).

Deterministic, stdlib-only model of ECC's `frontend-patterns` skill: Frontend development patterns for React, Next.js, state management, performance optimization, forms, and accessibility The adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented anti-patterns
  (prop_drilling, unnecessary_rerender, client_fetch_heavy, unvalidated_forms, inline_styles, a11y_missing);
* ``FrontendPatternsReview`` / ``review_frontend_patterns_code(code)`` -> a deterministic review;
  ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
"AREA_COMPOSITION", "AREA_STATE", "AREA_FETCHING", "AREA_PERFORMANCE", "AREA_FORMS", "AREA_A11Y",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "FrontendPatternsReview", "review_frontend_patterns_code", "format_review",
]

AREA_COMPOSITION = "component_composition"
AREA_STATE = "state_management"
AREA_FETCHING = "data_fetching"
AREA_PERFORMANCE = "performance"
AREA_FORMS = "forms_validation"
AREA_A11Y = "accessibility"

PATTERN_AREAS: Dict[str, str] = {
    AREA_COMPOSITION: 'Component composition: composition over inheritance, compound components, and slots',
    AREA_STATE: 'State management: useState, useReducer, Zustand, Context, and server components',
    AREA_FETCHING: 'Data fetching: SWR, React Query, server components, and caching',
    AREA_PERFORMANCE: 'Performance: memoization, virtualization, code splitting, and render optimization',
    AREA_FORMS: 'Forms: controlled inputs, Zod schemas, and validation patterns',
    AREA_A11Y: 'Accessibility: ARIA, semantic HTML, keyboard navigation, and responsive UI',
}

IDIOMS: Dict[str, str] = {
    AREA_COMPOSITION: 'Use composition over inheritance with compound components',
    AREA_STATE: 'Choose the right state management approach for the scope',
    AREA_FETCHING: 'Use SWR or React Query for data fetching and caching',
    AREA_PERFORMANCE: 'Optimize with memoization, virtualization, and code splitting',
    AREA_FORMS: 'Validate forms with Zod schemas and controlled inputs',
    AREA_A11Y: 'Build accessible UI with semantic HTML and ARIA',
}

ANTI_PATTERNS: Dict[str, str] = {
    'prop_drilling': 'Pass props through many levels instead of context',
    'unnecessary_rerender': 'Missing memoization causing unnecessary rerenders',
    'client_fetch_heavy': 'Fetch on client when server components work',
    'unvalidated_forms': 'Forms without schema validation',
    'inline_styles': 'Inline styles instead of CSS modules',
    'a11y_missing': 'Missing accessibility attributes',
}

def _check_prop_drilling(code: str) -> bool:
    if not re.search(r"props\ drilled\ through\ many\ component\ levels\ instead\ of\ context", code, re.IGNORECASE):
        return False
    return not re.search(r"\bstate\ shared\ through\ context\ or\ state\ management\b", code, re.IGNORECASE)

def _check_unnecessary_rerender(code: str) -> bool:
    if not re.search(r"components\ rerendering\ without\ memoization\ or\ dependency\ optimization", code, re.IGNORECASE):
        return False
    return not re.search(r"\bmemoization\ and\ dependency\ optimization\ applied\ to\ components\b", code, re.IGNORECASE)

def _check_client_fetch_heavy(code: str) -> bool:
    if not re.search(r"data\ fetched\ on\ the\ client\ when\ server\ components\ would\ work", code, re.IGNORECASE):
        return False
    return not re.search(r"\bdata\ fetched\ in\ server\ components\ or\ with\ caching\b", code, re.IGNORECASE)

def _check_unvalidated_forms(code: str) -> bool:
    if not re.search(r"forms\ without\ schema\ validation\ or\ controlled\ inputs", code, re.IGNORECASE):
        return False
    return not re.search(r"\bforms\ validated\ with\ zod\ schemas\ and\ controlled\ inputs\b", code, re.IGNORECASE)

def _check_inline_styles(code: str) -> bool:
    if not re.search(r"inline\ styles\ used\ instead\ of\ css\ modules\ or\ styled\ components", code, re.IGNORECASE):
        return False
    return not re.search(r"\bcss\ modules\ or\ styled\ components\ used\ for\ styling\b", code, re.IGNORECASE)

def _check_a11y_missing(code: str) -> bool:
    if not re.search(r"accessibility attributes missing from interactive components", code, re.IGNORECASE):
        return False
    return not re.search(r"accessibility attributes included in all interactive components", code, re.IGNORECASE)


_ANTI_CHECKS = {
    'prop_drilling': _check_prop_drilling,
    'unnecessary_rerender': _check_unnecessary_rerender,
    'client_fetch_heavy': _check_client_fetch_heavy,
    'unvalidated_forms': _check_unvalidated_forms,
    'inline_styles': _check_inline_styles,
    'a11y_missing': _check_a11y_missing
}

_CLASSIFY_SIGNALS = {
    AREA_COMPOSITION: ['component composition', 'composition over inheritance', 'compound components', 'slots'],
    AREA_STATE: ['state management', 'usestate', 'usereducer', 'zustand', 'context', 'server components'],
    AREA_FETCHING: ['data fetching', 'swr', 'react query', 'server components', 'caching'],
    AREA_PERFORMANCE: ['performance', 'memoization', 'virtualization', 'code splitting', 'render optimization'],
    AREA_FORMS: ['forms', 'controlled inputs', 'zod schemas', 'validation patterns'],
    AREA_A11Y: ['accessibility', 'aria', 'semantic html', 'keyboard navigation', 'responsive ui'],
}


def classify_pattern_area(concern: str) -> str:
    """Return the canonical area for a concern string."""
    c = concern.strip().lower()
    for area in (AREA_COMPOSITION, AREA_STATE, AREA_FETCHING, AREA_PERFORMANCE, AREA_FORMS, AREA_A11Y):
        for sig in _CLASSIFY_SIGNALS[area]:
            if sig in c:
                return area
    return AREA_COMPOSITION


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_COMPOSITION])


def detect_anti_pattern(code: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            hits.append(name)
    return sorted(hits)


@dataclass(frozen=True)
class FrontendPatternsReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_frontend_patterns_code(code: str) -> FrontendPatternsReview:
    area = classify_pattern_area(code)
    return FrontendPatternsReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: FrontendPatternsReview) -> str:
    lines = ["# Frontend Patterns Review", ""]
    lines.append(f"area: {review.area}")
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    else:
        lines.append("anti-patterns: none")
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
