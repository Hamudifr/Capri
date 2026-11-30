"""
S210 — Auction and trading-exchange security.

Auctions and trading exchanges settle high-value transfers whose
integrity depends on bid authenticity, settlement safety, and market
manipulation resistance. This module models the security posture of an
auction operation, the verification surfaces of bids, settlement, and
market conduct, and a composite auction-security risk score.

Dependency-free, stdlib-only; deterministic and side-effect free.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


class AuctionError(Exception):
    """Raised for invalid auction-security inputs."""


@dataclass(frozen=True)
class BidRecord:
    """A bid with its authenticity and integrity posture."""
    bid_id: str
    bidder_identity_verified: bool
    bid_integrity_verified: bool
    anti_spoofing_enabled: bool
    audit_logged: bool


    def __post_init__(self) -> None:
        if not self.bid_id or not self.bid_id.strip():
            raise AuctionError("BidRecord requires a bid_id")


@dataclass(frozen=True)
class Settlement:
    """A settlement with its safety and integrity posture."""
    settlement_id: str
    settlement_verified: bool
    transfer_authenticated: bool
    escrow_secured: bool
    reconciliation_complete: bool


    def __post_init__(self) -> None:
        if not self.settlement_id or not self.settlement_id.strip():
            raise AuctionError("Settlement requires a settlement_id")


@dataclass(frozen=True)
class AuctionOperation:
    """An auction workflow combining a bid and a settlement."""
    operation_id: str
    bid: BidRecord
    settlement: Settlement
    market_monitoring_active: bool
    manipulation_detection_active: bool


    def __post_init__(self) -> None:
        if not self.operation_id or not self.operation_id.strip():
            raise AuctionError("AuctionOperation requires an operation_id")


@dataclass(frozen=True)
class BidVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class SettlementVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class AuctionRisk:
    score: float
    level: str
    factors: List[str] = field(default_factory=list)


def check_bid(bid: BidRecord) -> BidVerdict:
    reasons: List[str] = []
    if not bid.bidder_identity_verified:
        reasons.append("bidder-identity-unverified")
    if not bid.bid_integrity_verified:
        reasons.append("bid-integrity-unverified")
    if not bid.anti_spoofing_enabled:
        reasons.append("bid-spoofing-possible")
    if not bid.audit_logged:
        reasons.append("bid-not-audited")
    return BidVerdict(not reasons, reasons)


def check_settlement(settlement: Settlement) -> SettlementVerdict:
    reasons: List[str] = []
    if not settlement.settlement_verified:
        reasons.append("settlement-unverified")
    if not settlement.transfer_authenticated:
        reasons.append("transfer-unauthenticated")
    if not settlement.escrow_secured:
        reasons.append("escrow-unsecured")
    if not settlement.reconciliation_complete:
        reasons.append("reconciliation-incomplete")
    return SettlementVerdict(not reasons, reasons)


def score_auction_risk(
    operation: AuctionOperation, bid_verdict: BidVerdict,
    settlement_verdict: SettlementVerdict, fraud: bool = False,
) -> AuctionRisk:
    """Score an auction operation's security risk (0-100)."""
    score = 0.0
    factors: List[str] = []
    if fraud:
        score += 30.0
        factors.append("auction-fraud")
    for reason in bid_verdict.reasons:
        score += 20.0
        factors.append(reason)
    for reason in settlement_verdict.reasons:
        score += 20.0
        factors.append(reason)
    if not operation.market_monitoring_active:
        score += 15.0
        factors.append("market-monitoring-inactive")
    if not operation.manipulation_detection_active:
        score += 10.0
        factors.append("manipulation-detection-inactive")
    score = min(score, 100.0)
    if score >= 70.0:
        level = "critical"
    elif score >= 40.0:
        level = "high"
    elif score >= 20.0:
        level = "medium"
    else:
        level = "low"
    return AuctionRisk(score, level, factors)


__all__ = [
    "BidRecord",
    "Settlement",
    "AuctionOperation",
    "AuctionError",
    "BidVerdict",
    "SettlementVerdict",
    "AuctionRisk",
    "check_bid",
    "check_settlement",
    "score_auction_risk",
]
