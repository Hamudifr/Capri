"""Accessibility patterns core (S560).

Deterministic, stdlib-only model of ECC's `accessibility` skill: design,
implement, and audit accessible UI to WCAG 2.2 Level AA across Web, iOS,
and Android — semantic ARIA roles and labels, accessibility traits and
hints, focus management, contrast, target size, and screen-reader
support. The adoptable deterministic core is the
**classification, idiom selection, anti-pattern detection, and
review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> accessibility area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (div buttons, color-only meaning, uncontained modal
  focus, redundant alt text, missing target size, skipped focus check);
* ``AccessibilityReview`` / ``review_accessibility_code(code)``
  -> a deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_ROLE", "AREA_PERCEIVABLE", "AREA_OPERABLE", "AREA_UNDERSTANDABLE",
    "AREA_ROBUST", "AREA_AUDIT",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "AccessibilityReview", "review_accessibility_code", "format_review",
]

AREA_ROLE = "component_role"
AREA_PERCEIVABLE = "perceivable_attributes"
AREA_OPERABLE = "operable_controls"
AREA_UNDERSTANDABLE = "understandable_logic"
AREA_ROBUST = "robust_compatibility"
AREA_AUDIT = "compliance_audit"

PATTERN_AREAS: Dict[str, str] = {
    AREA_ROLE: "Component role: pick the most semantic native element before any custom role",
    AREA_PERCEIVABLE: "Perceivable attributes: contrast 4.5:1 / 3:1, text alternatives, responsive reflow",
    AREA_OPERABLE: "Operable controls: 24x24 CSS px target size, keyboard reachability, visible focus",
    AREA_UNDERSTANDABLE: "Understandable logic: consistent navigation, error messages, redundant entry",
    AREA_ROBUST: "Robust compatibility: Name/Role/Value patterns, aria-live regions, AT compatibility",
    AREA_AUDIT: "Compliance audit: WCAG 2.2 AA checklist across Web, iOS, Android",
}

IDIOMS: Dict[str, str] = {
    AREA_ROLE: "Use the most semantic native element before adding a custom role",
    AREA_PERCEIVABLE: "Prove contrast and alternatives with measured values, not assumptions",
    AREA_OPERABLE: "Verify keyboard reach and focus visibility before declaring operable",
    AREA_UNDERSTANDABLE: "Make errors descriptive and navigation predictable",
    AREA_ROBUST: "Keep Name, Role, Value complete and announce dynamic updates via live regions",
    AREA_AUDIT: "Audit each POUR principle with concrete WCAG success criteria",
}


def _div_button(code: str) -> bool:
    return bool(re.search(r"(?i)(div|span)", code)) and bool(
        re.search(r"(?i)(div.*onclick|span.*click|div.*role.*missing|generic.*div.*click)", code)
    ) and not bool(re.search(r"(?i)(role.*button.*and.*keyboard|keyboard.*support.*added|tabindex.*div)", code))


def _color_only_meaning(code: str) -> bool:
    return bool(re.search(r"(?i)(error|status|invalid)", code)) and bool(
        re.search(r"(?i)(color.*only|only.*color|border.*red.*no.*text|red.*border.*no.*message)", code)
    ) and not bool(re.search(r"(?i)(text.*message.*added|aria.*live.*error|error.*text.*provided)", code))


def _uncontained_modal_focus(code: str) -> bool:
    return bool(re.search(r"(?i)(modal|dialog)", code)) and bool(
        re.search(r"(?i)(modal.*no.*focus.*trap|focus.*not.*contained|background.*navigable.*modal)", code)
    ) and not bool(re.search(r"(?i)(focus.*trapped|escape.*closes.*modal|modal.*focus.*contained)", code))


def _redundant_alt_text(code: str) -> bool:
    return bool(re.search(r"(?i)(alt|accessibilityLabel|contentDescription)", code)) and bool(
        re.search(r"(?i)(image of|picture of|image:|alt.*image of)", code)
    ) and not bool(re.search(r"(?i)(alt.*describes.*function|label.*describes.*action)", code))


def _missing_target_size(code: str) -> bool:
    return bool(re.search(r"(?i)(button|tap|target)", code)) and bool(
        re.search(r"(?i)(target.*size.*below.*24|tiny.*target|small.*tap.*target|below.*24.*px)", code)
    ) and not bool(re.search(r"(?i)(24.*24.*target|44.*44.*target|target.*size.*verified)", code))


def _skipped_focus_check(code: str) -> bool:
    return bool(re.search(r"(?i)(focus|keyboard)", code)) and bool(
        re.search(r"(?i)(focus.*indicator.*skipped|no.*focus.*check|keyboard.*untested|focus.*not.*verified)", code)
    ) and not bool(re.search(r"(?i)(focus.*indicator.*visible|focus.*checked|keyboard.*verified)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "div_button": "Using a div or span for a click event without a role and keyboard support",
    "color_only_meaning": "Indicating error or status only with a color change and no text",
    "uncontained_modal_focus": "Modals that do not trap focus or allow escape via Escape or close",
    "redundant_alt_text": "Using 'Image of...' or 'Picture of...' in alt text",
    "missing_target_size": "Interactive elements below the 24x24 CSS px (44x44pt native) target size",
    "skipped_focus_check": "Skipping the focus indicator and keyboard reachability verification",
}
_ANTI_CHECKS = {
    "div_button": _div_button,
    "color_only_meaning": _color_only_meaning,
    "uncontained_modal_focus": _uncontained_modal_focus,
    "redundant_alt_text": _redundant_alt_text,
    "missing_target_size": _missing_target_size,
    "skipped_focus_check": _skipped_focus_check,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_ROLE: ("role", "semantic", "aria role", "native element"),
        AREA_PERCEIVABLE: ("perceivable", "contrast", "alt text", "reflow"),
        AREA_OPERABLE: ("operable", "target size", "keyboard", "focus", "24x24"),
        AREA_UNDERSTANDABLE: ("understandable", "error message", "navigation", "redundant entry"),
        AREA_ROBUST: ("robust", "name role value", "aria live", "assistive technology"),
        AREA_AUDIT: ("audit", "compliance", "wcag", "checklist"),
    }
    for area in (AREA_ROLE, AREA_PERCEIVABLE, AREA_OPERABLE, AREA_UNDERSTANDABLE, AREA_ROBUST, AREA_AUDIT):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_ROLE


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_ROLE])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


@dataclass(frozen=True)
class AccessibilityReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_accessibility_code(code: str) -> AccessibilityReview:
    area = classify_pattern_area(code)
    return AccessibilityReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: AccessibilityReview) -> str:
    lines = ["# Accessibility Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
