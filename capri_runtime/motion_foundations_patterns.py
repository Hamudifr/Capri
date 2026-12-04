"""Motion foundations patterns core (S467).

Deterministic, stdlib-only model of ECC's `motion-foundations` skill:
the base layer of the motion system for React/Next.js using
motion/react — motion tokens, spring presets, performance rules, device
adaptation, accessibility enforcement, and SSR safety. The adoptable
deterministic core is the **classification, idiom selection,
anti-pattern detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> motion
  foundation area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended rule;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (framer-motion import, initial mismatch, animating
  layout, hardcoded durations, inline springs, missing "use client",
  window at module level);
* ``MotionFoundationsReview`` / ``review_motion_foundations_code(code)``
  -> a deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_TOKENS", "AREA_SPRINGS", "AREA_PERF", "AREA_A11Y", "AREA_SSR",
    "AREA_GATES", "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "MotionFoundationsReview", "review_motion_foundations_code",
    "format_review",
"motion_foundations_patterns_motion_tokens_decision", "motion_foundations_patterns_spring_presets_decision", "motion_foundations_patterns_performance_rules_decision", "motion_foundations_patterns_accessibility_decision", "motion_foundations_patterns_ssr_safety_decision", "motion_foundations_patterns_animation_gates_decision", "motion_foundations_patterns_anti_framer_motion_import_decision", "motion_foundations_patterns_anti_initial_mismatch_decision", "motion_foundations_patterns_anti_animating_layout_decision", "motion_foundations_patterns_anti_hardcoded_durations_decision", "motion_foundations_patterns_anti_inline_springs_decision", "motion_foundations_patterns_anti_missing_use_client_decision", "motion_foundations_patterns_anti_window_at_module_level_decision", ]

AREA_TOKENS = "motion_tokens"
AREA_SPRINGS = "spring_presets"
AREA_PERF = "performance_rules"
AREA_A11Y = "accessibility"
AREA_SSR = "ssr_safety"
AREA_GATES = "animation_gates"

PATTERN_AREAS: Dict[str, str] = {
    AREA_TOKENS: "Motion tokens (duration, easing, distance, scale)",
    AREA_SPRINGS: "Spring preset map (5 named configs)",
    AREA_PERF: "Performance and device-adaptation rules",
    AREA_A11Y: "Accessibility enforcement (prefers-reduced-motion)",
    AREA_SSR: "SSR-safe initial states with zero hydration warnings",
    AREA_GATES: "shouldAnimate() gate and when to disable animation",
}

IDIOMS: Dict[str, str] = {
    AREA_TOKENS: "Define all duration/easing/distance/scale values in motionTokens",
    AREA_SPRINGS: "Define all spring configs in the shared springs map",
    AREA_PERF: "Responsiveness outranks smoothness; 60fps must not cause input delay",
    AREA_A11Y: "Reduced motion overrides everything; opacity-only fades at <=0.2s",
    AREA_SSR: "Match initial props to server output; guard window/navigator",
    AREA_GATES: "Gate animation with shouldAnimate() and disable when non-essential",
}


def _framer_motion_import(code: str) -> bool:
    return bool(re.search(r"(?i)from\s+['\"]framer-motion['\"]|import\s+.*framer-motion", code))


def _initial_mismatch(code: str) -> bool:
    return bool(re.search(r"(?i)initial\s*=", code)) and bool(
        re.search(r"(?i)(opacity:\s*0|transform|translate)", code)
    ) and not bool(re.search(r"(?i)(match.*server|server.*match|same.*initial)", code))


def _animating_layout(code: str) -> bool:
    return bool(re.search(r"(?i)animate\s*=\s*\{[^}]*(width|height|top|left|margin|padding)", code))


def _hardcoded_durations(code: str) -> bool:
    return bool(re.search(r"(?i)(duration|transition|time)\s*[:=]\s*['\"]?\d+(\.\d+)?['\"]?\s*[,}]", code)) and bool(
        re.search(r"(?i)(motion|animate|transition)", code)
    ) and not bool(re.search(r"(?i)(motionTokens|tokens)", code))


def _inline_springs(code: str) -> bool:
    return bool(re.search(r"(?i)(stiffness|damping)\s*[:=]", code)) and not bool(
        re.search(r"(?i)(springs\.|springs\[|from.*springs)", code)
    )


def _missing_use_client(code: str) -> bool:
    return bool(re.search(r"(?i)from\s+['\"]motion/react['\"]|import\s+.*motion/react", code)) and not bool(
        re.search(r"(?m)^\s*['\"]use client['\"]", code)
    )


def _window_at_module_level(code: str) -> bool:
    return bool(re.search(r"(?m)^(?!\s*(//|import|export|const\s+motionTokens)).*(window\.|navigator\.)[^;]*;\s*$", code)) and not bool(
        re.search(r"(?i)typeof window|typeof navigator", code)
    )


ANTI_PATTERNS: Dict[str, str] = {
    "framer_motion_import": "import from framer-motion instead of motion/react",
    "initial_mismatch": "initial prop does not match server-rendered output",
    "animating_layout": "layout properties animated instead of transform/opacity",
    "hardcoded_durations": "hardcoded duration/easing instead of motionTokens",
    "inline_springs": "inline stiffness/damping instead of the springs map",
    "missing_use_client": "motion/react import without a 'use client' directive",
    "window_at_module_level": "window/navigator read at module level without a guard",
}
_ANTI_CHECKS = {
    "framer_motion_import": _framer_motion_import,
    "initial_mismatch": _initial_mismatch,
    "animating_layout": _animating_layout,
    "hardcoded_durations": _hardcoded_durations,
    "inline_springs": _inline_springs,
    "missing_use_client": _missing_use_client,
    "window_at_module_level": _window_at_module_level,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower()
    signals = {
        AREA_TOKENS: ("motion token", "tokens", "duration", "easing", "motionTokens"),
        AREA_SPRINGS: ("spring preset", "springs", "spring config", "stiffness", "damping"),
        AREA_PERF: ("performance", "device adaptation", "60 fps", "responsiveness"),
        AREA_A11Y: ("accessibility", "prefers-reduced-motion", "reduced motion", "useReducedMotion"),
        AREA_SSR: ("ssr", "ssr safety", "hydration", "server output"),
        AREA_GATES: ("shouldAnimate", "animation gate", "disable animation", "gate"),
    }
    for area in (AREA_TOKENS, AREA_SPRINGS, AREA_PERF, AREA_A11Y, AREA_SSR, AREA_GATES):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_TOKENS


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_TOKENS])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


def motion_foundations_patterns_motion_tokens_decision(ok: bool) -> dict:
    """Decide the motion_tokens decision.

    Grounded in the motion_foundations_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"motion_tokens": bool, "reason": str}``.
    """
    if ok:
        return {"motion_tokens": True, "reason": "Define all duration/easing/distance/scale values in motionTokens"}
    return {"motion_tokens": False, "reason": "the motion_tokens idiom is not satisfied"}
def motion_foundations_patterns_spring_presets_decision(ok: bool) -> dict:
    """Decide the spring_presets decision.

    Grounded in the motion_foundations_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"spring_presets": bool, "reason": str}``.
    """
    if ok:
        return {"spring_presets": True, "reason": "Define all spring configs in the shared springs map"}
    return {"spring_presets": False, "reason": "the spring_presets idiom is not satisfied"}
def motion_foundations_patterns_performance_rules_decision(ok: bool) -> dict:
    """Decide the performance_rules decision.

    Grounded in the motion_foundations_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"performance_rules": bool, "reason": str}``.
    """
    if ok:
        return {"performance_rules": True, "reason": "Responsiveness outranks smoothness; 60fps must not cause input delay"}
    return {"performance_rules": False, "reason": "the performance_rules idiom is not satisfied"}
def motion_foundations_patterns_accessibility_decision(ok: bool) -> dict:
    """Decide the accessibility decision.

    Grounded in the motion_foundations_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"accessibility": bool, "reason": str}``.
    """
    if ok:
        return {"accessibility": True, "reason": "Reduced motion overrides everything; opacity-only fades at <=0.2s"}
    return {"accessibility": False, "reason": "the accessibility idiom is not satisfied"}
def motion_foundations_patterns_ssr_safety_decision(ok: bool) -> dict:
    """Decide the ssr_safety decision.

    Grounded in the motion_foundations_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"ssr_safety": bool, "reason": str}``.
    """
    if ok:
        return {"ssr_safety": True, "reason": "Match initial props to server output; guard window/navigator"}
    return {"ssr_safety": False, "reason": "the ssr_safety idiom is not satisfied"}
def motion_foundations_patterns_animation_gates_decision(ok: bool) -> dict:
    """Decide the animation_gates decision.

    Grounded in the motion_foundations_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"animation_gates": bool, "reason": str}``.
    """
    if ok:
        return {"animation_gates": True, "reason": "Gate animation with shouldAnimate() and disable when non-essential"}
    return {"animation_gates": False, "reason": "the animation_gates idiom is not satisfied"}
def motion_foundations_patterns_anti_framer_motion_import_decision(clean: bool) -> dict:
    """Decide the motion_foundations_patterns anti-framer_motion_import decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: import from framer-motion instead of motion/react"}
    return {"clean": False, "reason": "anti-pattern present: import from framer-motion instead of motion/react"}
def motion_foundations_patterns_anti_initial_mismatch_decision(clean: bool) -> dict:
    """Decide the motion_foundations_patterns anti-initial_mismatch decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: initial prop does not match server-rendered output"}
    return {"clean": False, "reason": "anti-pattern present: initial prop does not match server-rendered output"}
def motion_foundations_patterns_anti_animating_layout_decision(clean: bool) -> dict:
    """Decide the motion_foundations_patterns anti-animating_layout decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: layout properties animated instead of transform/opacity"}
    return {"clean": False, "reason": "anti-pattern present: layout properties animated instead of transform/opacity"}
def motion_foundations_patterns_anti_hardcoded_durations_decision(clean: bool) -> dict:
    """Decide the motion_foundations_patterns anti-hardcoded_durations decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: hardcoded duration/easing instead of motionTokens"}
    return {"clean": False, "reason": "anti-pattern present: hardcoded duration/easing instead of motionTokens"}
def motion_foundations_patterns_anti_inline_springs_decision(clean: bool) -> dict:
    """Decide the motion_foundations_patterns anti-inline_springs decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: inline stiffness/damping instead of the springs map"}
    return {"clean": False, "reason": "anti-pattern present: inline stiffness/damping instead of the springs map"}
def motion_foundations_patterns_anti_missing_use_client_decision(clean: bool) -> dict:
    """Decide the motion_foundations_patterns anti-missing_use_client decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: motion/react import without a 'use client' directive"}
    return {"clean": False, "reason": "anti-pattern present: motion/react import without a 'use client' directive"}
def motion_foundations_patterns_anti_window_at_module_level_decision(clean: bool) -> dict:
    """Decide the motion_foundations_patterns anti-window_at_module_level decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: window/navigator read at module level without a guard"}
    return {"clean": False, "reason": "anti-pattern present: window/navigator read at module level without a guard"}


@dataclass(frozen=True)
class MotionFoundationsReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_motion_foundations_code(code: str) -> MotionFoundationsReview:
    area = classify_pattern_area(code)
    return MotionFoundationsReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: MotionFoundationsReview) -> str:
    lines = ["# Motion Foundations Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
