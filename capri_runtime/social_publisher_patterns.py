"""Deterministic pattern rules for the social-publisher skill (S638).

Adopts the social-publisher ECC skill: a two-channel social distribution
strategy — organic content cards with real UTM tracking and paid boosts
that reuse the same post URL, governed by a governance checklist.
"""

import re
from dataclasses import dataclass
from typing import Dict, Tuple

__all__ = [
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "AREA_STRATEGY", "AREA_ORGANIC", "AREA_PAID", "AREA_TRACK",
    "AREA_SCHEDULE", "AREA_GOVERNANCE",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "SocialPublisherReview", "review_social_publisher_code", "format_review",
"social_publisher_patterns_two_channel_strategy_decision", "social_publisher_patterns_organic_cards_decision", "social_publisher_patterns_paid_boosts_decision", "social_publisher_patterns_utm_tracking_decision", "social_publisher_patterns_cadence_scheduling_decision", "social_publisher_patterns_governance_checklist_decision", "social_publisher_patterns_anti_paid_only_post_decision", "social_publisher_patterns_anti_tracking_skipped_decision", "social_publisher_patterns_anti_cross_posted_same_cadence_decision", "social_publisher_patterns_anti_generic_hooks_decision", "social_publisher_patterns_anti_boost_without_organic_decision", "social_publisher_patterns_anti_no_governance_check_decision", ]

AREA_STRATEGY = "two_channel_strategy"
AREA_ORGANIC = "organic_cards"
AREA_PAID = "paid_boosts"
AREA_TRACK = "utm_tracking"
AREA_SCHEDULE = "cadence_scheduling"
AREA_GOVERNANCE = "governance_checklist"

PATTERN_AREAS: Dict[str, str] = {
    AREA_STRATEGY: "Two-channel strategy: organic cards plus paid boosts, never a separate paid-only post",
    AREA_ORGANIC: "Organic cards: platform-native content cards with platform-native hooks",
    AREA_PAID: "Paid boosts: boost the same post URL that was used organically",
    AREA_TRACK: "UTM tracking: a dedicated UTM per channel on every tracked link",
    AREA_SCHEDULE: "Cadence scheduling: platform-native cadences and staggered cross-posting",
    AREA_GOVERNANCE: "Governance checklist: approval, link, tracking, and audience checks before publishing",
}

IDIOMS: Dict[str, str] = {
    AREA_STRATEGY: "Run organic and paid as two channels over the same post URL",
    AREA_ORGANIC: "Publish platform-native content cards with platform-native hooks",
    AREA_PAID: "Boost the same post URL that already ran organically",
    AREA_TRACK: "Attach a dedicated UTM to every tracked link before publishing",
    AREA_SCHEDULE: "Schedule to each platform's native cadence and stagger cross-posts",
    AREA_GOVERNANCE: "Run the governance checklist before anything goes live",
}


def _paid_only_post(code: str) -> bool:
    return bool(re.search(r"(?i)(paid|boost|channel)", code)) and bool(
        re.search(r"(?i)(paid.*only.*post|separate.*paid.*only.*post|boost.*different.*post)", code)
    ) and not bool(re.search(r"(?i)(same.*post.*url|boost.*same.*post)", code))


def _tracking_skipped(code: str) -> bool:
    return bool(re.search(r"(?i)(tracking|utm|link)", code)) and bool(
        re.search(r"(?i)(tracking.*skipped|utm.*not.*applied|link.*tracking.*omitted)", code)
    ) and not bool(re.search(r"(?i)(utm.*applied|tracking.*attached)", code))


def _cross_posted_same_cadence(code: str) -> bool:
    return bool(re.search(r"(?i)(cross.?post|cadence|schedule)", code)) and bool(
        re.search(r"(?i)(cross.?posted.*same.*cadence|identical.*cadence.*all.*platforms|cadence.*ignored)", code)
    ) and not bool(re.search(r"(?i)(platform.native.*cadence|staggered)", code))


def _generic_hooks(code: str) -> bool:
    return bool(re.search(r"(?i)(hook|caption|card)", code)) and bool(
        re.search(r"(?i)(generic.*hooks|same.*caption.*every.*platform|platform.*hook.*ignored)", code)
    ) and not bool(re.search(r"(?i)(platform.native.*hook|custom.*hook)", code))


def _boost_without_organic(code: str) -> bool:
    return bool(re.search(r"(?i)(boost|organic|paid)", code)) and bool(
        re.search(r"(?i)(boost.*without.*organic|paid.*boost.*before.*organic|organic.*never.*run)", code)
    ) and not bool(re.search(r"(?i)(boost.*after.*organic|organic.*run.*first)", code))


def _no_governance_check(code: str) -> bool:
    return bool(re.search(r"(?i)(governance|checklist|approval|publish)", code)) and bool(
        re.search(r"(?i)(governance.*check.*skipped|checklist.*not.*run|no.*approval.*before.*publish)", code)
    ) and not bool(re.search(r"(?i)(governance.*checklist.*run|approval.*done)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "paid_only_post": "A separate paid-only post is created instead of boosting the organic URL",
    "tracking_skipped": "UTM or link tracking is omitted from published links",
    "cross_posted_same_cadence": "Content is cross-posted on one cadence without platform-native timing",
    "generic_hooks": "The same generic hook is used on every platform",
    "boost_without_organic": "A paid boost runs before any organic version",
    "no_governance_check": "The governance checklist is not run before publishing",
}

_ANTI_CHECKS = {
    "paid_only_post": _paid_only_post,
    "tracking_skipped": _tracking_skipped,
    "cross_posted_same_cadence": _cross_posted_same_cadence,
    "generic_hooks": _generic_hooks,
    "boost_without_organic": _boost_without_organic,
    "no_governance_check": _no_governance_check,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_STRATEGY: ("strategy", "two.channel", "channel"),
        AREA_ORGANIC: ("organic", "card", "content"),
        AREA_PAID: ("paid", "boost"),
        AREA_TRACK: ("utm", "tracking", "link"),
        AREA_SCHEDULE: ("cadence", "schedule", "cross.post"),
        AREA_GOVERNANCE: ("governance", "checklist", "approval"),
    }
    for area in (AREA_STRATEGY, AREA_ORGANIC, AREA_PAID, AREA_TRACK,
                 AREA_SCHEDULE, AREA_GOVERNANCE):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_STRATEGY


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_STRATEGY])


def detect_anti_pattern(code: str) -> Tuple[str, ...]:
    return tuple(
        name for name, check in _ANTI_CHECKS.items() if check(code)
    )


def social_publisher_patterns_two_channel_strategy_decision(ok: bool) -> dict:
    """Decide the two_channel_strategy decision.

    Grounded in the social_publisher_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"two_channel_strategy": bool, "reason": str}``.
    """
    if ok:
        return {"two_channel_strategy": True, "reason": "Run organic and paid as two channels over the same post URL"}
    return {"two_channel_strategy": False, "reason": "the two_channel_strategy idiom is not satisfied"}
def social_publisher_patterns_organic_cards_decision(ok: bool) -> dict:
    """Decide the organic_cards decision.

    Grounded in the social_publisher_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"organic_cards": bool, "reason": str}``.
    """
    if ok:
        return {"organic_cards": True, "reason": "Publish platform-native content cards with platform-native hooks"}
    return {"organic_cards": False, "reason": "the organic_cards idiom is not satisfied"}
def social_publisher_patterns_paid_boosts_decision(ok: bool) -> dict:
    """Decide the paid_boosts decision.

    Grounded in the social_publisher_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"paid_boosts": bool, "reason": str}``.
    """
    if ok:
        return {"paid_boosts": True, "reason": "Boost the same post URL that already ran organically"}
    return {"paid_boosts": False, "reason": "the paid_boosts idiom is not satisfied"}
def social_publisher_patterns_utm_tracking_decision(ok: bool) -> dict:
    """Decide the utm_tracking decision.

    Grounded in the social_publisher_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"utm_tracking": bool, "reason": str}``.
    """
    if ok:
        return {"utm_tracking": True, "reason": "Attach a dedicated UTM to every tracked link before publishing"}
    return {"utm_tracking": False, "reason": "the utm_tracking idiom is not satisfied"}
def social_publisher_patterns_cadence_scheduling_decision(ok: bool) -> dict:
    """Decide the cadence_scheduling decision.

    Grounded in the social_publisher_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"cadence_scheduling": bool, "reason": str}``.
    """
    if ok:
        return {"cadence_scheduling": True, "reason": "Schedule to each platform's native cadence and stagger cross-posts"}
    return {"cadence_scheduling": False, "reason": "the cadence_scheduling idiom is not satisfied"}
def social_publisher_patterns_governance_checklist_decision(ok: bool) -> dict:
    """Decide the governance_checklist decision.

    Grounded in the social_publisher_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"governance_checklist": bool, "reason": str}``.
    """
    if ok:
        return {"governance_checklist": True, "reason": "Run the governance checklist before anything goes live"}
    return {"governance_checklist": False, "reason": "the governance_checklist idiom is not satisfied"}
def social_publisher_patterns_anti_paid_only_post_decision(clean: bool) -> dict:
    """Decide the social_publisher_patterns anti-paid_only_post decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: A separate paid-only post is created instead of boosting the organic URL"}
    return {"clean": False, "reason": "anti-pattern present: A separate paid-only post is created instead of boosting the organic URL"}
def social_publisher_patterns_anti_tracking_skipped_decision(clean: bool) -> dict:
    """Decide the social_publisher_patterns anti-tracking_skipped decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: UTM or link tracking is omitted from published links"}
    return {"clean": False, "reason": "anti-pattern present: UTM or link tracking is omitted from published links"}
def social_publisher_patterns_anti_cross_posted_same_cadence_decision(clean: bool) -> dict:
    """Decide the social_publisher_patterns anti-cross_posted_same_cadence decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Content is cross-posted on one cadence without platform-native timing"}
    return {"clean": False, "reason": "anti-pattern present: Content is cross-posted on one cadence without platform-native timing"}
def social_publisher_patterns_anti_generic_hooks_decision(clean: bool) -> dict:
    """Decide the social_publisher_patterns anti-generic_hooks decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: The same generic hook is used on every platform"}
    return {"clean": False, "reason": "anti-pattern present: The same generic hook is used on every platform"}
def social_publisher_patterns_anti_boost_without_organic_decision(clean: bool) -> dict:
    """Decide the social_publisher_patterns anti-boost_without_organic decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: A paid boost runs before any organic version"}
    return {"clean": False, "reason": "anti-pattern present: A paid boost runs before any organic version"}
def social_publisher_patterns_anti_no_governance_check_decision(clean: bool) -> dict:
    """Decide the social_publisher_patterns anti-no_governance_check decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: The governance checklist is not run before publishing"}
    return {"clean": False, "reason": "anti-pattern present: The governance checklist is not run before publishing"}


@dataclass(frozen=True)
class SocialPublisherReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_social_publisher_code(code: str) -> SocialPublisherReview:
    area = classify_pattern_area(code)
    return SocialPublisherReview(
        area=area,
        anti_patterns=detect_anti_pattern(code),
        idiom=select_idiom(area),
    )


def format_review(review: SocialPublisherReview) -> str:
    lines = [
        "# Social Publisher Review",
        "",
        f"- area: {review.area}",
        f"- idiom: {review.idiom}",
        f"- anti-patterns: {', '.join(review.anti_patterns) if review.anti_patterns else 'none'}",
    ]
    return "\n".join(lines)
