"""Design system patterns core (S584).

Deterministic, stdlib-only model of ECC's `design-system` skill:
generating a design system from an existing codebase or auditing one
for visual consistency — extracting tokens (colors, typography,
spacing, shadows) into design-tokens.json and CSS custom properties
with DESIGN.md rationale and an interactive HTML preview, scoring the
UI across 10 dimensions, and flagging AI-slop patterns. The adoptable
deterministic core is the **classification, idiom selection,
anti-pattern detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> design area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (random hex, skipped audit, slop defaults, no preview,
  tokenless CSS, unexplained tokens);
* ``DesignSystemReview`` / ``review_design_system_code(code)``
  -> a deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_GENERATE", "AREA_TOKENS", "AREA_AUDIT", "AREA_SLOP",
    "AREA_PREVIEW", "AREA_RATIONALE",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "DesignSystemReview", "review_design_system_code", "format_review",
"design_system_patterns_generation_decision", "design_system_patterns_token_extraction_decision", "design_system_patterns_visual_audit_decision", "design_system_patterns_slop_detection_decision", "design_system_patterns_preview_decision", "design_system_patterns_token_rationale_decision", "design_system_patterns_anti_random_hex_decision", "design_system_patterns_anti_skipped_audit_decision", "design_system_patterns_anti_slop_defaults_decision", "design_system_patterns_anti_no_preview_decision", "design_system_patterns_anti_tokenless_css_decision", "design_system_patterns_anti_unexplained_tokens_decision", ]

AREA_GENERATE = "generation"
AREA_TOKENS = "token_extraction"
AREA_AUDIT = "visual_audit"
AREA_SLOP = "slop_detection"
AREA_PREVIEW = "preview"
AREA_RATIONALE = "token_rationale"

PATTERN_AREAS: Dict[str, str] = {
    AREA_GENERATE: "Generation: scan the codebase and generate a cohesive design system from existing patterns",
    AREA_TOKENS: "Token extraction: extract colors, typography, spacing, radius, shadows, and breakpoints into tokens",
    AREA_AUDIT: "Visual audit: score the UI across 10 dimensions with examples and fixes",
    AREA_SLOP: "Slop detection: flag generic AI-generated design patterns",
    AREA_PREVIEW: "Preview: build a self-contained interactive HTML preview of the token set",
    AREA_RATIONALE: "Rationale: document each token decision in DESIGN.md",
}

IDIOMS: Dict[str, str] = {
    AREA_GENERATE: "Generate the system from the codebase patterns, not from abstract choices",
    AREA_TOKENS: "Extract every token family into design-tokens.json and CSS custom properties",
    AREA_AUDIT: "Score each of the 10 audit dimensions with specific examples and file:line fixes",
    AREA_SLOP: "Flag generic AI-slop patterns explicitly instead of shipping them",
    AREA_PREVIEW: "Produce a self-contained interactive preview of the token set",
    AREA_RATIONALE: "Document the rationale behind every token decision in DESIGN.md",
}


def _random_hex(code: str) -> bool:
    return bool(re.search(r"(?i)(color|hex|palette)", code)) and bool(
        re.search(r"(?i)(random.*hex|arbitrary.*hex|hex.*not.*from.*palette|random.*color.*value)", code)
    ) and not bool(re.search(r"(?i)(palette.*used|token.*color.*applied)", code))


def _skipped_audit(code: str) -> bool:
    return bool(re.search(r"(?i)(audit|consistency|score|review)", code)) and bool(
        re.search(r"(?i)(audit.*skipped|no.*visual.*audit|consistency.*not.*scored)", code)
    ) and not bool(re.search(r"(?i)(audit.*scored|dimensions.*scored)", code))


def _slop_defaults(code: str) -> bool:
    return bool(re.search(r"(?i)(gradient|purple|blue|glass|morphism)", code)) and bool(
        re.search(r"(?i)(purple.*blue.*default|gratuitous.*gradient|glass.*morphism.*no.*purpose)", code)
    ) and not bool(re.search(r"(?i)(slop.*flagged|slop.*removed)", code))


def _no_preview(code: str) -> bool:
    return bool(re.search(r"(?i)(preview|html|token)", code)) and bool(
        re.search(r"(?i)(no.*preview.*built|preview.*omitted|token.*set.*without.*preview)", code)
    ) and not bool(re.search(r"(?i)(preview.*built|html.*preview.*created)", code))


def _tokenless_css(code: str) -> bool:
    return bool(re.search(r"(?i)(css|styling|style)", code)) and bool(
        re.search(r"(?i)(styling.*without.*tokens|css.*without.*design.*tokens|hardcoded.*style.*values)", code)
    ) and not bool(re.search(r"(?i)(css.*custom.*properties.*used|design.*tokens.*applied)", code))


def _unexplained_tokens(code: str) -> bool:
    return bool(re.search(r"(?i)(token|rationale|design.md)", code)) and bool(
        re.search(r"(?i)(tokens.*without.*rationale|rationale.*not.*documented|no.*design.md.*rationale)", code)
    ) and not bool(re.search(r"(?i)(rationale.*documented|design.md.*written)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "random_hex": "Using random or arbitrary hex color values instead of the extracted palette",
    "skipped_audit": "Shipping a visual audit without scoring the UI dimensions",
    "slop_defaults": "Defaulting to purple-to-blue gradients and glass-morphism slop patterns",
    "no_preview": "Generating a token set without a self-contained interactive preview",
    "tokenless_css": "Writing styling with hardcoded values instead of design tokens or CSS custom properties",
    "unexplained_tokens": "Defining tokens without documenting the rationale in DESIGN.md",
}

_ANTI_CHECKS = {
    "random_hex": _random_hex,
    "skipped_audit": _skipped_audit,
    "slop_defaults": _slop_defaults,
    "no_preview": _no_preview,
    "tokenless_css": _tokenless_css,
    "unexplained_tokens": _unexplained_tokens,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_GENERATE: ("generate", "generat", "scan", "cohesive"),
        AREA_TOKENS: ("token", "extract", "colors", "typography", "spacing", "radius"),
        AREA_AUDIT: ("audit", "score", "dimension", "consistency"),
        AREA_SLOP: ("slop", "ai-generated", "pattern", "flag"),
        AREA_PREVIEW: ("preview", "html", "interactive"),
        AREA_RATIONALE: ("rationale", "design.md", "document", "decision"),
    }
    for area in (AREA_GENERATE, AREA_TOKENS, AREA_AUDIT,
                 AREA_SLOP, AREA_PREVIEW, AREA_RATIONALE):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_GENERATE


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_GENERATE])


def detect_anti_pattern(code: str) -> Tuple[str, ...]:
    return tuple(
        name for name, check in _ANTI_CHECKS.items() if check(code)
    )


def design_system_patterns_generation_decision(ok: bool) -> dict:
    """Decide the generation decision.

    Grounded in the design_system_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"generation": bool, "reason": str}``.
    """
    if ok:
        return {"generation": True, "reason": "Generate the system from the codebase patterns, not from abstract choices"}
    return {"generation": False, "reason": "the generation idiom is not satisfied"}
def design_system_patterns_token_extraction_decision(ok: bool) -> dict:
    """Decide the token_extraction decision.

    Grounded in the design_system_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"token_extraction": bool, "reason": str}``.
    """
    if ok:
        return {"token_extraction": True, "reason": "Extract every token family into design-tokens.json and CSS custom properties"}
    return {"token_extraction": False, "reason": "the token_extraction idiom is not satisfied"}
def design_system_patterns_visual_audit_decision(ok: bool) -> dict:
    """Decide the visual_audit decision.

    Grounded in the design_system_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"visual_audit": bool, "reason": str}``.
    """
    if ok:
        return {"visual_audit": True, "reason": "Score each of the 10 audit dimensions with specific examples and file:line fixes"}
    return {"visual_audit": False, "reason": "the visual_audit idiom is not satisfied"}
def design_system_patterns_slop_detection_decision(ok: bool) -> dict:
    """Decide the slop_detection decision.

    Grounded in the design_system_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"slop_detection": bool, "reason": str}``.
    """
    if ok:
        return {"slop_detection": True, "reason": "Flag generic AI-slop patterns explicitly instead of shipping them"}
    return {"slop_detection": False, "reason": "the slop_detection idiom is not satisfied"}
def design_system_patterns_preview_decision(ok: bool) -> dict:
    """Decide the preview decision.

    Grounded in the design_system_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"preview": bool, "reason": str}``.
    """
    if ok:
        return {"preview": True, "reason": "Produce a self-contained interactive preview of the token set"}
    return {"preview": False, "reason": "the preview idiom is not satisfied"}
def design_system_patterns_token_rationale_decision(ok: bool) -> dict:
    """Decide the token_rationale decision.

    Grounded in the design_system_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"token_rationale": bool, "reason": str}``.
    """
    if ok:
        return {"token_rationale": True, "reason": "Document the rationale behind every token decision in DESIGN.md"}
    return {"token_rationale": False, "reason": "the token_rationale idiom is not satisfied"}
def design_system_patterns_anti_random_hex_decision(clean: bool) -> dict:
    """Decide the design_system_patterns anti-random_hex decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Using random or arbitrary hex color values instead of the extracted palette"}
    return {"clean": False, "reason": "anti-pattern present: Using random or arbitrary hex color values instead of the extracted palette"}
def design_system_patterns_anti_skipped_audit_decision(clean: bool) -> dict:
    """Decide the design_system_patterns anti-skipped_audit decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Shipping a visual audit without scoring the UI dimensions"}
    return {"clean": False, "reason": "anti-pattern present: Shipping a visual audit without scoring the UI dimensions"}
def design_system_patterns_anti_slop_defaults_decision(clean: bool) -> dict:
    """Decide the design_system_patterns anti-slop_defaults decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Defaulting to purple-to-blue gradients and glass-morphism slop patterns"}
    return {"clean": False, "reason": "anti-pattern present: Defaulting to purple-to-blue gradients and glass-morphism slop patterns"}
def design_system_patterns_anti_no_preview_decision(clean: bool) -> dict:
    """Decide the design_system_patterns anti-no_preview decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Generating a token set without a self-contained interactive preview"}
    return {"clean": False, "reason": "anti-pattern present: Generating a token set without a self-contained interactive preview"}
def design_system_patterns_anti_tokenless_css_decision(clean: bool) -> dict:
    """Decide the design_system_patterns anti-tokenless_css decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Writing styling with hardcoded values instead of design tokens or CSS custom properties"}
    return {"clean": False, "reason": "anti-pattern present: Writing styling with hardcoded values instead of design tokens or CSS custom properties"}
def design_system_patterns_anti_unexplained_tokens_decision(clean: bool) -> dict:
    """Decide the design_system_patterns anti-unexplained_tokens decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Defining tokens without documenting the rationale in DESIGN.md"}
    return {"clean": False, "reason": "anti-pattern present: Defining tokens without documenting the rationale in DESIGN.md"}


@dataclass(frozen=True)
class DesignSystemReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_design_system_code(code: str) -> DesignSystemReview:
    area = classify_pattern_area(code)
    return DesignSystemReview(
        area=area,
        anti_patterns=detect_anti_pattern(code),
        idiom=select_idiom(area),
    )


def format_review(review: DesignSystemReview) -> str:
    lines = [
        "# Design System Review",
        "",
        f"- area: {review.area}",
        f"- idiom: {review.idiom}",
        f"- anti-patterns: {', '.join(review.anti_patterns) if review.anti_patterns else 'none'}",
    ]
    return "\n".join(lines)
