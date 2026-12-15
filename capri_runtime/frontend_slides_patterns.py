"""Frontend slides patterns core (S599).

Deterministic, stdlib-only model of ECC's `frontend-slides` skill:
creating stunning, animation-rich HTML presentations from scratch or by
converting PowerPoint files — zero-dependency self-contained decks with
viewport-fit enforcement, style discovery, density limits, validation,
and delivery. The adoptable deterministic core is the
**classification, idiom selection, anti-pattern detection, and
review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> slides area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (scroll in slide, generic gradient, density overflow,
  code scroll, fixed-height boxes, no validation);
* ``FrontendSlidesReview`` / ``review_frontend_slides_code(code)``
  -> a deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_MODE", "AREA_STYLE", "AREA_VIEWPORT", "AREA_DENSITY",
    "AREA_VALIDATE", "AREA_DELIVER",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "FrontendSlidesReview", "review_frontend_slides_code", "format_review",
"frontend_slides_patterns_mode_detection_decision", "frontend_slides_patterns_style_discovery_decision", "frontend_slides_patterns_viewport_fit_decision", "frontend_slides_patterns_density_limits_decision", "frontend_slides_patterns_validation_decision", "frontend_slides_patterns_delivery_decision", "frontend_slides_patterns_anti_scroll_in_slide_decision", "frontend_slides_patterns_anti_generic_gradient_decision", "frontend_slides_patterns_anti_density_overflow_decision", "frontend_slides_patterns_anti_code_scroll_decision", "frontend_slides_patterns_anti_fixed_height_boxes_decision", "frontend_slides_patterns_anti_no_validate_decision", ]

AREA_MODE = "mode_detection"
AREA_STYLE = "style_discovery"
AREA_VIEWPORT = "viewport_fit"
AREA_DENSITY = "density_limits"
AREA_VALIDATE = "validation"
AREA_DELIVER = "delivery"

PATTERN_AREAS: Dict[str, str] = {
    AREA_MODE: "Mode detection: new presentation, PPT conversion, or enhancement",
    AREA_STYLE: "Style discovery: visual exploration with single-slide previews, not abstract questionnaires",
    AREA_VIEWPORT: "Viewport fit: every slide fits one viewport with no internal scrolling",
    AREA_DENSITY: "Density limits: per-slide content maxima for title, content, grid, code, quote, and image",
    AREA_VALIDATE: "Validation: check the finished deck at 1920x1080, 1280x720, 768x1024, 375x667, 667x375",
    AREA_DELIVER: "Delivery: clean up previews, summarize path, preset, count, and customization points",
}

IDIOMS: Dict[str, str] = {
    AREA_MODE: "Detect the build mode and make the requested slide count explicit",
    AREA_STYLE: "Discover style through visual previews, not abstract choices",
    AREA_VIEWPORT: "Enforce viewport fit with clamp-scaled type and split overflow into slides",
    AREA_DENSITY: "Honor per-slide density maxima unless the user asks for denser",
    AREA_VALIDATE: "Validate the deck at every contract viewport before delivery",
    AREA_DELIVER: "Deliver with a summary of path, preset, count, and customization points",
}


def _scroll_in_slide(code: str) -> bool:
    return bool(re.search(r"(?i)(slide|viewport|scroll|overflow)", code)) and bool(
        re.search(r"(?i)(scroll.*inside.*slide|slide.*internal.*scroll|overflow.*in.*slide|scroll.*within.*slide)", code)
    ) and not bool(re.search(r"(?i)(slide.*fits.*viewport|no.*internal.*scroll)", code))


def _generic_gradient(code: str) -> bool:
    return bool(re.search(r"(?i)(gradient|purple|generic|template)", code)) and bool(
        re.search(r"(?i)(generic.*startup.*gradient|purple.*gradient.*deck|template.*looking.*deck|generic.*purple.*gradient|purple.*gradient.*default)", code)
    ) and not bool(re.search(r"(?i)(distinctive.*design|visual.*identity.*chosen)", code))


def _density_overflow(code: str) -> bool:
    return bool(re.search(r"(?i)(density|content|bullet|limit|slide)", code)) and bool(
        re.search(r"(?i)(density.*limit.*exceeded|content.*beyond.*density.*limits|too.*much.*content.*per.*slide|density.*overflow.*clipp|density.*overflow.*text)", code)
    ) and not bool(re.search(r"(?i)(density.*limits.*honored|content.*within.*limits)", code))


def _code_scroll(code: str) -> bool:
    return bool(re.search(r"(?i)(code|block|scroll|slide)", code)) and bool(
        re.search(r"(?i)(code.*block.*needs.*scroll|code.*block.*scrolls|code.*overflow.*slide|code.*scroll.*inside.*slide|code.*scrolls)", code)
    ) and not bool(re.search(r"(?i)(code.*block.*within.*limits|code.*fits.*slide)", code))


def _fixed_height_boxes(code: str) -> bool:
    return bool(re.search(r"(?i)(fixed.?height|box|short.*screen|break)", code)) and bool(
        re.search(r"(?i)(fixed.?height.*box.*breaks.*short.*screens|fixed.height.*content.*box|fixed.?height.*boxes?.*overflow)", code)
    ) and not bool(re.search(r"(?i)(flexible.*height.*used|box.*adapts)", code))


def _no_validate(code: str) -> bool:
    return bool(re.search(r"(?i)(validat|viewport|check|size)", code)) and bool(
        re.search(r"(?i)(no.*viewport.*validation|validation.*skipped|deck.*not.*validated|skip.*validation|validation.*skip(?:ped)?)", code)
    ) and not bool(re.search(r"(?i)(deck.*validated|viewport.*check.*run)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "scroll_in_slide": "Allowing content to scroll inside a slide instead of splitting into more slides",
    "generic_gradient": "Building a generic purple-gradient, template-looking deck with no visual identity",
    "density_overflow": "Putting more content per slide than the density limits allow",
    "code_scroll": "Including code blocks that need scrolling on a slide",
    "fixed_height_boxes": "Using fixed-height content boxes that break on short screens",
    "no_validate": "Delivering a deck without validating it at the contract viewports",
}

_ANTI_CHECKS = {
    "scroll_in_slide": _scroll_in_slide,
    "generic_gradient": _generic_gradient,
    "density_overflow": _density_overflow,
    "code_scroll": _code_scroll,
    "fixed_height_boxes": _fixed_height_boxes,
    "no_validate": _no_validate,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_MODE: ("mode", "new presentation", "conversion", "ppt", "enhancement"),
        AREA_STYLE: ("style", "preview", "aesthetic", "mood", "feeling", "preset"),
        AREA_VIEWPORT: ("viewport", "fit", "100vh", "100dvh", "clamp", "overflow"),
        AREA_DENSITY: ("density", "limit", "max", "bullet", "grid", "quote"),
        AREA_VALIDATE: ("validate", "check", "1920", "1280", "768", "375"),
        AREA_DELIVER: ("deliver", "handoff", "opener", "summarize", "cleanup"),
    }
    for area in (AREA_MODE, AREA_STYLE, AREA_VIEWPORT,
                 AREA_DENSITY, AREA_VALIDATE, AREA_DELIVER):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_MODE


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_MODE])


def detect_anti_pattern(code: str) -> Tuple[str, ...]:
    return tuple(
        name for name, check in _ANTI_CHECKS.items() if check(code)
    )


def frontend_slides_patterns_mode_detection_decision(ok: bool) -> dict:
    """Decide the mode_detection decision.

    Grounded in the frontend_slides_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"mode_detection": bool, "reason": str}``.
    """
    if ok:
        return {"mode_detection": True, "reason": "Detect the build mode and make the requested slide count explicit"}
    return {"mode_detection": False, "reason": "the mode_detection idiom is not satisfied"}
def frontend_slides_patterns_style_discovery_decision(ok: bool) -> dict:
    """Decide the style_discovery decision.

    Grounded in the frontend_slides_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"style_discovery": bool, "reason": str}``.
    """
    if ok:
        return {"style_discovery": True, "reason": "Discover style through visual previews, not abstract choices"}
    return {"style_discovery": False, "reason": "the style_discovery idiom is not satisfied"}
def frontend_slides_patterns_viewport_fit_decision(ok: bool) -> dict:
    """Decide the viewport_fit decision.

    Grounded in the frontend_slides_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"viewport_fit": bool, "reason": str}``.
    """
    if ok:
        return {"viewport_fit": True, "reason": "Enforce viewport fit with clamp-scaled type and split overflow into slides"}
    return {"viewport_fit": False, "reason": "the viewport_fit idiom is not satisfied"}
def frontend_slides_patterns_density_limits_decision(ok: bool) -> dict:
    """Decide the density_limits decision.

    Grounded in the frontend_slides_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"density_limits": bool, "reason": str}``.
    """
    if ok:
        return {"density_limits": True, "reason": "Honor per-slide density maxima unless the user asks for denser"}
    return {"density_limits": False, "reason": "the density_limits idiom is not satisfied"}
def frontend_slides_patterns_validation_decision(ok: bool) -> dict:
    """Decide the validation decision.

    Grounded in the frontend_slides_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"validation": bool, "reason": str}``.
    """
    if ok:
        return {"validation": True, "reason": "Validate the deck at every contract viewport before delivery"}
    return {"validation": False, "reason": "the validation idiom is not satisfied"}
def frontend_slides_patterns_delivery_decision(ok: bool) -> dict:
    """Decide the delivery decision.

    Grounded in the frontend_slides_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"delivery": bool, "reason": str}``.
    """
    if ok:
        return {"delivery": True, "reason": "Deliver with a summary of path, preset, count, and customization points"}
    return {"delivery": False, "reason": "the delivery idiom is not satisfied"}
def frontend_slides_patterns_anti_scroll_in_slide_decision(clean: bool) -> dict:
    """Decide the frontend_slides_patterns anti-scroll_in_slide decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Allowing content to scroll inside a slide instead of splitting into more slides"}
    return {"clean": False, "reason": "anti-pattern present: Allowing content to scroll inside a slide instead of splitting into more slides"}
def frontend_slides_patterns_anti_generic_gradient_decision(clean: bool) -> dict:
    """Decide the frontend_slides_patterns anti-generic_gradient decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Building a generic purple-gradient, template-looking deck with no visual identity"}
    return {"clean": False, "reason": "anti-pattern present: Building a generic purple-gradient, template-looking deck with no visual identity"}
def frontend_slides_patterns_anti_density_overflow_decision(clean: bool) -> dict:
    """Decide the frontend_slides_patterns anti-density_overflow decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Putting more content per slide than the density limits allow"}
    return {"clean": False, "reason": "anti-pattern present: Putting more content per slide than the density limits allow"}
def frontend_slides_patterns_anti_code_scroll_decision(clean: bool) -> dict:
    """Decide the frontend_slides_patterns anti-code_scroll decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Including code blocks that need scrolling on a slide"}
    return {"clean": False, "reason": "anti-pattern present: Including code blocks that need scrolling on a slide"}
def frontend_slides_patterns_anti_fixed_height_boxes_decision(clean: bool) -> dict:
    """Decide the frontend_slides_patterns anti-fixed_height_boxes decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Using fixed-height content boxes that break on short screens"}
    return {"clean": False, "reason": "anti-pattern present: Using fixed-height content boxes that break on short screens"}
def frontend_slides_patterns_anti_no_validate_decision(clean: bool) -> dict:
    """Decide the frontend_slides_patterns anti-no_validate decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Delivering a deck without validating it at the contract viewports"}
    return {"clean": False, "reason": "anti-pattern present: Delivering a deck without validating it at the contract viewports"}


@dataclass(frozen=True)
class FrontendSlidesReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_frontend_slides_code(code: str) -> FrontendSlidesReview:
    area = classify_pattern_area(code)
    return FrontendSlidesReview(
        area=area,
        anti_patterns=detect_anti_pattern(code),
        idiom=select_idiom(area),
    )


def format_review(review: FrontendSlidesReview) -> str:
    lines = [
        "# Frontend Slides Review",
        "",
        f"- area: {review.area}",
        f"- idiom: {review.idiom}",
        f"- anti-patterns: {', '.join(review.anti_patterns) if review.anti_patterns else 'none'}",
    ]
    return "\n".join(lines)
