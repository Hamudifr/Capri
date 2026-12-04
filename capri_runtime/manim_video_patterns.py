"""Deterministic pattern rules for the manim-video skill (S619).

Adopts the manim-video ECC skill: building reusable Manim explainers for
technical concepts with scene planning, smoke-test rendering, and clean
handoff to the wider video stack.
"""

import re
from dataclasses import dataclass
from typing import Dict, Tuple

__all__ = [
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "AREA_THESIS", "AREA_PLANNING", "AREA_OUTLINE", "AREA_RENDER",
    "AREA_CONVENTIONS", "AREA_HANDOFF",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "ManimVideoReview", "review_manim_video_code", "format_review",
"manim_video_patterns_thesis_definition_decision", "manim_video_patterns_scene_planning_decision", "manim_video_patterns_outline_first_decision", "manim_video_patterns_smoke_render_decision", "manim_video_patterns_render_conventions_decision", "manim_video_patterns_handoff_decision", "manim_video_patterns_anti_diagram_overstuffed_decision", "manim_video_patterns_anti_motion_without_meaning_decision", "manim_video_patterns_anti_quality_first_decision", "manim_video_patterns_anti_vertical_default_decision", "manim_video_patterns_anti_thumbnail_skipped_decision", "manim_video_patterns_anti_code_before_outline_decision", ]

AREA_THESIS = "thesis_definition"
AREA_PLANNING = "scene_planning"
AREA_OUTLINE = "outline_first"
AREA_RENDER = "smoke_render"
AREA_CONVENTIONS = "render_conventions"
AREA_HANDOFF = "handoff"

PATTERN_AREAS: Dict[str, str] = {
    AREA_THESIS: "Thesis definition: state the core visual thesis in one sentence",
    AREA_PLANNING: "Scene planning: break the concept into 3-6 scenes, each proving one thing",
    AREA_OUTLINE: "Outline first: write the scene outline before writing Manim code",
    AREA_RENDER: "Smoke render: render the smallest working version first at low quality",
    AREA_CONVENTIONS: "Render conventions: 16:9 default, quality after composition is stable, thumbnail frame",
    AREA_HANDOFF: "Handoff: pass to the wider video stack only when it adds value",
}

IDIOMS: Dict[str, str] = {
    AREA_THESIS: "Define the core visual thesis in one sentence before planning scenes",
    AREA_PLANNING: "Break the concept into 3-6 scenes where each scene proves one thing",
    AREA_OUTLINE: "Write the scene outline before writing any Manim code",
    AREA_RENDER: "Render the smallest working version at low quality first",
    AREA_CONVENTIONS: "Default to 16:9, raise quality only after composition is stable, export a thumbnail",
    AREA_HANDOFF: "Hand off to the wider video stack only when it adds value",
}


def _diagram_overstuffed(code: str) -> bool:
    return bool(re.search(r"(?i)(diagram|scene|content)", code)) and bool(
        re.search(r"(?i)(overstuffed.*diagram|too.*much.*content.*per.*scene|cluttered.*scene)", code)
    ) and not bool(re.search(r"(?i)(scene.*limited|content.*trimmed)", code))


def _motion_without_meaning(code: str) -> bool:
    return bool(re.search(r"(?i)(motion|animat|move)", code)) and bool(
        re.search(r"(?i)(motion.*without.*meaning|movement.*to.*keep.*screen.*busy|motion.*decorative)", code)
    ) and not bool(re.search(r"(?i)(motion.*explains.*state|motion.*purposeful)", code))


def _quality_first(code: str) -> bool:
    return bool(re.search(r"(?i)(render|quality)", code)) and bool(
        re.search(r"(?i)(full.*quality.*first|high.*quality.*before.*composition|quality.*before.*smoke)", code)
    ) and not bool(re.search(r"(?i)(smoke.*test.*first|low.*quality.*first)", code))


def _vertical_default(code: str) -> bool:
    return bool(re.search(r"(?i)(aspect|vertical|16:9)", code)) and bool(
        re.search(r"(?i)(vertical.*by.*default|aspect.*default.*vertical)", code)
    ) and not bool(re.search(r"(?i)(16:9.*default|landscape.*default)", code))


def _thumbnail_skipped(code: str) -> bool:
    return bool(re.search(r"(?i)(thumbnail|poster|frame)", code)) and bool(
        re.search(r"(?i)(thumbnail.*skipped|no.*poster.*frame|thumbnail.*missing)", code)
    ) and not bool(re.search(r"(?i)(thumbnail.*exported|poster.*frame.*captured)", code))


def _code_before_outline(code: str) -> bool:
    return bool(re.search(r"(?i)(code|outline|scene)", code)) and bool(
        re.search(r"(?i)(code.*before.*outline|manim.*code.*first|scene.*code.*before.*plan)", code)
    ) and not bool(re.search(r"(?i)(outline.*first|outline.*before.*code)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "diagram_overstuffed": "Diagrams are overstuffed with content instead of using progressive reveal",
    "motion_without_meaning": "Motion is decorative instead of explaining state changes",
    "quality_first": "Full-quality renders happen before composition and timing are stable",
    "vertical_default": "Vertical format is used by default instead of 16:9 landscape",
    "thumbnail_skipped": "The thumbnail or poster frame is not exported",
    "code_before_outline": "Manim code is written before the scene outline",
}

_ANTI_CHECKS = {
    "diagram_overstuffed": _diagram_overstuffed,
    "motion_without_meaning": _motion_without_meaning,
    "quality_first": _quality_first,
    "vertical_default": _vertical_default,
    "thumbnail_skipped": _thumbnail_skipped,
    "code_before_outline": _code_before_outline,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_THESIS: ("thesis", "concept", "visual"),
        AREA_PLANNING: ("scene", "plan", "break.*concept"),
        AREA_OUTLINE: ("outline", "storyboard"),
        AREA_RENDER: ("render", "smoke", "low quality"),
        AREA_CONVENTIONS: ("16:9", "aspect", "thumbnail", "quality"),
        AREA_HANDOFF: ("handoff", "hand off", "stack"),
    }
    for area in (AREA_THESIS, AREA_PLANNING, AREA_OUTLINE, AREA_RENDER,
                 AREA_CONVENTIONS, AREA_HANDOFF):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_THESIS


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_THESIS])


def detect_anti_pattern(code: str) -> Tuple[str, ...]:
    return tuple(
        name for name, check in _ANTI_CHECKS.items() if check(code)
    )


def manim_video_patterns_thesis_definition_decision(ok: bool) -> dict:
    """Decide the thesis_definition decision.

    Grounded in the manim_video_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"thesis_definition": bool, "reason": str}``.
    """
    if ok:
        return {"thesis_definition": True, "reason": "Define the core visual thesis in one sentence before planning scenes"}
    return {"thesis_definition": False, "reason": "the thesis_definition idiom is not satisfied"}
def manim_video_patterns_scene_planning_decision(ok: bool) -> dict:
    """Decide the scene_planning decision.

    Grounded in the manim_video_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"scene_planning": bool, "reason": str}``.
    """
    if ok:
        return {"scene_planning": True, "reason": "Break the concept into 3-6 scenes where each scene proves one thing"}
    return {"scene_planning": False, "reason": "the scene_planning idiom is not satisfied"}
def manim_video_patterns_outline_first_decision(ok: bool) -> dict:
    """Decide the outline_first decision.

    Grounded in the manim_video_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"outline_first": bool, "reason": str}``.
    """
    if ok:
        return {"outline_first": True, "reason": "Write the scene outline before writing any Manim code"}
    return {"outline_first": False, "reason": "the outline_first idiom is not satisfied"}
def manim_video_patterns_smoke_render_decision(ok: bool) -> dict:
    """Decide the smoke_render decision.

    Grounded in the manim_video_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"smoke_render": bool, "reason": str}``.
    """
    if ok:
        return {"smoke_render": True, "reason": "Render the smallest working version at low quality first"}
    return {"smoke_render": False, "reason": "the smoke_render idiom is not satisfied"}
def manim_video_patterns_render_conventions_decision(ok: bool) -> dict:
    """Decide the render_conventions decision.

    Grounded in the manim_video_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"render_conventions": bool, "reason": str}``.
    """
    if ok:
        return {"render_conventions": True, "reason": "Default to 16:9, raise quality only after composition is stable, export a thumbnail"}
    return {"render_conventions": False, "reason": "the render_conventions idiom is not satisfied"}
def manim_video_patterns_handoff_decision(ok: bool) -> dict:
    """Decide the handoff decision.

    Grounded in the manim_video_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"handoff": bool, "reason": str}``.
    """
    if ok:
        return {"handoff": True, "reason": "Hand off to the wider video stack only when it adds value"}
    return {"handoff": False, "reason": "the handoff idiom is not satisfied"}
def manim_video_patterns_anti_diagram_overstuffed_decision(clean: bool) -> dict:
    """Decide the manim_video_patterns anti-diagram_overstuffed decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Diagrams are overstuffed with content instead of using progressive reveal"}
    return {"clean": False, "reason": "anti-pattern present: Diagrams are overstuffed with content instead of using progressive reveal"}
def manim_video_patterns_anti_motion_without_meaning_decision(clean: bool) -> dict:
    """Decide the manim_video_patterns anti-motion_without_meaning decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Motion is decorative instead of explaining state changes"}
    return {"clean": False, "reason": "anti-pattern present: Motion is decorative instead of explaining state changes"}
def manim_video_patterns_anti_quality_first_decision(clean: bool) -> dict:
    """Decide the manim_video_patterns anti-quality_first decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Full-quality renders happen before composition and timing are stable"}
    return {"clean": False, "reason": "anti-pattern present: Full-quality renders happen before composition and timing are stable"}
def manim_video_patterns_anti_vertical_default_decision(clean: bool) -> dict:
    """Decide the manim_video_patterns anti-vertical_default decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Vertical format is used by default instead of 16:9 landscape"}
    return {"clean": False, "reason": "anti-pattern present: Vertical format is used by default instead of 16:9 landscape"}
def manim_video_patterns_anti_thumbnail_skipped_decision(clean: bool) -> dict:
    """Decide the manim_video_patterns anti-thumbnail_skipped decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: The thumbnail or poster frame is not exported"}
    return {"clean": False, "reason": "anti-pattern present: The thumbnail or poster frame is not exported"}
def manim_video_patterns_anti_code_before_outline_decision(clean: bool) -> dict:
    """Decide the manim_video_patterns anti-code_before_outline decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Manim code is written before the scene outline"}
    return {"clean": False, "reason": "anti-pattern present: Manim code is written before the scene outline"}


@dataclass(frozen=True)
class ManimVideoReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_manim_video_code(code: str) -> ManimVideoReview:
    area = classify_pattern_area(code)
    return ManimVideoReview(
        area=area,
        anti_patterns=detect_anti_pattern(code),
        idiom=select_idiom(area),
    )


def format_review(review: ManimVideoReview) -> str:
    lines = [
        "# Manim Video Review",
        "",
        f"- area: {review.area}",
        f"- idiom: {review.idiom}",
        f"- anti-patterns: {', '.join(review.anti_patterns) if review.anti_patterns else 'none'}",
    ]
    return "\n".join(lines)
