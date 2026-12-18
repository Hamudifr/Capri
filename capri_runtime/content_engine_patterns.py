"""Content Engine patterns core (S669).

Deterministic, stdlib-only model of ECC's `content-engine` skill: an AI content engine that builds platform-native drafts from source material, a real voice profile, and a quality gate The adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented anti-patterns
  (generic_formula, platform_slop, hype_language, engagement_bait, duplicate_copy, unearned_cta);
* ``ContentEngineReview`` / ``review_content_engine_code(code)`` -> a deterministic review;
  ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
"AREA_SOURCE", "AREA_VOICE", "AREA_FORMAT", "AREA_STRIP", "AREA_GATE", "AREA_DELIVER",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "ContentEngineReview", "review_content_engine_code", "format_review",
"content_engine_patterns_identify_source_decision", "content_engine_patterns_voice_profile_decision", "content_engine_patterns_adapt_format_decision", "content_engine_patterns_strip_filler_decision", "content_engine_patterns_quality_gate_decision", "content_engine_patterns_deliver_drafts_decision", "content_engine_patterns_anti_generic_formula_decision", "content_engine_patterns_anti_platform_slop_decision", "content_engine_patterns_anti_hype_language_decision", "content_engine_patterns_anti_engagement_bait_decision", "content_engine_patterns_anti_duplicate_copy_decision", "content_engine_patterns_anti_unearned_cta_decision", ]

AREA_SOURCE = "identify_source"
AREA_VOICE = "voice_profile"
AREA_FORMAT = "adapt_format"
AREA_STRIP = "strip_filler"
AREA_GATE = "quality_gate"
AREA_DELIVER = "deliver_drafts"

PATTERN_AREAS: Dict[str, str] = {
    AREA_SOURCE: 'Identify source: identify the source material before drafting',
    AREA_VOICE: 'Voice profile: build a voice profile from real examples',
    AREA_FORMAT: 'Adapt format: adapt the format for each platform',
    AREA_STRIP: 'Strip filler: strip platform-shaped filler and slop',
    AREA_GATE: 'Quality gate: run the quality gate before delivering',
    AREA_DELIVER: 'Deliver drafts: return platform-native drafts with a core angle',
}

IDIOMS: Dict[str, str] = {
    AREA_SOURCE: 'Identify the source material before any drafting',
    AREA_VOICE: 'Build the voice profile from real examples',
    AREA_FORMAT: 'Adapt the format to each platform',
    AREA_STRIP: 'Strip platform slop and filler before delivery',
    AREA_GATE: 'Run the quality gate before delivering',
    AREA_DELIVER: 'Return platform-native drafts with a core angle',
}

ANTI_PATTERNS: Dict[str, str] = {
    'generic_formula': 'Build content from generic post formulas instead of source material',
    'platform_slop': 'Flatten the author voice into platform stereotype slop',
    'hype_language': 'Leave generic hype language in the final drafts',
    'engagement_bait': 'Add engagement bait without explicit user request',
    'duplicate_copy': 'Reuse the same copy across platforms without adaptation',
    'unearned_cta': 'Include a call to action without being earned and approved',
}

def _check_generic_formula(code: str) -> bool:
    if not re.search(r"content\ built\ from\ generic\ post\ formulas\ instead\ of\ source\ material", code, re.IGNORECASE):
        return False
    return not re.search(r"\bcontent\ built\ from\ the\ actual\ source\ material\b", code, re.IGNORECASE)

def _check_platform_slop(code: str) -> bool:
    if not re.search(r"the\ author\ voice\ flattened\ into\ platform\ stereotype\ slop", code, re.IGNORECASE):
        return False
    return not re.search(r"\bcontent\ adapted\ for\ the\ platform\ without\ losing\ the\ voice\b", code, re.IGNORECASE)

def _check_hype_language(code: str) -> bool:
    if not re.search(r"generic\ hype\ language\ left\ in\ the\ final\ drafts", code, re.IGNORECASE):
        return False
    return not re.search(r"\bhype\ language\ deleted\ and\ rewritten\ before\ delivery\b", code, re.IGNORECASE)

def _check_engagement_bait(code: str) -> bool:
    if not re.search(r"engagement\ bait\ added\ without\ explicit\ user\ request", code, re.IGNORECASE):
        return False
    return not re.search(r"\bno\ engagement\ bait\ unless\ the\ user\ explicitly\ asks\b", code, re.IGNORECASE)

def _check_duplicate_copy(code: str) -> bool:
    if not re.search(r"the\ same\ copy\ reused\ across\ platforms\ without\ adaptation", code, re.IGNORECASE):
        return False
    return not re.search(r"\beach\ platform\ draft\ adapted\ for\ its\ own\ format\b", code, re.IGNORECASE)

def _check_unearned_cta(code: str) -> bool:
    if not re.search(r"a\ call\ to\ action\ included\ without\ being\ earned\ and\ approved", code, re.IGNORECASE):
        return False
    return not re.search(r"\bctas\ earned\ and\ user\-approved\ before\ delivery\b", code, re.IGNORECASE)


_ANTI_CHECKS = {
    'generic_formula': _check_generic_formula,
    'platform_slop': _check_platform_slop,
    'hype_language': _check_hype_language,
    'engagement_bait': _check_engagement_bait,
    'duplicate_copy': _check_duplicate_copy,
    'unearned_cta': _check_unearned_cta
}

_CLASSIFY_SIGNALS = {
    AREA_SOURCE: ['source material before', 'identify the source'],
    AREA_VOICE: ['voice profile', 'real examples'],
    AREA_FORMAT: ['format to each', 'adapt the format'],
    AREA_STRIP: ['platform slop', 'slop and filler'],
    AREA_GATE: ['quality gate', 'before delivering'],
    AREA_DELIVER: ['platform-native', 'core angle'],
}


def classify_pattern_area(concern: str) -> str:
    """Return the canonical area for a concern string."""
    c = concern.strip().lower()
    for area in (AREA_SOURCE, AREA_VOICE, AREA_FORMAT, AREA_STRIP, AREA_GATE, AREA_DELIVER):
        for sig in _CLASSIFY_SIGNALS[area]:
            if sig in c:
                return area
    return AREA_SOURCE


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_SOURCE])


def detect_anti_pattern(code: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            hits.append(name)
    return sorted(hits)


def content_engine_patterns_identify_source_decision(ok: bool) -> dict:
    """Decide the identify_source decision.

    Grounded in the content_engine_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"identify_source": bool, "reason": str}``.
    """
    if ok:
        return {"identify_source": True, "reason": "Identify the source material before any drafting"}
    return {"identify_source": False, "reason": "the identify_source idiom is not satisfied"}
def content_engine_patterns_voice_profile_decision(ok: bool) -> dict:
    """Decide the voice_profile decision.

    Grounded in the content_engine_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"voice_profile": bool, "reason": str}``.
    """
    if ok:
        return {"voice_profile": True, "reason": "Build the voice profile from real examples"}
    return {"voice_profile": False, "reason": "the voice_profile idiom is not satisfied"}
def content_engine_patterns_adapt_format_decision(ok: bool) -> dict:
    """Decide the adapt_format decision.

    Grounded in the content_engine_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"adapt_format": bool, "reason": str}``.
    """
    if ok:
        return {"adapt_format": True, "reason": "Adapt the format to each platform"}
    return {"adapt_format": False, "reason": "the adapt_format idiom is not satisfied"}
def content_engine_patterns_strip_filler_decision(ok: bool) -> dict:
    """Decide the strip_filler decision.

    Grounded in the content_engine_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"strip_filler": bool, "reason": str}``.
    """
    if ok:
        return {"strip_filler": True, "reason": "Strip platform slop and filler before delivery"}
    return {"strip_filler": False, "reason": "the strip_filler idiom is not satisfied"}
def content_engine_patterns_quality_gate_decision(ok: bool) -> dict:
    """Decide the quality_gate decision.

    Grounded in the content_engine_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"quality_gate": bool, "reason": str}``.
    """
    if ok:
        return {"quality_gate": True, "reason": "Run the quality gate before delivering"}
    return {"quality_gate": False, "reason": "the quality_gate idiom is not satisfied"}
def content_engine_patterns_deliver_drafts_decision(ok: bool) -> dict:
    """Decide the deliver_drafts decision.

    Grounded in the content_engine_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"deliver_drafts": bool, "reason": str}``.
    """
    if ok:
        return {"deliver_drafts": True, "reason": "Return platform-native drafts with a core angle"}
    return {"deliver_drafts": False, "reason": "the deliver_drafts idiom is not satisfied"}
def content_engine_patterns_anti_generic_formula_decision(clean: bool) -> dict:
    """Decide the content_engine_patterns anti-generic_formula decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Build content from generic post formulas instead of source material"}
    return {"clean": False, "reason": "anti-pattern present: Build content from generic post formulas instead of source material"}
def content_engine_patterns_anti_platform_slop_decision(clean: bool) -> dict:
    """Decide the content_engine_patterns anti-platform_slop decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Flatten the author voice into platform stereotype slop"}
    return {"clean": False, "reason": "anti-pattern present: Flatten the author voice into platform stereotype slop"}
def content_engine_patterns_anti_hype_language_decision(clean: bool) -> dict:
    """Decide the content_engine_patterns anti-hype_language decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Leave generic hype language in the final drafts"}
    return {"clean": False, "reason": "anti-pattern present: Leave generic hype language in the final drafts"}
def content_engine_patterns_anti_engagement_bait_decision(clean: bool) -> dict:
    """Decide the content_engine_patterns anti-engagement_bait decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Add engagement bait without explicit user request"}
    return {"clean": False, "reason": "anti-pattern present: Add engagement bait without explicit user request"}
def content_engine_patterns_anti_duplicate_copy_decision(clean: bool) -> dict:
    """Decide the content_engine_patterns anti-duplicate_copy decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Reuse the same copy across platforms without adaptation"}
    return {"clean": False, "reason": "anti-pattern present: Reuse the same copy across platforms without adaptation"}
def content_engine_patterns_anti_unearned_cta_decision(clean: bool) -> dict:
    """Decide the content_engine_patterns anti-unearned_cta decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Include a call to action without being earned and approved"}
    return {"clean": False, "reason": "anti-pattern present: Include a call to action without being earned and approved"}


@dataclass(frozen=True)
class ContentEngineReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_content_engine_code(code: str) -> ContentEngineReview:
    area = classify_pattern_area(code)
    return ContentEngineReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: ContentEngineReview) -> str:
    lines = ["# Content Engine Review", ""]
    lines.append(f"area: {review.area}")
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    else:
        lines.append("anti-patterns: none")
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
