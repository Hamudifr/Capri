"""S170: market and trading-system security.

Encodes the trading object model: order-entry integrity, market-data
feed integrity, settlement posture, exchange access control, and
market risk scoring.

Dependency-free (stdlib only).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Tuple

__all__ = [
    "TradingOrder",
    "MarketDataFeed",
    "SettlementRecord",
    "MarketError",
    "OrderVerdict",
    "FeedVerdict",
    "SettlementVerdict",
    "MarketRisk",
    "check_order",
    "check_feed",
    "check_settlement",
    "score_market_risk",
]


class MarketError(ValueError):
    """Raised on invalid market-model input."""


@dataclass(frozen=True)
class TradingOrder:
    order_id: str
    symbol: str
    quantity: float
    price: float
    signed: bool
    authenticated: bool

    def __post_init__(self) -> None:
        if not self.order_id:
            raise MarketError("order_id is required")
        if self.quantity <= 0.0 or self.price <= 0.0:
            raise MarketError("quantity and price must be positive")


@dataclass(frozen=True)
class MarketDataFeed:
    feed_id: str
    sequence_gap_free: bool
    encrypted: bool
    authenticated: bool
    last_sequence: int = 0


@dataclass(frozen=True)
class SettlementRecord:
    settlement_id: str
    matched: bool
    confirmed: bool
    reconciled: bool


@dataclass(frozen=True)
class OrderVerdict:
    safe: bool
    reasons: Tuple[str, ...] = ()


@dataclass(frozen=True)
class FeedVerdict:
    safe: bool
    reasons: Tuple[str, ...] = ()


@dataclass(frozen=True)
class SettlementVerdict:
    safe: bool
    reasons: Tuple[str, ...] = ()


@dataclass(frozen=True)
class MarketRisk:
    score: float
    level: str
    factors: Tuple[str, ...] = ()


def check_order(order: TradingOrder) -> OrderVerdict:
    """Check an order's signature and authentication posture."""
    reasons: List[str] = []
    if not order.signed:
        reasons.append("order-unsigned")
    if not order.authenticated:
        reasons.append("order-unauthenticated")
    return OrderVerdict(safe=not reasons, reasons=tuple(reasons))


def check_feed(feed: MarketDataFeed) -> FeedVerdict:
    """Check a market-data feed's sequence and transport posture."""
    reasons: List[str] = []
    if not feed.sequence_gap_free:
        reasons.append("feed-sequence-gap")
    if not feed.encrypted:
        reasons.append("feed-unencrypted")
    if not feed.authenticated:
        reasons.append("feed-unauthenticated")
    return FeedVerdict(safe=not reasons, reasons=tuple(reasons))


def check_settlement(record: SettlementRecord) -> SettlementVerdict:
    """Check a settlement record's match, confirmation, and
    reconciliation posture."""
    reasons: List[str] = []
    if not record.matched:
        reasons.append("settlement-unmatched")
    if not record.confirmed:
        reasons.append("settlement-unconfirmed")
    if not record.reconciled:
        reasons.append("settlement-unreconciled")
    return SettlementVerdict(safe=not reasons, reasons=tuple(reasons))


def score_market_risk(order: OrderVerdict,
                      feed: FeedVerdict,
                      settlement: SettlementVerdict,
                      order_rejected: bool) -> MarketRisk:
    """Score market risk from order, feed, settlement, and rejection
    posture."""
    score = 0.0
    factors: List[str] = []
    if order_rejected:
        score += 30.0
        factors.append("order-rejected")
    if not order.safe:
        score += 30.0
        factors.extend(order.reasons)
    if not feed.safe:
        score += 25.0
        factors.extend(feed.reasons)
    if not settlement.safe:
        score += 20.0
        factors.extend(settlement.reasons)
    score = min(score, 100.0)
    if score >= 70:
        level = "critical"
    elif score >= 40:
        level = "high"
    elif score >= 20:
        level = "medium"
    else:
        level = "low"
    return MarketRisk(score, level, tuple(factors))
