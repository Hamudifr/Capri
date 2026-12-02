"""Motion advanced patterns core (S469).

Deterministic, stdlib-only model of ECC's `motion-advanced` skill:
advanced motion patterns for React/Next.js — drag & drop, gestures,
text animations, SVG path drawing, custom hooks, imperative sequences
(useAnimate), loaders, and the full API decision tree. Requires
motion-foundations. The adoptable deterministic core is the
**classification, idiom selection, anti-pattern detection, and review**
machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> advanced
  motion area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended API;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (drag not tested on touch, infinite animation not
  paused, inferred swipe, scope ref not attached, motion value
  recreated, no hook cleanup, unequal path commands);
* ``MotionAdvancedReview`` / ``review_motion_advanced_code(code)`` ->
  a deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_DRAG", "AREA_GESTURES", "AREA_TEXT", "AREA_SVG", "AREA_HOOKS",
    "AREA_ANIMATES", "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "MotionAdvancedReview", "review_motion_advanced_code",
    "format_review",
]

AREA_DRAG = "drag_and_drop"
AREA_GESTURES = "gestures"
AREA_TEXT = "text_animations"
AREA_SVG = "svg_animation"
AREA_HOOKS = "custom_hooks"
AREA_ANIMATES = "use_animate"

PATTERN_AREAS: Dict[str, str] = {
    AREA_DRAG: "Drag interactions (draggable cards, drag-to-dismiss, Reorder.Group)",
    AREA_GESTURES: "Gesture hooks (swipe, long press, pinch)",
    AREA_TEXT: "Text animations (word reveal, typewriter, counter)",
    AREA_SVG: "SVG animation (path draw, icon morph, stroke progress)",
    AREA_HOOKS: "Custom animation hooks with cleanup",
    AREA_ANIMATES: "Imperative sequences via useAnimate",
}

IDIOMS: Dict[str, str] = {
    AREA_DRAG: "Use drag + dragTransition: springs.release; test on touch devices",
    AREA_GESTURES: "Combine offset + velocity checks for explicit swipe thresholds",
    AREA_TEXT: "Stagger inline-block spans for word/character reveal",
    AREA_SVG: "Animate pathLength 0->1 or tween d with equal command counts",
    AREA_HOOKS: "Every addEventListener needs a matching removeEventListener cleanup",
    AREA_ANIMATES: "useAnimate scope ref attached to a mounted element; interrupt-safe async/await",
}


def _drag_not_touch_tested(code: str) -> bool:
    return bool(re.search(r"(?i)(\bdrag\b|dragTransition|Reorder|onDrag)", code)) and bool(
        re.search(r"(?i)(onDragEnd|\bdrag\b)", code)
    ) and not bool(re.search(r"(?i)(touch|pointer|mobile|device)", code))


def _infinite_not_paused(code: str) -> bool:
    return bool(re.search(r"(?i)(infinite|repeat.*infinity|animate\s*=\s*['\"]?(infinite)?)", code)) and bool(
        re.search(r"(?i)(animate|motion|loop)", code)
    ) and not bool(re.search(r"(?i)(visibilityState|hidden|pause|document\.hidden)", code))


def _inferred_swipe(code: str) -> bool:
    return bool(re.search(r"(?i)(swipe|onDragEnd|velocity)", code)) and bool(
        re.search(r"(?i)(velocity|speed)", code)
    ) and not bool(re.search(r"(?i)(offset|threshold|combine)", code))


def _scope_ref_not_attached(code: str) -> bool:
    return bool(re.search(r"(?i)(useAnimate|scope|animate\s*\()", code)) and bool(
        re.search(r"(?i)(const\s+\w+\s*=\s*useAnimate|animate\s*\()", code)
    ) and not bool(re.search(r"(?i)(ref=|scope\s*=\s*\{|attach|mounted)", code))


def _motion_value_recreated(code: str) -> bool:
    return bool(re.search(r"(?i)(new\s+MotionValue|useMotionValue)", code)) and bool(
        re.search(r"(?i)(render|component body|return\s*\()", code)
    ) and bool(re.search(r"(?i)new\s+MotionValue", code))


def _no_hook_cleanup(code: str) -> bool:
    return bool(re.search(r"(?i)(addEventListener|useEffect)", code)) and bool(
        re.search(r"(?i)(addEventListener)", code)
    ) and not bool(re.search(r"(?i)(removeEventListener|cleanup|return\s*\(\s*\(\s*\)\s*=>)", code))


def _unequal_path_commands(code: str) -> bool:
    return bool(re.search(r"(?i)(morph|animate.*d\b|path.*morph)", code)) and bool(
        re.search(r"(?i)(d\s*[:=]|path)", code)
    ) and not bool(re.search(r"(?i)(equal.*command|same.*command|command.*count)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "drag_not_touch_tested": "drag interaction not tested on touch devices",
    "infinite_not_paused": "infinite animation not paused when the tab is hidden",
    "inferred_swipe": "swipe intent inferred from velocity without an offset threshold",
    "scope_ref_not_attached": "useAnimate scope ref not attached to a mounted element",
    "motion_value_recreated": "MotionValue recreated on every render",
    "no_hook_cleanup": "custom hook missing removeEventListener cleanup",
    "unequal_path_commands": "SVG morph without equal path command counts",
}
_ANTI_CHECKS = {
    "drag_not_touch_tested": _drag_not_touch_tested,
    "infinite_not_paused": _infinite_not_paused,
    "inferred_swipe": _inferred_swipe,
    "scope_ref_not_attached": _scope_ref_not_attached,
    "motion_value_recreated": _motion_value_recreated,
    "no_hook_cleanup": _no_hook_cleanup,
    "unequal_path_commands": _unequal_path_commands,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower()
    signals = {
        AREA_DRAG: ("drag", "drag and drop", "drag-to-dismiss", "reorder", "reorder.group"),
        AREA_GESTURES: ("gesture", "swipe", "long press", "pinch", "gesture hook"),
        AREA_TEXT: ("text animation", "word reveal", "typewriter", "counter", "text"),
        AREA_SVG: ("svg", "path drawing", "path draw", "icon morph", "stroke progress"),
        AREA_HOOKS: ("custom hook", "useScrollReveal", "hook", "cleanup"),
        AREA_ANIMATES: ("useAnimate", "imperative sequence", "animate()", "sequence"),
    }
    for area in (AREA_DRAG, AREA_GESTURES, AREA_TEXT, AREA_SVG, AREA_HOOKS, AREA_ANIMATES):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_DRAG


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_DRAG])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


@dataclass(frozen=True)
class MotionAdvancedReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_motion_advanced_code(code: str) -> MotionAdvancedReview:
    area = classify_pattern_area(code)
    return MotionAdvancedReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: MotionAdvancedReview) -> str:
    lines = ["# Motion Advanced Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
