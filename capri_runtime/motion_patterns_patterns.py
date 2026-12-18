"""Motion patterns core (S468).

Deterministic, stdlib-only model of ECC's `motion-patterns` skill:
production-ready animation patterns for React/Next.js — button, modal,
toast, stagger, page transitions, exit animations, scroll, and layout —
built on motion-foundations tokens and springs. The adoptable
deterministic core is the **classification, idiom selection,
anti-pattern detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> motion
  pattern area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended pattern;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (missing AnimatePresence, missing exit, no
  mode="wait", layout on large subtrees, stagger out of range, modal
  without a11y, no viewport once);
* ``MotionPatternsReview`` / ``review_motion_patterns_code(code)`` -> a
  deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_PRESENCE", "AREA_EXIT", "AREA_TRANSITION", "AREA_LAYOUT",
    "AREA_STAGGER", "AREA_MODAL", "PATTERN_AREAS", "IDIOMS",
    "ANTI_PATTERNS", "classify_pattern_area", "select_idiom",
    "detect_anti_pattern", "MotionPatternsReview",
    "review_motion_patterns_code", "format_review",
"motion_patterns_patterns_animate_presence_decision", "motion_patterns_patterns_exit_animations_decision", "motion_patterns_patterns_page_transitions_decision", "motion_patterns_patterns_layout_animations_decision", "motion_patterns_patterns_stagger_decision", "motion_patterns_patterns_modal_a11y_decision", "motion_patterns_patterns_anti_missing_animate_presence_decision", "motion_patterns_patterns_anti_missing_exit_decision", "motion_patterns_patterns_anti_no_mode_wait_decision", "motion_patterns_patterns_anti_layout_on_large_subtree_decision", "motion_patterns_patterns_anti_stagger_out_of_range_decision", "motion_patterns_patterns_anti_modal_without_a11y_decision", "motion_patterns_patterns_anti_no_viewport_once_decision", ]

AREA_PRESENCE = "animate_presence"
AREA_EXIT = "exit_animations"
AREA_TRANSITION = "page_transitions"
AREA_LAYOUT = "layout_animations"
AREA_STAGGER = "stagger"
AREA_MODAL = "modal_a11y"

PATTERN_AREAS: Dict[str, str] = {
    AREA_PRESENCE: "AnimatePresence-wrapped conditional renders",
    AREA_EXIT: "Exit animations defined alongside enter animations",
    AREA_TRANSITION: "Page transitions with mode='wait'",
    AREA_LAYOUT: "layout / layoutId for expanding and crossfading elements",
    AREA_STAGGER: "Stagger variants for list entrances",
    AREA_MODAL: "Modal accessibility (focus trap, Escape, scroll lock, role)",
}

IDIOMS: Dict[str, str] = {
    AREA_PRESENCE: "Wrap every conditional render in AnimatePresence with a key",
    AREA_EXIT: "Always define exit when defining initial + animate",
    AREA_TRANSITION: "Use mode='wait' so enter starts only after exit completes",
    AREA_LAYOUT: "Use layout only for small isolated shifts; large subtrees get transforms",
    AREA_STAGGER: "Keep the stagger interval between 0.05s and 0.10s",
    AREA_MODAL: "Modals must include focus trap, Escape close, scroll lock, role=dialog",
}


def _missing_animate_presence(code: str) -> bool:
    return bool(re.search(r"(?i)(conditional|show\s*\?|&&|{.*?}\s*:\s*null|toggle)", code)) and bool(
        re.search(r"(?i)(motion\.|animate|initial|exit)", code)
    ) and not bool(re.search(r"(?i)AnimatePresence", code))


def _missing_exit(code: str) -> bool:
    return bool(re.search(r"(?i)(initial\s*=|animate\s*=)", code)) and bool(
        re.search(r"(?i)(motion\.|<motion)", code)
    ) and not bool(re.search(r"(?i)\bexit\s*=", code))


def _no_mode_wait(code: str) -> bool:
    return bool(re.search(r"(?i)(page.?transition|route|navigate|router)", code)) and bool(
        re.search(r"(?i)(AnimatePresence|motion)", code)
    ) and not bool(re.search(r"(?i)mode\s*=\s*['\"]wait['\"]", code))


def _layout_on_large_subtree(code: str) -> bool:
    return bool(re.search(r"(?i)layout\s*=\s*['\"]?(true|position)?['\"]?|layoutId", code)) and bool(
        re.search(r"(?i)(map\s*\(|list|children|subtree|>\s*5)", code)
    ) and not bool(re.search(r"(?i)(small|isolated|transform|x=|y=)", code))


def _stagger_out_of_range(code: str) -> bool:
    return bool(re.search(r"(?i)(stagger|staggerChildren|delay)", code)) and bool(
        re.search(r"(?i)(delay\s*[:=]\s*['\"]?\d+(\.\d+)?|stagger\s*[:=]\s*['\"]?\d+(\.\d+)?", code)
    ) and not bool(re.search(r"(?i)(0\.0[5-9]|0\.10|between)", code))


def _modal_without_a11y(code: str) -> bool:
    return bool(re.search(r"(?i)(modal|dialog|overlay)", code)) and bool(
        re.search(r"(?i)(role|aria|focus|escape|scroll)", code)
    ) and not bool(re.search(r"(?i)(role\s*=\s*['\"]dialog['\"]|aria-modal|focus.trap|tabIndex)", code))


def _no_viewport_once(code: str) -> bool:
    return bool(re.search(r"(?i)(whileInView|scroll.?reveal|inView)", code)) and not bool(
        re.search(r"(?i)viewport\s*=\s*\{\s*once\s*:\s*true", code)
    )


ANTI_PATTERNS: Dict[str, str] = {
    "missing_animate_presence": "conditional render not wrapped in AnimatePresence",
    "missing_exit": "animation with initial+animate but no exit prop",
    "no_mode_wait": "page transition without mode='wait'",
    "layout_on_large_subtree": "layout used on a large/nested subtree",
    "stagger_out_of_range": "stagger interval outside the 0.05-0.10s range",
    "modal_without_a11y": "modal missing accessibility attributes",
    "no_viewport_once": "scroll reveal without viewport={{ once: true }}",
}
_ANTI_CHECKS = {
    "missing_animate_presence": _missing_animate_presence,
    "missing_exit": _missing_exit,
    "no_mode_wait": _no_mode_wait,
    "layout_on_large_subtree": _layout_on_large_subtree,
    "stagger_out_of_range": _stagger_out_of_range,
    "modal_without_a11y": _modal_without_a11y,
    "no_viewport_once": _no_viewport_once,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower()
    signals = {
        AREA_PRESENCE: ("animatepresence", "conditional render", "conditional", "exit behavior"),
        AREA_EXIT: ("exit animation", "exit", "enter and exit"),
        AREA_TRANSITION: ("page transition", "route transition", "mode wait", "transition"),
        AREA_LAYOUT: ("layout animation", "layoutid", "layout prop", "expanding card", "crossfade"),
        AREA_STAGGER: ("stagger", "list entrance", "stagger variant"),
        AREA_MODAL: ("modal", "dialog", "focus trap", "modal a11y"),
    }
    for area in (AREA_PRESENCE, AREA_EXIT, AREA_TRANSITION, AREA_LAYOUT, AREA_STAGGER, AREA_MODAL):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_PRESENCE


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_PRESENCE])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


def motion_patterns_patterns_animate_presence_decision(ok: bool) -> dict:
    """Decide the animate_presence decision.

    Grounded in the motion_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"animate_presence": bool, "reason": str}``.
    """
    if ok:
        return {"animate_presence": True, "reason": "Wrap every conditional render in AnimatePresence with a key"}
    return {"animate_presence": False, "reason": "the animate_presence idiom is not satisfied"}
def motion_patterns_patterns_exit_animations_decision(ok: bool) -> dict:
    """Decide the exit_animations decision.

    Grounded in the motion_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"exit_animations": bool, "reason": str}``.
    """
    if ok:
        return {"exit_animations": True, "reason": "Always define exit when defining initial + animate"}
    return {"exit_animations": False, "reason": "the exit_animations idiom is not satisfied"}
def motion_patterns_patterns_page_transitions_decision(ok: bool) -> dict:
    """Decide the page_transitions decision.

    Grounded in the motion_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"page_transitions": bool, "reason": str}``.
    """
    if ok:
        return {"page_transitions": True, "reason": "Use mode='wait' so enter starts only after exit completes"}
    return {"page_transitions": False, "reason": "the page_transitions idiom is not satisfied"}
def motion_patterns_patterns_layout_animations_decision(ok: bool) -> dict:
    """Decide the layout_animations decision.

    Grounded in the motion_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"layout_animations": bool, "reason": str}``.
    """
    if ok:
        return {"layout_animations": True, "reason": "Use layout only for small isolated shifts; large subtrees get transforms"}
    return {"layout_animations": False, "reason": "the layout_animations idiom is not satisfied"}
def motion_patterns_patterns_stagger_decision(ok: bool) -> dict:
    """Decide the stagger decision.

    Grounded in the motion_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"stagger": bool, "reason": str}``.
    """
    if ok:
        return {"stagger": True, "reason": "Keep the stagger interval between 0.05s and 0.10s"}
    return {"stagger": False, "reason": "the stagger idiom is not satisfied"}
def motion_patterns_patterns_modal_a11y_decision(ok: bool) -> dict:
    """Decide the modal_a11y decision.

    Grounded in the motion_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"modal_a11y": bool, "reason": str}``.
    """
    if ok:
        return {"modal_a11y": True, "reason": "Modals must include focus trap, Escape close, scroll lock, role=dialog"}
    return {"modal_a11y": False, "reason": "the modal_a11y idiom is not satisfied"}
def motion_patterns_patterns_anti_missing_animate_presence_decision(clean: bool) -> dict:
    """Decide the motion_patterns_patterns anti-missing_animate_presence decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: conditional render not wrapped in AnimatePresence"}
    return {"clean": False, "reason": "anti-pattern present: conditional render not wrapped in AnimatePresence"}
def motion_patterns_patterns_anti_missing_exit_decision(clean: bool) -> dict:
    """Decide the motion_patterns_patterns anti-missing_exit decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: animation with initial+animate but no exit prop"}
    return {"clean": False, "reason": "anti-pattern present: animation with initial+animate but no exit prop"}
def motion_patterns_patterns_anti_no_mode_wait_decision(clean: bool) -> dict:
    """Decide the motion_patterns_patterns anti-no_mode_wait decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: page transition without mode='wait'"}
    return {"clean": False, "reason": "anti-pattern present: page transition without mode='wait'"}
def motion_patterns_patterns_anti_layout_on_large_subtree_decision(clean: bool) -> dict:
    """Decide the motion_patterns_patterns anti-layout_on_large_subtree decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: layout used on a large/nested subtree"}
    return {"clean": False, "reason": "anti-pattern present: layout used on a large/nested subtree"}
def motion_patterns_patterns_anti_stagger_out_of_range_decision(clean: bool) -> dict:
    """Decide the motion_patterns_patterns anti-stagger_out_of_range decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: stagger interval outside the 0.05-0.10s range"}
    return {"clean": False, "reason": "anti-pattern present: stagger interval outside the 0.05-0.10s range"}
def motion_patterns_patterns_anti_modal_without_a11y_decision(clean: bool) -> dict:
    """Decide the motion_patterns_patterns anti-modal_without_a11y decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: modal missing accessibility attributes"}
    return {"clean": False, "reason": "anti-pattern present: modal missing accessibility attributes"}
def motion_patterns_patterns_anti_no_viewport_once_decision(clean: bool) -> dict:
    """Decide the motion_patterns_patterns anti-no_viewport_once decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: scroll reveal without viewport={{ once: true }}"}
    return {"clean": False, "reason": "anti-pattern present: scroll reveal without viewport={{ once: true }}"}


@dataclass(frozen=True)
class MotionPatternsReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_motion_patterns_code(code: str) -> MotionPatternsReview:
    area = classify_pattern_area(code)
    return MotionPatternsReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: MotionPatternsReview) -> str:
    lines = ["# Motion Patterns Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
