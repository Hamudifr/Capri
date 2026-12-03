"""Deterministic pattern rules for the short-video-distribution skill (S636).

Adopts the short-video-distribution ECC skill: generating one spec and
one master per channel for the open-source VisionMe Diffusion Kit —
crowdsourcing approach, interaction calendar, format clipping, and
platform-specific account strategies.
"""

import re
from dataclasses import dataclass
from typing import Dict, Tuple

__all__ = [
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "AREA_TIER", "AREA_SPEC", "AREA_CALENDAR", "AREA_CLIP", "AREA_ACCOUNT",
    "AREA_EVAL",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "ShortVideoDistributionReview", "review_short_video_distribution_code",
    "format_review",
]

AREA_TIER = "channel_tier_routing"
AREA_SPEC = "one_spec_one_master"
AREA_CALENDAR = "interaction_calendar"
AREA_CLIP = "format_clipping"
AREA_ACCOUNT = "account_strategy"
AREA_EVAL = "feedback_evaluation"

PATTERN_AREAS: Dict[str, str] = {
    AREA_TIER: "Channel tier routing: rank channels by average views and route content by effort",
    AREA_SPEC: "One spec, one master: a single spec-master pair per channel with no per-channel rewrites",
    AREA_CALENDAR: "Interaction calendar: 24–48 hour crowd-design interaction between shot production",
    AREA_CLIP: "Format clipping: generate content in the tallest supported aspect ratio then clip",
    AREA_ACCOUNT: "Account strategy: separate channel personas with platform-native posts",
    AREA_EVAL: "Feedback evaluation: post-launch results feed back into the next spec generation",
}

IDIOMS: Dict[str, str] = {
    AREA_TIER: "Rank channels by average views and route content by the effort each channel earns",
    AREA_SPEC: "Produce one spec and one master per channel, then clip downstream",
    AREA_CALENDAR: "Hold a 24–48 hour crowd-design interaction between shot productions",
    AREA_CLIP: "Generate in the tallest supported aspect ratio and clip to each format",
    AREA_ACCOUNT: "Keep one distinctive persona per channel with platform-native posts",
    AREA_EVAL: "Feed post-launch results back into the next spec generation loop",
}


def _one_spec_per_channel_rewritten(code: str) -> bool:
    return bool(re.search(r"(?i)(spec|master|per.channel)", code)) and bool(
        re.search(r"(?i)(spec.*rewritten.*per.*channel|master.*recreated.*for.*each.*platform|one.*spec.*ignored)", code)
    ) and not bool(re.search(r"(?i)(one.*spec.*one.*master|single.*spec.*shared)", code))


def _no_crowdsourced_interaction(code: str) -> bool:
    return bool(re.search(r"(?i)(interaction|crowd|feedback)", code)) and bool(
        re.search(r"(?i)(crowdsourced.*interaction.*skipped|interaction.*not.*scheduled|feedback.*loop.*skipped)", code)
    ) and not bool(re.search(r"(?i)(interaction.*scheduled|crowdsourced.*used)", code))


def _per_format_shoots(code: str) -> bool:
    return bool(re.search(r"(?i)(format|aspect.?ratio|shoot|clip)", code)) and bool(
        re.search(r"(?i)(separate.*shoots.*per.*format|different.*shoots.*per.*aspect|shoots.*recreated.*per.*format)", code)
    ) and not bool(re.search(r"(?i)(tallest.*aspect.*ratio|single.*master.*clipped)", code))


def _same_post_all_accounts(code: str) -> bool:
    return bool(re.search(r"(?i)(account|channel|post|persona)", code)) and bool(
        re.search(r"(?i)(same.*post.*all.*accounts|identical.*post.*reused.*across.*accounts|cross.*account.*repost)", code)
    ) and not bool(re.search(r"(?i)(platform.native.*posts|distinct.*personas)", code))


def _tier_ignored(code: str) -> bool:
    return bool(re.search(r"(?i)(tier|rank|channel)", code)) and bool(
        re.search(r"(?i)(tier.*ignored|channel.*tier.*not.*routed|equal.*effort.*all.*channels)", code)
    ) and not bool(re.search(r"(?i)(tier.*routed|effort.*matched)", code))


def _no_feedback_loop(code: str) -> bool:
    return bool(re.search(r"(?i)(feedback|result|eval)", code)) and bool(
        re.search(r"(?i)(post.launch.*feedback.*ignored|results.*not.*fed.*back|evaluation.*loop.*missing)", code)
    ) and not bool(re.search(r"(?i)(results.*fed.*back|feedback.*loop)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "one_spec_per_channel_rewritten": "The spec and master are rewritten per channel instead of clipped",
    "no_crowdsourced_interaction": "The 24–48 hour crowdsourced interaction is skipped",
    "per_format_shoots": "Separate shoots are created per aspect format instead of one master",
    "same_post_all_accounts": "The same post is reused across all platform accounts",
    "tier_ignored": "Channel tiers are ignored and equal effort is spent on all channels",
    "no_feedback_loop": "Post-launch results are not fed back into spec generation",
}

_ANTI_CHECKS = {
    "one_spec_per_channel_rewritten": _one_spec_per_channel_rewritten,
    "no_crowdsourced_interaction": _no_crowdsourced_interaction,
    "per_format_shoots": _per_format_shoots,
    "same_post_all_accounts": _same_post_all_accounts,
    "tier_ignored": _tier_ignored,
    "no_feedback_loop": _no_feedback_loop,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_TIER: ("tier", "rank", "channel", "effort"),
        AREA_SPEC: ("spec", "master", "one.spec", "clipping"),
        AREA_CALENDAR: ("interaction", "crowdsource", "calendar"),
        AREA_CLIP: ("clip", "format", "aspect", "ratio"),
        AREA_ACCOUNT: ("account", "persona", "post", "platform"),
        AREA_EVAL: ("feedback", "eval", "result", "loop"),
    }
    for area in (AREA_TIER, AREA_SPEC, AREA_CALENDAR, AREA_CLIP, AREA_ACCOUNT,
                 AREA_EVAL):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_TIER


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_TIER])


def detect_anti_pattern(code: str) -> Tuple[str, ...]:
    return tuple(
        name for name, check in _ANTI_CHECKS.items() if check(code)
    )


@dataclass(frozen=True)
class ShortVideoDistributionReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_short_video_distribution_code(code: str) -> ShortVideoDistributionReview:
    area = classify_pattern_area(code)
    return ShortVideoDistributionReview(
        area=area,
        anti_patterns=detect_anti_pattern(code),
        idiom=select_idiom(area),
    )


def format_review(review: ShortVideoDistributionReview) -> str:
    lines = [
        "# Short-Video Distribution Review",
        "",
        f"- area: {review.area}",
        f"- idiom: {review.idiom}",
        f"- anti-patterns: {', '.join(review.anti_patterns) if review.anti_patterns else 'none'}",
    ]
    return "\n".join(lines)
