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
]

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
