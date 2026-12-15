"""Deterministic pattern rules for the marketing-campaign skill (S621).

Adopts the marketing-campaign ECC skill: launch campaigns that convert —
positioning first, one purpose per deliverable, one voice across channels,
and a hard quality gate before anything ships.
"""

import re
from dataclasses import dataclass
from typing import Dict, Tuple

__all__ = [
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "AREA_AUDIENCE", "AREA_POSITIONING", "AREA_CONTENT", "AREA_VOICE",
    "AREA_QUALITY", "AREA_BANS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "MarketingCampaignReview", "review_marketing_campaign_code",
    "format_review",
"marketing_campaign_patterns_audience_research_decision", "marketing_campaign_patterns_positioning_first_decision", "marketing_campaign_patterns_content_production_decision", "marketing_campaign_patterns_voice_consistency_decision", "marketing_campaign_patterns_copy_quality_gate_decision", "marketing_campaign_patterns_hard_bans_removal_decision", "marketing_campaign_patterns_anti_copy_before_positioning_decision", "marketing_campaign_patterns_anti_generic_cta_decision", "marketing_campaign_patterns_anti_banned_superlatives_decision", "marketing_campaign_patterns_anti_fake_urgency_decision", "marketing_campaign_patterns_anti_cross_channel_duplication_decision", "marketing_campaign_patterns_anti_hollow_social_proof_decision", ]

AREA_AUDIENCE = "audience_research"
AREA_POSITIONING = "positioning_first"
AREA_CONTENT = "content_production"
AREA_VOICE = "voice_consistency"
AREA_QUALITY = "copy_quality_gate"
AREA_BANS = "hard_bans_removal"

PATTERN_AREAS: Dict[str, str] = {
    AREA_AUDIENCE: "Audience research: profile jobs-to-be-done, fears, language, and competitors before writing",
    AREA_POSITIONING: "Positioning first: define the angle and core benefit before any copy",
    AREA_CONTENT: "Content production: landing page, email, social, video, ads, and calendar in order",
    AREA_VOICE: "Voice consistency: the same voice runs across every channel and piece",
    AREA_QUALITY: "Copy quality gate: 5-second test, CTA audit, claim audit, cross-channel checks",
    AREA_BANS: "Hard bans removal: delete and rewrite banned phrases and fake urgency",
}

IDIOMS: Dict[str, str] = {
    AREA_AUDIENCE: "Profile the audience and competitors before assuming their language",
    AREA_POSITIONING: "Lock positioning and angle before writing any copy",
    AREA_CONTENT: "Produce content layers in order, each informed by the previous",
    AREA_VOICE: "Run one voice across every channel and every piece",
    AREA_QUALITY: "Gate every deliverable on the 5-second test and claim audit",
    AREA_BANS: "Delete banned phrases and fake urgency before delivery",
}


def _copy_before_positioning(code: str) -> bool:
    return bool(re.search(r"(?i)(copy|landing|email)", code)) and bool(
        re.search(r"(?i)(copy.*before.*positioning|landing.*without.*angle|copy.*written.*first)", code)
    ) and not bool(re.search(r"(?i)(positioning.*locked|angle.*approved.*first)", code))


def _generic_cta(code: str) -> bool:
    return bool(re.search(r"(?i)(cta|call.?to.?action)", code)) and bool(
        re.search(r"(?i)(generic.*cta|cta.*learn.*more|cta.*click.*here)", code)
    ) and not bool(re.search(r"(?i)(cta.*specific|cta.*earned)", code))


def _banned_superlatives(code: str) -> bool:
    return bool(re.search(r"(?i)(game.?changing|revolutionary|world.?class|cutting.?edge)", code)) and bool(
        re.search(r"(?i)(banned.*superlative|superlative.*kept|game.?changing.*shipped)", code)
    ) and not bool(re.search(r"(?i)(banned.*removed|superlative.*deleted)", code))


def _fake_urgency(code: str) -> bool:
    return bool(re.search(r"(?i)(urgency|deadline|act.?now)", code)) and bool(
        re.search(r"(?i)(fake.*urgency|urgency.*not.*backed.*deadline|invented.*deadline)", code)
    ) and not bool(re.search(r"(?i)(real.*deadline|urgency.*backed)", code))


def _cross_channel_duplication(code: str) -> bool:
    return bool(re.search(r"(?i)(copy|channel|platform)", code)) and bool(
        re.search(r"(?i)(same.*copy.*every.*platform|duplicat.*verbatim.*across|copy.*pasted.*everywhere)", code)
    ) and not bool(re.search(r"(?i)(native.*per.*platform|platform.*specific.*copy)", code))


def _hollow_social_proof(code: str) -> bool:
    return bool(re.search(r"(?i)(proof|social.?proof|customer)", code)) and bool(
        re.search(r"(?i)(hollow.*social.*proof|thousands.*trust.*us|proof.*without.*specifics)", code)
    ) and not bool(re.search(r"(?i)(specific.*proof|proof.*with.*detail)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "copy_before_positioning": "Copy is written before positioning and angle are locked",
    "generic_cta": "CTAs are generic ('learn more', 'click here') instead of specific and earned",
    "banned_superlatives": "Banned superlatives survive in the draft",
    "fake_urgency": "Urgency is fake and not backed by a real deadline",
    "cross_channel_duplication": "The same copy is pasted verbatim across platforms",
    "hollow_social_proof": "Hollow social proof without specifics stands in for real proof",
}

_ANTI_CHECKS = {
    "copy_before_positioning": _copy_before_positioning,
    "generic_cta": _generic_cta,
    "banned_superlatives": _banned_superlatives,
    "fake_urgency": _fake_urgency,
    "cross_channel_duplication": _cross_channel_duplication,
    "hollow_social_proof": _hollow_social_proof,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_AUDIENCE: ("audience", "competitor", "jobs.?to.?be.?done"),
        AREA_POSITIONING: ("positioning", "angle", "benefit statement"),
        AREA_CONTENT: ("landing", "email", "social", "ad copy", "calendar"),
        AREA_VOICE: ("voice", "tone", "consistency"),
        AREA_QUALITY: ("quality gate", "5.second", "cta audit", "claim audit"),
        AREA_BANS: ("ban", "superlative", "urgency", "filler"),
    }
    for area in (AREA_AUDIENCE, AREA_POSITIONING, AREA_CONTENT,
                 AREA_VOICE, AREA_QUALITY, AREA_BANS):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_AUDIENCE


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_AUDIENCE])


def detect_anti_pattern(code: str) -> Tuple[str, ...]:
    return tuple(
        name for name, check in _ANTI_CHECKS.items() if check(code)
    )


def marketing_campaign_patterns_audience_research_decision(ok: bool) -> dict:
    """Decide the audience_research decision.

    Grounded in the marketing_campaign_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"audience_research": bool, "reason": str}``.
    """
    if ok:
        return {"audience_research": True, "reason": "Profile the audience and competitors before assuming their language"}
    return {"audience_research": False, "reason": "the audience_research idiom is not satisfied"}
def marketing_campaign_patterns_positioning_first_decision(ok: bool) -> dict:
    """Decide the positioning_first decision.

    Grounded in the marketing_campaign_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"positioning_first": bool, "reason": str}``.
    """
    if ok:
        return {"positioning_first": True, "reason": "Lock positioning and angle before writing any copy"}
    return {"positioning_first": False, "reason": "the positioning_first idiom is not satisfied"}
def marketing_campaign_patterns_content_production_decision(ok: bool) -> dict:
    """Decide the content_production decision.

    Grounded in the marketing_campaign_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"content_production": bool, "reason": str}``.
    """
    if ok:
        return {"content_production": True, "reason": "Produce content layers in order, each informed by the previous"}
    return {"content_production": False, "reason": "the content_production idiom is not satisfied"}
def marketing_campaign_patterns_voice_consistency_decision(ok: bool) -> dict:
    """Decide the voice_consistency decision.

    Grounded in the marketing_campaign_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"voice_consistency": bool, "reason": str}``.
    """
    if ok:
        return {"voice_consistency": True, "reason": "Run one voice across every channel and every piece"}
    return {"voice_consistency": False, "reason": "the voice_consistency idiom is not satisfied"}
def marketing_campaign_patterns_copy_quality_gate_decision(ok: bool) -> dict:
    """Decide the copy_quality_gate decision.

    Grounded in the marketing_campaign_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"copy_quality_gate": bool, "reason": str}``.
    """
    if ok:
        return {"copy_quality_gate": True, "reason": "Gate every deliverable on the 5-second test and claim audit"}
    return {"copy_quality_gate": False, "reason": "the copy_quality_gate idiom is not satisfied"}
def marketing_campaign_patterns_hard_bans_removal_decision(ok: bool) -> dict:
    """Decide the hard_bans_removal decision.

    Grounded in the marketing_campaign_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"hard_bans_removal": bool, "reason": str}``.
    """
    if ok:
        return {"hard_bans_removal": True, "reason": "Delete banned phrases and fake urgency before delivery"}
    return {"hard_bans_removal": False, "reason": "the hard_bans_removal idiom is not satisfied"}
def marketing_campaign_patterns_anti_copy_before_positioning_decision(clean: bool) -> dict:
    """Decide the marketing_campaign_patterns anti-copy_before_positioning decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Copy is written before positioning and angle are locked"}
    return {"clean": False, "reason": "anti-pattern present: Copy is written before positioning and angle are locked"}
def marketing_campaign_patterns_anti_generic_cta_decision(clean: bool) -> dict:
    """Decide the marketing_campaign_patterns anti-generic_cta decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: CTAs are generic ('learn more', 'click here') instead of specific and earned"}
    return {"clean": False, "reason": "anti-pattern present: CTAs are generic ('learn more', 'click here') instead of specific and earned"}
def marketing_campaign_patterns_anti_banned_superlatives_decision(clean: bool) -> dict:
    """Decide the marketing_campaign_patterns anti-banned_superlatives decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Banned superlatives survive in the draft"}
    return {"clean": False, "reason": "anti-pattern present: Banned superlatives survive in the draft"}
def marketing_campaign_patterns_anti_fake_urgency_decision(clean: bool) -> dict:
    """Decide the marketing_campaign_patterns anti-fake_urgency decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Urgency is fake and not backed by a real deadline"}
    return {"clean": False, "reason": "anti-pattern present: Urgency is fake and not backed by a real deadline"}
def marketing_campaign_patterns_anti_cross_channel_duplication_decision(clean: bool) -> dict:
    """Decide the marketing_campaign_patterns anti-cross_channel_duplication decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: The same copy is pasted verbatim across platforms"}
    return {"clean": False, "reason": "anti-pattern present: The same copy is pasted verbatim across platforms"}
def marketing_campaign_patterns_anti_hollow_social_proof_decision(clean: bool) -> dict:
    """Decide the marketing_campaign_patterns anti-hollow_social_proof decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Hollow social proof without specifics stands in for real proof"}
    return {"clean": False, "reason": "anti-pattern present: Hollow social proof without specifics stands in for real proof"}


@dataclass(frozen=True)
class MarketingCampaignReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_marketing_campaign_code(code: str) -> MarketingCampaignReview:
    area = classify_pattern_area(code)
    return MarketingCampaignReview(
        area=area,
        anti_patterns=detect_anti_pattern(code),
        idiom=select_idiom(area),
    )


def format_review(review: MarketingCampaignReview) -> str:
    lines = [
        "# Marketing Campaign Review",
        "",
        f"- area: {review.area}",
        f"- idiom: {review.idiom}",
        f"- anti-patterns: {', '.join(review.anti_patterns) if review.anti_patterns else 'none'}",
    ]
    return "\n".join(lines)
