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
"motion_advanced_patterns_drag_and_drop_decision", "motion_advanced_patterns_gestures_decision", "motion_advanced_patterns_text_animations_decision", "motion_advanced_patterns_svg_animation_decision", "motion_advanced_patterns_custom_hooks_decision", "motion_advanced_patterns_use_animate_decision", "motion_advanced_patterns_anti_drag_not_touch_tested_decision", "motion_advanced_patterns_anti_infinite_not_paused_decision", "motion_advanced_patterns_anti_inferred_swipe_decision", "motion_advanced_patterns_anti_scope_ref_not_attached_decision", "motion_advanced_patterns_anti_motion_value_recreated_decision", "motion_advanced_patterns_anti_no_hook_cleanup_decision", "motion_advanced_patterns_anti_unequal_path_commands_decision", ]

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


def motion_advanced_patterns_drag_and_drop_decision(ok: bool) -> dict:
    """Decide the drag_and_drop decision.

    Grounded in the motion_advanced_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"drag_and_drop": bool, "reason": str}``.
    """
    if ok:
        return {"drag_and_drop": True, "reason": "Use drag + dragTransition: springs.release; test on touch devices"}
    return {"drag_and_drop": False, "reason": "the drag_and_drop idiom is not satisfied"}
def motion_advanced_patterns_gestures_decision(ok: bool) -> dict:
    """Decide the gestures decision.

    Grounded in the motion_advanced_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"gestures": bool, "reason": str}``.
    """
    if ok:
        return {"gestures": True, "reason": "Combine offset + velocity checks for explicit swipe thresholds"}
    return {"gestures": False, "reason": "the gestures idiom is not satisfied"}
def motion_advanced_patterns_text_animations_decision(ok: bool) -> dict:
    """Decide the text_animations decision.

    Grounded in the motion_advanced_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"text_animations": bool, "reason": str}``.
    """
    if ok:
        return {"text_animations": True, "reason": "Stagger inline-block spans for word/character reveal"}
    return {"text_animations": False, "reason": "the text_animations idiom is not satisfied"}
def motion_advanced_patterns_svg_animation_decision(ok: bool) -> dict:
    """Decide the svg_animation decision.

    Grounded in the motion_advanced_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"svg_animation": bool, "reason": str}``.
    """
    if ok:
        return {"svg_animation": True, "reason": "Animate pathLength 0->1 or tween d with equal command counts"}
    return {"svg_animation": False, "reason": "the svg_animation idiom is not satisfied"}
def motion_advanced_patterns_custom_hooks_decision(ok: bool) -> dict:
    """Decide the custom_hooks decision.

    Grounded in the motion_advanced_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"custom_hooks": bool, "reason": str}``.
    """
    if ok:
        return {"custom_hooks": True, "reason": "Every addEventListener needs a matching removeEventListener cleanup"}
    return {"custom_hooks": False, "reason": "the custom_hooks idiom is not satisfied"}
def motion_advanced_patterns_use_animate_decision(ok: bool) -> dict:
    """Decide the use_animate decision.

    Grounded in the motion_advanced_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"use_animate": bool, "reason": str}``.
    """
    if ok:
        return {"use_animate": True, "reason": "useAnimate scope ref attached to a mounted element; interrupt-safe async/await"}
    return {"use_animate": False, "reason": "the use_animate idiom is not satisfied"}
def motion_advanced_patterns_anti_drag_not_touch_tested_decision(clean: bool) -> dict:
    """Decide the motion_advanced_patterns anti-drag_not_touch_tested decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: drag interaction not tested on touch devices"}
    return {"clean": False, "reason": "anti-pattern present: drag interaction not tested on touch devices"}
def motion_advanced_patterns_anti_infinite_not_paused_decision(clean: bool) -> dict:
    """Decide the motion_advanced_patterns anti-infinite_not_paused decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: infinite animation not paused when the tab is hidden"}
    return {"clean": False, "reason": "anti-pattern present: infinite animation not paused when the tab is hidden"}
def motion_advanced_patterns_anti_inferred_swipe_decision(clean: bool) -> dict:
    """Decide the motion_advanced_patterns anti-inferred_swipe decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: swipe intent inferred from velocity without an offset threshold"}
    return {"clean": False, "reason": "anti-pattern present: swipe intent inferred from velocity without an offset threshold"}
def motion_advanced_patterns_anti_scope_ref_not_attached_decision(clean: bool) -> dict:
    """Decide the motion_advanced_patterns anti-scope_ref_not_attached decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: useAnimate scope ref not attached to a mounted element"}
    return {"clean": False, "reason": "anti-pattern present: useAnimate scope ref not attached to a mounted element"}
def motion_advanced_patterns_anti_motion_value_recreated_decision(clean: bool) -> dict:
    """Decide the motion_advanced_patterns anti-motion_value_recreated decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: MotionValue recreated on every render"}
    return {"clean": False, "reason": "anti-pattern present: MotionValue recreated on every render"}
def motion_advanced_patterns_anti_no_hook_cleanup_decision(clean: bool) -> dict:
    """Decide the motion_advanced_patterns anti-no_hook_cleanup decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: custom hook missing removeEventListener cleanup"}
    return {"clean": False, "reason": "anti-pattern present: custom hook missing removeEventListener cleanup"}
def motion_advanced_patterns_anti_unequal_path_commands_decision(clean: bool) -> dict:
    """Decide the motion_advanced_patterns anti-unequal_path_commands decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: SVG morph without equal path command counts"}
    return {"clean": False, "reason": "anti-pattern present: SVG morph without equal path command counts"}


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
