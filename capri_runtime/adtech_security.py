"""S171: recommendation and ad-tech security.

Encodes the ad-tech object model: ad-delivery integrity, bidding
integrity, tracking/privacy posture, recommendation-manipulation
signals, and ad-tech risk scoring.

Dependency-free (stdlib only).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Tuple

__all__ = [
    "AdImpression",
    "AdBid",
    "RecommendationProfile",
    "AdtechError",
    "ImpressionVerdict",
    "BidVerdict",
    "ProfileVerdict",
    "AdtechRisk",
    "check_impression",
    "check_bid",
    "check_profile",
    "score_adtech_risk",
]


class AdtechError(ValueError):
    """Raised on invalid ad-tech model input."""


@dataclass(frozen=True)
class AdImpression:
    impression_id: str
    ad_id: str
    served_via_https: bool
    click_valid: bool
    viewability_verified: bool

    def __post_init__(self) -> None:
        if not self.impression_id:
            raise AdtechError("impression_id is required")


@dataclass(frozen=True)
class AdBid:
    bid_id: str
    bidder_id: str
    bid_amount: float
    signed: bool
    auction_verified: bool

    def __post_init__(self) -> None:
        if self.bid_amount < 0.0:
            raise AdtechError("bid_amount must be non-negative")


@dataclass(frozen=True)
class RecommendationProfile:
    profile_id: str
    consent_obtained: bool
    manipulated: bool
    explainable: bool
    diversity_preserved: bool


@dataclass(frozen=True)
class ImpressionVerdict:
    safe: bool
    reasons: Tuple[str, ...] = ()


@dataclass(frozen=True)
class BidVerdict:
    safe: bool
    reasons: Tuple[str, ...] = ()


@dataclass(frozen=True)
class ProfileVerdict:
    safe: bool
    reasons: Tuple[str, ...] = ()


@dataclass(frozen=True)
class AdtechRisk:
    score: float
    level: str
    factors: Tuple[str, ...] = ()


def check_impression(impression: AdImpression) -> ImpressionVerdict:
    """Check an ad impression's delivery integrity."""
    reasons: List[str] = []
    if not impression.served_via_https:
        reasons.append("impression-not-https")
    if not impression.click_valid:
        reasons.append("click-invalid")
    if not impression.viewability_verified:
        reasons.append("viewability-unverified")
    return ImpressionVerdict(safe=not reasons, reasons=tuple(reasons))


def check_bid(bid: AdBid) -> BidVerdict:
    """Check an ad bid's signature and auction verification."""
    reasons: List[str] = []
    if not bid.signed:
        reasons.append("bid-unsigned")
    if not bid.auction_verified:
        reasons.append("auction-not-verified")
    return BidVerdict(safe=not reasons, reasons=tuple(reasons))


def check_profile(profile: RecommendationProfile) -> ProfileVerdict:
    """Check a recommendation profile's consent and manipulation
    posture."""
    reasons: List[str] = []
    if not profile.consent_obtained:
        reasons.append("consent-missing")
    if profile.manipulated:
        reasons.append("recommendation-manipulated")
    if not profile.explainable:
        reasons.append("recommendation-not-explainable")
    if not profile.diversity_preserved:
        reasons.append("filter-bubble")
    return ProfileVerdict(safe=not reasons, reasons=tuple(reasons))


def score_adtech_risk(impression: ImpressionVerdict,
                      bid: BidVerdict,
                      profile: ProfileVerdict,
                      bot_traffic: bool) -> AdtechRisk:
    """Score ad-tech risk from impression, bid, profile, and bot-
    traffic posture."""
    score = 0.0
    factors: List[str] = []
    if bot_traffic:
        score += 30.0
        factors.append("bot-traffic")
    if not profile.safe:
        score += 25.0
        factors.extend(profile.reasons)
    if not impression.safe:
        score += 25.0
        factors.extend(impression.reasons)
    if not bid.safe:
        score += 20.0
        factors.extend(bid.reasons)
    score = min(score, 100.0)
    if score >= 70:
        level = "critical"
    elif score >= 40:
        level = "high"
    elif score >= 20:
        level = "medium"
    else:
        level = "low"
    return AdtechRisk(score, level, tuple(factors))
