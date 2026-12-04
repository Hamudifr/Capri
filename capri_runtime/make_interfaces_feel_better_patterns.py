"""Deterministic pattern rules for the make-interfaces-feel-better skill (S618).

Adopts the make-interfaces-feel-better ECC skill: concrete
design-engineering details — concentric radius, optical alignment,
shadows and borders, text wrapping, motion, and hit areas — that make
interfaces feel polished.
"""

import re
from dataclasses import dataclass
from typing import Dict, Tuple

__all__ = [
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "AREA_RADIUS", "AREA_ALIGNMENT", "AREA_SHADOWS", "AREA_WRAP",
    "AREA_MOTION", "AREA_HIT",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "MakeInterfacesFeelBetterReview", "review_make_interfaces_feel_better_code",
    "format_review",
"make_interfaces_feel_better_patterns_radius_alignment_decision", "make_interfaces_feel_better_patterns_optical_alignment_decision", "make_interfaces_feel_better_patterns_shadows_borders_decision", "make_interfaces_feel_better_patterns_text_wrapping_decision", "make_interfaces_feel_better_patterns_motion_design_decision", "make_interfaces_feel_better_patterns_hit_areas_decision", "make_interfaces_feel_better_patterns_anti_transition_all_decision", "make_interfaces_feel_better_patterns_anti_will_change_all_decision", "make_interfaces_feel_better_patterns_anti_radius_mismatch_decision", "make_interfaces_feel_better_patterns_anti_tabular_nums_missing_decision", "make_interfaces_feel_better_patterns_anti_hit_area_small_decision", "make_interfaces_feel_better_patterns_anti_outline_tinted_decision", ]

AREA_RADIUS = "radius_alignment"
AREA_ALIGNMENT = "optical_alignment"
AREA_SHADOWS = "shadows_borders"
AREA_WRAP = "text_wrapping"
AREA_MOTION = "motion_design"
AREA_HIT = "hit_areas"

PATTERN_AREAS: Dict[str, str] = {
    AREA_RADIUS: "Radius alignment: outer radius equals inner radius plus padding for nested rounded surfaces",
    AREA_ALIGNMENT: "Optical alignment: offset asymmetric icons and shapes for visual centering",
    AREA_SHADOWS: "Shadows and borders: borders for separation, layered shadows for depth",
    AREA_WRAP: "Text wrapping: balance headings, pretty-wrap body text, tabular-nums for numbers",
    AREA_MOTION: "Motion design: transitions for state changes, keyframes for one-shot sequences",
    AREA_HIT: "Hit areas: at least 40x40px, ideally 44x44px, without overlapping expanded areas",
}

IDIOMS: Dict[str, str] = {
    AREA_RADIUS: "Make the outer radius the inner radius plus padding for nested surfaces",
    AREA_ALIGNMENT: "Fix the SVG or adjust margins for optical centering of asymmetric icons",
    AREA_SHADOWS: "Use borders for separation and layered shadows for depth",
    AREA_WRAP: "Balance headings, pretty-wrap body text, and use tabular numerals for numbers",
    AREA_MOTION: "Transitions for state changes, keyframes only for staged one-shot sequences",
    AREA_HIT: "Expand small controls to at least a 40x40px hit area without overlap",
}


def _transition_all(code: str) -> bool:
    return bool(re.search(r"(?i)(transition|css)", code)) and bool(
        re.search(r"(?i)(transition.*:.*all|transition:\s*all)", code)
    ) and not bool(re.search(r"(?i)(transition-property|explicit.*transition.*props)", code))


def _will_change_all(code: str) -> bool:
    return bool(re.search(r"(?i)(will-change|css)", code)) and bool(
        re.search(r"(?i)(will-change.*:.*all|will-change:\s*all)", code)
    ) and not bool(re.search(r"(?i)(will-change.*transform|compositor.*props)", code))


def _radius_mismatch(code: str) -> bool:
    return bool(re.search(r"(?i)(radius|rounded|padding)", code)) and bool(
        re.search(r"(?i)(same.*radius.*parent.*child|radius.*ignores.*padding|radius.*mismatch)", code)
    ) and not bool(re.search(r"(?i)(radius.*accounts.*padding|concentric.*radius)", code))


def _tabular_nums_missing(code: str) -> bool:
    return bool(re.search(r"(?i)(number|counter|timer|price)", code)) and bool(
        re.search(r"(?i)(no.*tabular.*nums|numbers.*shift|tabular.*nums.*missing)", code)
    ) and not bool(re.search(r"(?i)(tabular-nums.*used|tabular.*numerals)", code))


def _hit_area_small(code: str) -> bool:
    return bool(re.search(r"(?i)(hit.*area|control|40)", code)) and bool(
        re.search(r"(?i)(hit.*area.*too.*small|below.*40.*px|no.*hit.*area.*expansion)", code)
    ) and not bool(re.search(r"(?i)(40x40.*hit|hit.*area.*expanded)", code))


def _outline_tinted(code: str) -> bool:
    return bool(re.search(r"(?i)(outline|image|border)", code)) and bool(
        re.search(r"(?i)(outline.*tinted.*brand|image.*outline.*brand.*palette)", code)
    ) and not bool(re.search(r"(?i)(neutral.*outline|outline.*neutral)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "transition_all": "`transition: all` is used instead of explicit transition properties",
    "will_change_all": "`will-change: all` is used instead of compositor-friendly properties",
    "radius_mismatch": "Nested rounded elements share the same radius instead of accounting for padding",
    "tabular_nums_missing": "Dynamic numbers shift because tabular numerals are not used",
    "hit_area_small": "Interactive controls have hit areas below 40x40px",
    "outline_tinted": "Image outlines are tinted with the brand palette instead of neutral alpha",
}

_ANTI_CHECKS = {
    "transition_all": _transition_all,
    "will_change_all": _will_change_all,
    "radius_mismatch": _radius_mismatch,
    "tabular_nums_missing": _tabular_nums_missing,
    "hit_area_small": _hit_area_small,
    "outline_tinted": _outline_tinted,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_RADIUS: ("radius", "rounded", "concentric", "padding"),
        AREA_ALIGNMENT: ("alignment", "optical", "centering", "icon"),
        AREA_SHADOWS: ("shadow", "border", "depth"),
        AREA_WRAP: ("wrap", "typography", "text", "tabular"),
        AREA_MOTION: ("motion", "transition", "animation", "keyframe"),
        AREA_HIT: ("hit area", "control", "40x40", "44x44"),
    }
    for area in (AREA_RADIUS, AREA_ALIGNMENT, AREA_SHADOWS, AREA_WRAP,
                 AREA_MOTION, AREA_HIT):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_RADIUS


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_RADIUS])


def detect_anti_pattern(code: str) -> Tuple[str, ...]:
    return tuple(
        name for name, check in _ANTI_CHECKS.items() if check(code)
    )


def make_interfaces_feel_better_patterns_radius_alignment_decision(ok: bool) -> dict:
    """Decide the radius_alignment decision.

    Grounded in the make_interfaces_feel_better_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"radius_alignment": bool, "reason": str}``.
    """
    if ok:
        return {"radius_alignment": True, "reason": "Make the outer radius the inner radius plus padding for nested surfaces"}
    return {"radius_alignment": False, "reason": "the radius_alignment idiom is not satisfied"}
def make_interfaces_feel_better_patterns_optical_alignment_decision(ok: bool) -> dict:
    """Decide the optical_alignment decision.

    Grounded in the make_interfaces_feel_better_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"optical_alignment": bool, "reason": str}``.
    """
    if ok:
        return {"optical_alignment": True, "reason": "Fix the SVG or adjust margins for optical centering of asymmetric icons"}
    return {"optical_alignment": False, "reason": "the optical_alignment idiom is not satisfied"}
def make_interfaces_feel_better_patterns_shadows_borders_decision(ok: bool) -> dict:
    """Decide the shadows_borders decision.

    Grounded in the make_interfaces_feel_better_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"shadows_borders": bool, "reason": str}``.
    """
    if ok:
        return {"shadows_borders": True, "reason": "Use borders for separation and layered shadows for depth"}
    return {"shadows_borders": False, "reason": "the shadows_borders idiom is not satisfied"}
def make_interfaces_feel_better_patterns_text_wrapping_decision(ok: bool) -> dict:
    """Decide the text_wrapping decision.

    Grounded in the make_interfaces_feel_better_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"text_wrapping": bool, "reason": str}``.
    """
    if ok:
        return {"text_wrapping": True, "reason": "Balance headings, pretty-wrap body text, and use tabular numerals for numbers"}
    return {"text_wrapping": False, "reason": "the text_wrapping idiom is not satisfied"}
def make_interfaces_feel_better_patterns_motion_design_decision(ok: bool) -> dict:
    """Decide the motion_design decision.

    Grounded in the make_interfaces_feel_better_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"motion_design": bool, "reason": str}``.
    """
    if ok:
        return {"motion_design": True, "reason": "Transitions for state changes, keyframes only for staged one-shot sequences"}
    return {"motion_design": False, "reason": "the motion_design idiom is not satisfied"}
def make_interfaces_feel_better_patterns_hit_areas_decision(ok: bool) -> dict:
    """Decide the hit_areas decision.

    Grounded in the make_interfaces_feel_better_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"hit_areas": bool, "reason": str}``.
    """
    if ok:
        return {"hit_areas": True, "reason": "Expand small controls to at least a 40x40px hit area without overlap"}
    return {"hit_areas": False, "reason": "the hit_areas idiom is not satisfied"}
def make_interfaces_feel_better_patterns_anti_transition_all_decision(clean: bool) -> dict:
    """Decide the make_interfaces_feel_better_patterns anti-transition_all decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: `transition: all` is used instead of explicit transition properties"}
    return {"clean": False, "reason": "anti-pattern present: `transition: all` is used instead of explicit transition properties"}
def make_interfaces_feel_better_patterns_anti_will_change_all_decision(clean: bool) -> dict:
    """Decide the make_interfaces_feel_better_patterns anti-will_change_all decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: `will-change: all` is used instead of compositor-friendly properties"}
    return {"clean": False, "reason": "anti-pattern present: `will-change: all` is used instead of compositor-friendly properties"}
def make_interfaces_feel_better_patterns_anti_radius_mismatch_decision(clean: bool) -> dict:
    """Decide the make_interfaces_feel_better_patterns anti-radius_mismatch decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Nested rounded elements share the same radius instead of accounting for padding"}
    return {"clean": False, "reason": "anti-pattern present: Nested rounded elements share the same radius instead of accounting for padding"}
def make_interfaces_feel_better_patterns_anti_tabular_nums_missing_decision(clean: bool) -> dict:
    """Decide the make_interfaces_feel_better_patterns anti-tabular_nums_missing decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Dynamic numbers shift because tabular numerals are not used"}
    return {"clean": False, "reason": "anti-pattern present: Dynamic numbers shift because tabular numerals are not used"}
def make_interfaces_feel_better_patterns_anti_hit_area_small_decision(clean: bool) -> dict:
    """Decide the make_interfaces_feel_better_patterns anti-hit_area_small decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Interactive controls have hit areas below 40x40px"}
    return {"clean": False, "reason": "anti-pattern present: Interactive controls have hit areas below 40x40px"}
def make_interfaces_feel_better_patterns_anti_outline_tinted_decision(clean: bool) -> dict:
    """Decide the make_interfaces_feel_better_patterns anti-outline_tinted decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Image outlines are tinted with the brand palette instead of neutral alpha"}
    return {"clean": False, "reason": "anti-pattern present: Image outlines are tinted with the brand palette instead of neutral alpha"}


@dataclass(frozen=True)
class MakeInterfacesFeelBetterReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_make_interfaces_feel_better_code(code: str) -> MakeInterfacesFeelBetterReview:
    area = classify_pattern_area(code)
    return MakeInterfacesFeelBetterReview(
        area=area,
        anti_patterns=detect_anti_pattern(code),
        idiom=select_idiom(area),
    )


def format_review(review: MakeInterfacesFeelBetterReview) -> str:
    lines = [
        "# Make Interfaces Feel Better Review",
        "",
        f"- area: {review.area}",
        f"- idiom: {review.idiom}",
        f"- anti-patterns: {', '.join(review.anti_patterns) if review.anti_patterns else 'none'}",
    ]
    return "\n".join(lines)
