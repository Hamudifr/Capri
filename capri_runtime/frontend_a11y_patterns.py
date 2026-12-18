"""Frontend accessibility patterns core (S597).

Deterministic, stdlib-only model of ECC's `frontend-a11y` skill:
accessibility patterns for React and Next.js — semantic HTML, ARIA
attributes, form labeling, keyboard navigation, focus management, and
screen reader support. The adoptable deterministic core is the
**classification, idiom selection, anti-pattern detection, and
review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> a11y area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (disconnected label, visual-only error, div onClick,
  aria on div, placeholder label, no reduced motion);
* ``FrontendA11yReview`` / ``review_frontend_a11y_code(code)``
  -> a deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_FORMS", "AREA_SEMANTIC", "AREA_ARIA", "AREA_KEYBOARD",
    "AREA_FOCUS", "AREA_MOTION",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "FrontendA11yReview", "review_frontend_a11y_code", "format_review",
"frontend_a11y_patterns_form_accessibility_decision", "frontend_a11y_patterns_semantic_html_decision", "frontend_a11y_patterns_aria_usage_decision", "frontend_a11y_patterns_keyboard_navigation_decision", "frontend_a11y_patterns_focus_management_decision", "frontend_a11y_patterns_reduced_motion_decision", "frontend_a11y_patterns_anti_disconnected_label_decision", "frontend_a11y_patterns_anti_visual_only_error_decision", "frontend_a11y_patterns_anti_div_onclick_decision", "frontend_a11y_patterns_anti_aria_on_div_decision", "frontend_a11y_patterns_anti_placeholder_label_decision", "frontend_a11y_patterns_anti_no_reduced_motion_decision", ]

AREA_FORMS = "form_accessibility"
AREA_SEMANTIC = "semantic_html"
AREA_ARIA = "aria_usage"
AREA_KEYBOARD = "keyboard_navigation"
AREA_FOCUS = "focus_management"
AREA_MOTION = "reduced_motion"

PATTERN_AREAS: Dict[str, str] = {
    AREA_FORMS: "Form accessibility: htmlFor/id label pairing, required fields, and aria-describedby error links",
    AREA_SEMANTIC: "Semantic HTML: use the element matching the intent — button, anchor, sequential headings",
    AREA_ARIA: "ARIA usage: aria-label, aria-labelledby, aria-describedby, aria-live, aria-expanded",
    AREA_KEYBOARD: "Keyboard navigation: every interactive element reachable and operable by keyboard alone",
    AREA_FOCUS: "Focus management: move focus logically, restore focus on modal close, trap when needed",
    AREA_MOTION: "Reduced motion: respect prefers-reduced-motion for animations and transitions",
}

IDIOMS: Dict[str, str] = {
    AREA_FORMS: "Connect every label to its input and link errors with aria-describedby",
    AREA_SEMANTIC: "Use native semantics before adding ARIA or custom roles",
    AREA_ARIA: "Add ARIA only when native semantics are insufficient",
    AREA_KEYBOARD: "Handle arrow, Enter, Space, and Escape keys on every custom control",
    AREA_FOCUS: "Save, move, and restore focus around modals and route transitions",
    AREA_MOTION: "Gate animations on the reduced-motion media query",
}


def _disconnected_label(code: str) -> bool:
    return bool(re.search(r"(?i)(label|input|form|htmlfor)", code)) and bool(
        re.search(r"(?i)(label.*disconnected|no.*htmlfor.*id.*pair|label.*not.*connected.*to.*input|label.*detached)", code)
    ) and not bool(re.search(r"(?i)(htmlfor.*matches.*id|label.*connected.*to.*input)", code))


def _visual_only_error(code: str) -> bool:
    return bool(re.search(r"(?i)(error|invalid|describedby|alert)", code)) and bool(
        re.search(r"(?i)(error.*visual.*only|error.*not.*linked|aria.*describedby.*missing|error.*only.*(styled|visual))", code)
    ) and not bool(re.search(r"(?i)(aria.describedby.*used|error.*linked.*with.*describedby)", code))


def _div_onclick(code: str) -> bool:
    return bool(re.search(r"(?i)(onclick|div|span|interactive)", code)) and bool(
        re.search(r"(?i)(onclick.*on.*div|div.*onclick.*without.*role|div.*click.*no.*keyboard|div.*onclick)", code)
    ) and not bool(re.search(r"(?i)(button.*used|role.*and.*keyboard.*added)", code))


def _aria_on_div(code: str) -> bool:
    return bool(re.search(r"(?i)(aria.label|div|role)", code)) and bool(
        re.search(r"(?i)(aria.label.*on.*div.*without.*role|div.*aria.label.*no.*role|div.*aria.label)", code)
    ) and not bool(re.search(r"(?i)(role.*added|aria.label.*on.*button)", code))


def _placeholder_label(code: str) -> bool:
    return bool(re.search(r"(?i)(placeholder|label|input)", code)) and bool(
        re.search(r"(?i)(placeholder.*used.*as.*label|placeholder.*substitute.*for.*label)", code)
    ) and not bool(re.search(r"(?i)(label.*used.*instead.*of.*placeholder|htmlfor.*used)", code))


def _no_reduced_motion(code: str) -> bool:
    return bool(re.search(r"(?i)(motion|animation|transition|prefers)", code)) and bool(
        re.search(r"(?i)(no.*reduced.*motion.*respected|prefers.reduced.motion.*ignored|animation.*unguarded|ignore.*reduced.*motion)", code)
    ) and not bool(re.search(r"(?i)(prefers.reduced.motion.*checked|reduced.motion.*respected)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "disconnected_label": "Using a label with no htmlFor/id connection to its input",
    "visual_only_error": "Showing error text visually without aria-describedby and role=alert",
    "div_onclick": "Putting onClick on a div or span without role and keyboard support",
    "aria_on_div": "Putting aria-label on a div that has no role",
    "placeholder_label": "Using a placeholder as a substitute for a real label",
    "no_reduced_motion": "Animating without respecting prefers-reduced-motion",
}

_ANTI_CHECKS = {
    "disconnected_label": _disconnected_label,
    "visual_only_error": _visual_only_error,
    "div_onclick": _div_onclick,
    "aria_on_div": _aria_on_div,
    "placeholder_label": _placeholder_label,
    "no_reduced_motion": _no_reduced_motion,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_FORMS: ("form", "label", "input", "select", "textarea", "htmlfor"),
        AREA_SEMANTIC: ("semantic", "button", "anchor", "heading", "native"),
        AREA_ARIA: ("aria", "labelledby", "describedby", "aria-live", "aria-expanded"),
        AREA_KEYBOARD: ("keyboard", "arrow", "enter", "escape", "tab", "keydown"),
        AREA_FOCUS: ("focus", "modal", "trap", "restore", "activeelement"),
        AREA_MOTION: ("motion", "animation", "reduced-motion", "transition"),
    }
    for area in (AREA_FORMS, AREA_SEMANTIC, AREA_ARIA,
                 AREA_KEYBOARD, AREA_FOCUS, AREA_MOTION):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_FORMS


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_FORMS])


def detect_anti_pattern(code: str) -> Tuple[str, ...]:
    return tuple(
        name for name, check in _ANTI_CHECKS.items() if check(code)
    )


def frontend_a11y_patterns_form_accessibility_decision(ok: bool) -> dict:
    """Decide the form_accessibility decision.

    Grounded in the frontend_a11y_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"form_accessibility": bool, "reason": str}``.
    """
    if ok:
        return {"form_accessibility": True, "reason": "Connect every label to its input and link errors with aria-describedby"}
    return {"form_accessibility": False, "reason": "the form_accessibility idiom is not satisfied"}
def frontend_a11y_patterns_semantic_html_decision(ok: bool) -> dict:
    """Decide the semantic_html decision.

    Grounded in the frontend_a11y_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"semantic_html": bool, "reason": str}``.
    """
    if ok:
        return {"semantic_html": True, "reason": "Use native semantics before adding ARIA or custom roles"}
    return {"semantic_html": False, "reason": "the semantic_html idiom is not satisfied"}
def frontend_a11y_patterns_aria_usage_decision(ok: bool) -> dict:
    """Decide the aria_usage decision.

    Grounded in the frontend_a11y_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"aria_usage": bool, "reason": str}``.
    """
    if ok:
        return {"aria_usage": True, "reason": "Add ARIA only when native semantics are insufficient"}
    return {"aria_usage": False, "reason": "the aria_usage idiom is not satisfied"}
def frontend_a11y_patterns_keyboard_navigation_decision(ok: bool) -> dict:
    """Decide the keyboard_navigation decision.

    Grounded in the frontend_a11y_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"keyboard_navigation": bool, "reason": str}``.
    """
    if ok:
        return {"keyboard_navigation": True, "reason": "Handle arrow, Enter, Space, and Escape keys on every custom control"}
    return {"keyboard_navigation": False, "reason": "the keyboard_navigation idiom is not satisfied"}
def frontend_a11y_patterns_focus_management_decision(ok: bool) -> dict:
    """Decide the focus_management decision.

    Grounded in the frontend_a11y_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"focus_management": bool, "reason": str}``.
    """
    if ok:
        return {"focus_management": True, "reason": "Save, move, and restore focus around modals and route transitions"}
    return {"focus_management": False, "reason": "the focus_management idiom is not satisfied"}
def frontend_a11y_patterns_reduced_motion_decision(ok: bool) -> dict:
    """Decide the reduced_motion decision.

    Grounded in the frontend_a11y_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"reduced_motion": bool, "reason": str}``.
    """
    if ok:
        return {"reduced_motion": True, "reason": "Gate animations on the reduced-motion media query"}
    return {"reduced_motion": False, "reason": "the reduced_motion idiom is not satisfied"}
def frontend_a11y_patterns_anti_disconnected_label_decision(clean: bool) -> dict:
    """Decide the frontend_a11y_patterns anti-disconnected_label decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Using a label with no htmlFor/id connection to its input"}
    return {"clean": False, "reason": "anti-pattern present: Using a label with no htmlFor/id connection to its input"}
def frontend_a11y_patterns_anti_visual_only_error_decision(clean: bool) -> dict:
    """Decide the frontend_a11y_patterns anti-visual_only_error decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Showing error text visually without aria-describedby and role=alert"}
    return {"clean": False, "reason": "anti-pattern present: Showing error text visually without aria-describedby and role=alert"}
def frontend_a11y_patterns_anti_div_onclick_decision(clean: bool) -> dict:
    """Decide the frontend_a11y_patterns anti-div_onclick decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Putting onClick on a div or span without role and keyboard support"}
    return {"clean": False, "reason": "anti-pattern present: Putting onClick on a div or span without role and keyboard support"}
def frontend_a11y_patterns_anti_aria_on_div_decision(clean: bool) -> dict:
    """Decide the frontend_a11y_patterns anti-aria_on_div decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Putting aria-label on a div that has no role"}
    return {"clean": False, "reason": "anti-pattern present: Putting aria-label on a div that has no role"}
def frontend_a11y_patterns_anti_placeholder_label_decision(clean: bool) -> dict:
    """Decide the frontend_a11y_patterns anti-placeholder_label decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Using a placeholder as a substitute for a real label"}
    return {"clean": False, "reason": "anti-pattern present: Using a placeholder as a substitute for a real label"}
def frontend_a11y_patterns_anti_no_reduced_motion_decision(clean: bool) -> dict:
    """Decide the frontend_a11y_patterns anti-no_reduced_motion decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Animating without respecting prefers-reduced-motion"}
    return {"clean": False, "reason": "anti-pattern present: Animating without respecting prefers-reduced-motion"}


@dataclass(frozen=True)
class FrontendA11yReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_frontend_a11y_code(code: str) -> FrontendA11yReview:
    area = classify_pattern_area(code)
    return FrontendA11yReview(
        area=area,
        anti_patterns=detect_anti_pattern(code),
        idiom=select_idiom(area),
    )


def format_review(review: FrontendA11yReview) -> str:
    lines = [
        "# Frontend Accessibility Review",
        "",
        f"- area: {review.area}",
        f"- idiom: {review.idiom}",
        f"- anti-patterns: {', '.join(review.anti_patterns) if review.anti_patterns else 'none'}",
    ]
    return "\n".join(lines)
