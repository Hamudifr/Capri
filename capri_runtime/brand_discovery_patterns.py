"""Brand Discovery patterns core (S566).

Deterministic, stdlib-only model of ECC's `brand-discovery` skill: a
structured, resumable multi-session brand identity interview across
8 modules (purpose, positioning, audience, personality, voice,
narrative, founder tension) using laddering, 5 Whys, and projective
techniques, persisting answers to disk and producing a master
brandbook. The adoptable deterministic core is the
**classification, idiom selection, anti-pattern detection, and
review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> interview area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (question list, silent topic switch, no laddering,
  no 5 whys, thin answer accepted, no checkpoint, synthesis skipped);
* ``BrandDiscoveryReview`` / ``review_brand_discovery_code(code)``
  -> a deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_PURPOSE", "AREA_POSITIONING", "AREA_AUDIENCE", "AREA_PERSONALITY",
    "AREA_VOICE", "AREA_NARRATIVE", "AREA_TENSION", "AREA_SYNTHESIS",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "BrandDiscoveryReview", "review_brand_discovery_code", "format_review",
"brand_discovery_patterns_purpose_why_decision", "brand_discovery_patterns_positioning_decision", "brand_discovery_patterns_audience_niche_decision", "brand_discovery_patterns_personality_archetype_decision", "brand_discovery_patterns_voice_tone_decision", "brand_discovery_patterns_narrative_story_decision", "brand_discovery_patterns_founder_tension_decision", "brand_discovery_patterns_master_synthesis_decision", "brand_discovery_patterns_anti_question_list_decision", "brand_discovery_patterns_anti_silent_topic_switch_decision", "brand_discovery_patterns_anti_no_laddering_decision", "brand_discovery_patterns_anti_no_five_whys_decision", "brand_discovery_patterns_anti_thin_answer_accepted_decision", "brand_discovery_patterns_anti_no_checkpoint_decision", "brand_discovery_patterns_anti_synthesis_skipped_decision", ]

AREA_PURPOSE = "purpose_why"
AREA_POSITIONING = "positioning"
AREA_AUDIENCE = "audience_niche"
AREA_PERSONALITY = "personality_archetype"
AREA_VOICE = "voice_tone"
AREA_NARRATIVE = "narrative_story"
AREA_TENSION = "founder_tension"
AREA_SYNTHESIS = "master_synthesis"

PATTERN_AREAS: Dict[str, str] = {
    AREA_PURPOSE: "Purpose / Why: elicit the core purpose with the Golden Circle and Lencioni framing",
    AREA_POSITIONING: "Positioning: capture the positioning claim with Dunford and Moore templates",
    AREA_AUDIENCE: "Audience & Niche: define the ideal client profile with Baker and ICP framing",
    AREA_PERSONALITY: "Personality & Archetype: capture archetype and brand personality dimensions",
    AREA_VOICE: "Voice & Tone: capture the verbal voice and tone guidelines",
    AREA_NARRATIVE: "Narrative / Story: capture the brand story arc and trueline",
    AREA_TENSION: "Founder tension: surface founder-brand vs studio-brand tension",
    AREA_SYNTHESIS: "Master synthesis: produce the 90_SYNTHESIS.md brandbook",
}

IDIOMS: Dict[str, str] = {
    AREA_PURPOSE: "Elicit purpose with laddering until a core value surfaces",
    AREA_POSITIONING: "Capture the positioning claim and test it against the brief",
    AREA_AUDIENCE: "Define the audience niche before generalizing",
    AREA_PERSONALITY: "Capture personality through archetype dimensions",
    AREA_VOICE: "Record voice and tone as operational guidelines",
    AREA_NARRATIVE: "Capture the narrative arc with concrete story beats",
    AREA_TENSION: "Surface founder tension explicitly, not implicitly",
    AREA_SYNTHESIS: "Synthesize all modules into the master brandbook",
}


def _question_list(code: str) -> bool:
    return bool(re.search(r"(?i)(question|module|interview)", code)) and bool(
        re.search(r"(?i)(present.*list.*questions|multiple.*questions.*at.*once|question.*list.*presented)", code)
    ) and not bool(re.search(r"(?i)(one.*question.*at.*a.*time|single.*question)", code))


def _silent_topic_switch(code: str) -> bool:
    return bool(re.search(r"(?i)(topic|module|thread)", code)) and bool(
        re.search(r"(?i)(move.*on.*silently|switch.*topic.*no.*close|topic.*changed.*silently)", code)
    ) and not bool(re.search(r"(?i)(thread.*closed|summarized.*before.*move)", code))


def _no_laddering(code: str) -> bool:
    return bool(re.search(r"(?i)(laddering|why|value)", code)) and bool(
        re.search(r"(?i)(no.*laddering|laddering.*skipped|why.*not.*asked.*deeper|core.*value.*never.*surfaced)", code)
    ) and not bool(re.search(r"(?i)(laddering.*applied|core.*value.*surfaced)", code))


def _no_five_whys(code: str) -> bool:
    return bool(re.search(r"(?i)(belief|positioning|why)", code)) and bool(
        re.search(r"(?i)(five.*whys.*skipped|no.*five.*whys|root.*reason.*not.*reached)", code)
    ) and not bool(re.search(r"(?i)(five.*whys.*applied|root.*reason.*reached)", code))


def _thin_answer_accepted(code: str) -> bool:
    return bool(re.search(r"(?i)(answer|vague|generic)", code)) and bool(
        re.search(r"(?i)(thin.*answer.*accepted|vague.*answer.*no.*probe|generic.*answer.*kept)", code)
    ) and not bool(re.search(r"(?i)(concrete.*example.*requested|thin.*answer.*probed)", code))


def _no_checkpoint(code: str) -> bool:
    return bool(re.search(r"(?i)(checkpoint|state.*json|resume)", code)) and bool(
        re.search(r"(?i)(no.*checkpoint|state.*not.*written|resume.*state.*missing)", code)
    ) and not bool(re.search(r"(?i)(checkpoint.*saved.*to.*state|state.*written.*and.*saved)", code))


def _synthesis_skipped(code: str) -> bool:
    return bool(re.search(r"(?i)(synthesis|brandbook|module)", code)) and bool(
        re.search(r"(?i)(synthesis.*skipped|brandbook.*not.*produced|synthesis.*omitted)", code)
    ) and not bool(re.search(r"(?i)(synthesis.*produced|brandbook.*written)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "question_list": "Presenting a list of questions instead of one question at a time",
    "silent_topic_switch": "Switching topics without closing or summarizing the current thread",
    "no_laddering": "Skipping laddering so no core value surfaces",
    "no_five_whys": "Skipping the 5 Whys so beliefs stop at surface declarations",
    "thin_answer_accepted": "Accepting vague or jargon-heavy answers without a concrete probe",
    "no_checkpoint": "Not writing the state checkpoint so the interview cannot resume",
    "synthesis_skipped": "Skipping the module synthesis and master brandbook",
}
_ANTI_CHECKS = {
    "question_list": _question_list,
    "silent_topic_switch": _silent_topic_switch,
    "no_laddering": _no_laddering,
    "no_five_whys": _no_five_whys,
    "thin_answer_accepted": _thin_answer_accepted,
    "no_checkpoint": _no_checkpoint,
    "synthesis_skipped": _synthesis_skipped,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_PURPOSE: ("purpose", "why", "golden circle"),
        AREA_POSITIONING: ("positioning", "moore", "dunford"),
        AREA_AUDIENCE: ("audience", "niche", "icp", "client"),
        AREA_PERSONALITY: ("personality", "archetype"),
        AREA_VOICE: ("voice", "tone"),
        AREA_NARRATIVE: ("narrative", "story", "trueline"),
        AREA_TENSION: ("founder", "tension", "studio brand"),
        AREA_SYNTHESIS: ("synthesis", "brandbook", "master"),
    }
    for area in (AREA_PURPOSE, AREA_POSITIONING, AREA_AUDIENCE, AREA_PERSONALITY, AREA_VOICE, AREA_NARRATIVE, AREA_TENSION, AREA_SYNTHESIS):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_PURPOSE


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_PURPOSE])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


def brand_discovery_patterns_purpose_why_decision(ok: bool) -> dict:
    """Decide the purpose_why decision.

    Grounded in the brand_discovery_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"purpose_why": bool, "reason": str}``.
    """
    if ok:
        return {"purpose_why": True, "reason": "Elicit purpose with laddering until a core value surfaces"}
    return {"purpose_why": False, "reason": "the purpose_why idiom is not satisfied"}
def brand_discovery_patterns_positioning_decision(ok: bool) -> dict:
    """Decide the positioning decision.

    Grounded in the brand_discovery_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"positioning": bool, "reason": str}``.
    """
    if ok:
        return {"positioning": True, "reason": "Capture the positioning claim and test it against the brief"}
    return {"positioning": False, "reason": "the positioning idiom is not satisfied"}
def brand_discovery_patterns_audience_niche_decision(ok: bool) -> dict:
    """Decide the audience_niche decision.

    Grounded in the brand_discovery_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"audience_niche": bool, "reason": str}``.
    """
    if ok:
        return {"audience_niche": True, "reason": "Define the audience niche before generalizing"}
    return {"audience_niche": False, "reason": "the audience_niche idiom is not satisfied"}
def brand_discovery_patterns_personality_archetype_decision(ok: bool) -> dict:
    """Decide the personality_archetype decision.

    Grounded in the brand_discovery_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"personality_archetype": bool, "reason": str}``.
    """
    if ok:
        return {"personality_archetype": True, "reason": "Capture personality through archetype dimensions"}
    return {"personality_archetype": False, "reason": "the personality_archetype idiom is not satisfied"}
def brand_discovery_patterns_voice_tone_decision(ok: bool) -> dict:
    """Decide the voice_tone decision.

    Grounded in the brand_discovery_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"voice_tone": bool, "reason": str}``.
    """
    if ok:
        return {"voice_tone": True, "reason": "Record voice and tone as operational guidelines"}
    return {"voice_tone": False, "reason": "the voice_tone idiom is not satisfied"}
def brand_discovery_patterns_narrative_story_decision(ok: bool) -> dict:
    """Decide the narrative_story decision.

    Grounded in the brand_discovery_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"narrative_story": bool, "reason": str}``.
    """
    if ok:
        return {"narrative_story": True, "reason": "Capture the narrative arc with concrete story beats"}
    return {"narrative_story": False, "reason": "the narrative_story idiom is not satisfied"}
def brand_discovery_patterns_founder_tension_decision(ok: bool) -> dict:
    """Decide the founder_tension decision.

    Grounded in the brand_discovery_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"founder_tension": bool, "reason": str}``.
    """
    if ok:
        return {"founder_tension": True, "reason": "Surface founder tension explicitly, not implicitly"}
    return {"founder_tension": False, "reason": "the founder_tension idiom is not satisfied"}
def brand_discovery_patterns_master_synthesis_decision(ok: bool) -> dict:
    """Decide the master_synthesis decision.

    Grounded in the brand_discovery_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"master_synthesis": bool, "reason": str}``.
    """
    if ok:
        return {"master_synthesis": True, "reason": "Synthesize all modules into the master brandbook"}
    return {"master_synthesis": False, "reason": "the master_synthesis idiom is not satisfied"}
def brand_discovery_patterns_anti_question_list_decision(clean: bool) -> dict:
    """Decide the brand_discovery_patterns anti-question_list decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Presenting a list of questions instead of one question at a time"}
    return {"clean": False, "reason": "anti-pattern present: Presenting a list of questions instead of one question at a time"}
def brand_discovery_patterns_anti_silent_topic_switch_decision(clean: bool) -> dict:
    """Decide the brand_discovery_patterns anti-silent_topic_switch decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Switching topics without closing or summarizing the current thread"}
    return {"clean": False, "reason": "anti-pattern present: Switching topics without closing or summarizing the current thread"}
def brand_discovery_patterns_anti_no_laddering_decision(clean: bool) -> dict:
    """Decide the brand_discovery_patterns anti-no_laddering decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Skipping laddering so no core value surfaces"}
    return {"clean": False, "reason": "anti-pattern present: Skipping laddering so no core value surfaces"}
def brand_discovery_patterns_anti_no_five_whys_decision(clean: bool) -> dict:
    """Decide the brand_discovery_patterns anti-no_five_whys decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Skipping the 5 Whys so beliefs stop at surface declarations"}
    return {"clean": False, "reason": "anti-pattern present: Skipping the 5 Whys so beliefs stop at surface declarations"}
def brand_discovery_patterns_anti_thin_answer_accepted_decision(clean: bool) -> dict:
    """Decide the brand_discovery_patterns anti-thin_answer_accepted decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Accepting vague or jargon-heavy answers without a concrete probe"}
    return {"clean": False, "reason": "anti-pattern present: Accepting vague or jargon-heavy answers without a concrete probe"}
def brand_discovery_patterns_anti_no_checkpoint_decision(clean: bool) -> dict:
    """Decide the brand_discovery_patterns anti-no_checkpoint decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Not writing the state checkpoint so the interview cannot resume"}
    return {"clean": False, "reason": "anti-pattern present: Not writing the state checkpoint so the interview cannot resume"}
def brand_discovery_patterns_anti_synthesis_skipped_decision(clean: bool) -> dict:
    """Decide the brand_discovery_patterns anti-synthesis_skipped decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Skipping the module synthesis and master brandbook"}
    return {"clean": False, "reason": "anti-pattern present: Skipping the module synthesis and master brandbook"}


@dataclass(frozen=True)
class BrandDiscoveryReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_brand_discovery_code(code: str) -> BrandDiscoveryReview:
    area = classify_pattern_area(code)
    return BrandDiscoveryReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: BrandDiscoveryReview) -> str:
    lines = ["# Brand Discovery Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
