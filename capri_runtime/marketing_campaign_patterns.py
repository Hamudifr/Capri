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
]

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
