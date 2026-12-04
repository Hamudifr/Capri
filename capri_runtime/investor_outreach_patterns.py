"""Deterministic pattern rules for the investor-outreach skill (S606).

Adopts the investor-outreach ECC skill: short, concrete, personalized
investor communications with proof instead of adjectives and a direct ask.
"""

import re
from dataclasses import dataclass
from typing import Dict, Tuple

__all__ = [
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "AREA_PERSONALIZATION", "AREA_STRUCTURE", "AREA_ASK", "AREA_PROOF",
    "AREA_CADENCE", "AREA_VOICE",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "InvestorOutreachReview", "review_investor_outreach_code",
    "format_review",
"investor_outreach_patterns_personalization_decision", "investor_outreach_patterns_structure_decision", "investor_outreach_patterns_ask_discipline_decision", "investor_outreach_patterns_proof_points_decision", "investor_outreach_patterns_cadence_decision", "investor_outreach_patterns_voice_reuse_decision", "investor_outreach_patterns_anti_generic_copy_decision", "investor_outreach_patterns_anti_filler_praise_decision", "investor_outreach_patterns_anti_soft_ask_decision", "investor_outreach_patterns_anti_vague_proof_decision", "investor_outreach_patterns_anti_banned_phrases_decision", "investor_outreach_patterns_anti_any_investor_copy_decision", ]

AREA_PERSONALIZATION = "personalization"
AREA_STRUCTURE = "structure"
AREA_ASK = "ask_discipline"
AREA_PROOF = "proof_points"
AREA_CADENCE = "cadence"
AREA_VOICE = "voice_reuse"

PATTERN_AREAS: Dict[str, str] = {
    AREA_PERSONALIZATION: "Personalization: tailor every outbound message to the specific investor",
    AREA_STRUCTURE: "Structure: subject, opener, pitch, ask, sign-off in the cold email order",
    AREA_ASK: "Ask discipline: keep the ask low-friction and explicit",
    AREA_PROOF: "Proof points: use concrete proof instead of adjectives",
    AREA_CADENCE: "Cadence: day 0, day 4-5, day 10-12 follow-up sequence",
    AREA_VOICE: "Voice reuse: run brand-voice first and reuse its VOICE PROFILE",
}

IDIOMS: Dict[str, str] = {
    AREA_PERSONALIZATION: "Reference the investor's portfolio, thesis, or mutual connection in every message",
    AREA_STRUCTURE: "Follow subject, opener, pitch, ask, sign-off order",
    AREA_ASK: "Make one concrete next step the only ask",
    AREA_PROOF: "Replace adjectives with a specific, verifiable proof point",
    AREA_CADENCE: "Follow up at day 0, 4-5, and 10-12, then stop nudging",
    AREA_VOICE: "Reuse the brand-voice VOICE PROFILE instead of a parallel voice system",
}


def _generic_copy(code: str) -> bool:
    return bool(re.search(r"(?i)(copy|message|email)", code)) and bool(
        re.search(r"(?i)(generic.*copy|copy.*any.*investor|template.*message.*sent)", code)
    ) and not bool(re.search(r"(?i)(personalized|tailored.*to.*investor)", code))


def _filler_praise(code: str) -> bool:
    return bool(re.search(r"(?i)(praise|adjective|filler)", code)) and bool(
        re.search(r"(?i)(filler.*praise|vague.*adjective|adjective.*instead.*of.*proof)", code)
    ) and not bool(re.search(r"(?i)(proof.*used|adjectives.*removed)", code))


def _soft_ask(code: str) -> bool:
    return bool(re.search(r"(?i)(ask|close)", code)) and bool(
        re.search(r"(?i)(soft.*closing|vague.*ask|ask.*not.*explicit)", code)
    ) and not bool(re.search(r"(?i)(explicit.*ask|direct.*ask)", code))


def _vague_proof(code: str) -> bool:
    return bool(re.search(r"(?i)(proof|claim)", code)) and bool(
        re.search(r"(?i)(vague.*proof|proof.*not.*concrete|no.*proof.*point)", code)
    ) and not bool(re.search(r"(?i)(concrete.*proof|proof.*point.*included)", code))


def _banned_phrases(code: str) -> bool:
    return bool(re.search(r"(?i)(excited|love to connect|banned)", code)) and bool(
        re.search(r"(?i)(excited.*to.*share|love.*to.*connect|banned.*phrase.*kept)", code)
    ) and not bool(re.search(r"(?i)(banned.*phrases.*removed|rewritten)", code))


def _any_investor_copy(code: str) -> bool:
    return bool(re.search(r"(?i)(copy|send)", code)) and bool(
        re.search(r"(?i)(copy.*could.*go.*to.*any.*investor|send.*without.*fit)", code)
    ) and not bool(re.search(r"(?i)(fit.*verified|specific.*investor.*referenced)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "generic_copy": "Generic copy is sent that could go to any investor",
    "filler_praise": "Filler praise and vague adjectives stand in for proof",
    "soft_ask": "The ask is soft or vague instead of one explicit next step",
    "vague_proof": "Proof points are vague instead of concrete and verifiable",
    "banned_phrases": "Banned phrases like 'excited to share' survive in the draft",
    "any_investor_copy": "Messages are sent without verifying investor fit",
}

_ANTI_CHECKS = {
    "generic_copy": _generic_copy,
    "filler_praise": _filler_praise,
    "soft_ask": _soft_ask,
    "vague_proof": _vague_proof,
    "banned_phrases": _banned_phrases,
    "any_investor_copy": _any_investor_copy,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_PERSONALIZATION: ("personalize", "personalization", "tailor"),
        AREA_STRUCTURE: ("structure", "subject", "opener", "sign-off"),
        AREA_ASK: ("ask", "next step", "closing"),
        AREA_PROOF: ("proof", "adjective"),
        AREA_CADENCE: ("cadence", "follow-up", "day 0"),
        AREA_VOICE: ("voice", "brand-voice", "profile"),
    }
    for area in (AREA_PERSONALIZATION, AREA_STRUCTURE, AREA_ASK,
                 AREA_PROOF, AREA_CADENCE, AREA_VOICE):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_PERSONALIZATION


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_PERSONALIZATION])


def detect_anti_pattern(code: str) -> Tuple[str, ...]:
    return tuple(
        name for name, check in _ANTI_CHECKS.items() if check(code)
    )


def investor_outreach_patterns_personalization_decision(ok: bool) -> dict:
    """Decide the personalization decision.

    Grounded in the investor_outreach_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"personalization": bool, "reason": str}``.
    """
    if ok:
        return {"personalization": True, "reason": "Reference the investor's portfolio, thesis, or mutual connection in every message"}
    return {"personalization": False, "reason": "the personalization idiom is not satisfied"}
def investor_outreach_patterns_structure_decision(ok: bool) -> dict:
    """Decide the structure decision.

    Grounded in the investor_outreach_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"structure": bool, "reason": str}``.
    """
    if ok:
        return {"structure": True, "reason": "Follow subject, opener, pitch, ask, sign-off order"}
    return {"structure": False, "reason": "the structure idiom is not satisfied"}
def investor_outreach_patterns_ask_discipline_decision(ok: bool) -> dict:
    """Decide the ask_discipline decision.

    Grounded in the investor_outreach_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"ask_discipline": bool, "reason": str}``.
    """
    if ok:
        return {"ask_discipline": True, "reason": "Make one concrete next step the only ask"}
    return {"ask_discipline": False, "reason": "the ask_discipline idiom is not satisfied"}
def investor_outreach_patterns_proof_points_decision(ok: bool) -> dict:
    """Decide the proof_points decision.

    Grounded in the investor_outreach_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"proof_points": bool, "reason": str}``.
    """
    if ok:
        return {"proof_points": True, "reason": "Replace adjectives with a specific, verifiable proof point"}
    return {"proof_points": False, "reason": "the proof_points idiom is not satisfied"}
def investor_outreach_patterns_cadence_decision(ok: bool) -> dict:
    """Decide the cadence decision.

    Grounded in the investor_outreach_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"cadence": bool, "reason": str}``.
    """
    if ok:
        return {"cadence": True, "reason": "Follow up at day 0, 4-5, and 10-12, then stop nudging"}
    return {"cadence": False, "reason": "the cadence idiom is not satisfied"}
def investor_outreach_patterns_voice_reuse_decision(ok: bool) -> dict:
    """Decide the voice_reuse decision.

    Grounded in the investor_outreach_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"voice_reuse": bool, "reason": str}``.
    """
    if ok:
        return {"voice_reuse": True, "reason": "Reuse the brand-voice VOICE PROFILE instead of a parallel voice system"}
    return {"voice_reuse": False, "reason": "the voice_reuse idiom is not satisfied"}
def investor_outreach_patterns_anti_generic_copy_decision(clean: bool) -> dict:
    """Decide the investor_outreach_patterns anti-generic_copy decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Generic copy is sent that could go to any investor"}
    return {"clean": False, "reason": "anti-pattern present: Generic copy is sent that could go to any investor"}
def investor_outreach_patterns_anti_filler_praise_decision(clean: bool) -> dict:
    """Decide the investor_outreach_patterns anti-filler_praise decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Filler praise and vague adjectives stand in for proof"}
    return {"clean": False, "reason": "anti-pattern present: Filler praise and vague adjectives stand in for proof"}
def investor_outreach_patterns_anti_soft_ask_decision(clean: bool) -> dict:
    """Decide the investor_outreach_patterns anti-soft_ask decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: The ask is soft or vague instead of one explicit next step"}
    return {"clean": False, "reason": "anti-pattern present: The ask is soft or vague instead of one explicit next step"}
def investor_outreach_patterns_anti_vague_proof_decision(clean: bool) -> dict:
    """Decide the investor_outreach_patterns anti-vague_proof decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Proof points are vague instead of concrete and verifiable"}
    return {"clean": False, "reason": "anti-pattern present: Proof points are vague instead of concrete and verifiable"}
def investor_outreach_patterns_anti_banned_phrases_decision(clean: bool) -> dict:
    """Decide the investor_outreach_patterns anti-banned_phrases decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Banned phrases like 'excited to share' survive in the draft"}
    return {"clean": False, "reason": "anti-pattern present: Banned phrases like 'excited to share' survive in the draft"}
def investor_outreach_patterns_anti_any_investor_copy_decision(clean: bool) -> dict:
    """Decide the investor_outreach_patterns anti-any_investor_copy decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Messages are sent without verifying investor fit"}
    return {"clean": False, "reason": "anti-pattern present: Messages are sent without verifying investor fit"}


@dataclass(frozen=True)
class InvestorOutreachReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_investor_outreach_code(code: str) -> InvestorOutreachReview:
    area = classify_pattern_area(code)
    return InvestorOutreachReview(
        area=area,
        anti_patterns=detect_anti_pattern(code),
        idiom=select_idiom(area),
    )


def format_review(review: InvestorOutreachReview) -> str:
    lines = [
        "# Investor Outreach Review",
        "",
        f"- area: {review.area}",
        f"- idiom: {review.idiom}",
        f"- anti-patterns: {', '.join(review.anti_patterns) if review.anti_patterns else 'none'}",
    ]
    return "\n".join(lines)
