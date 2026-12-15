"""S162: financial fraud and anti-money-laundering (AML) security.

Encodes the financial-crime object model: transactions,
transaction-pattern signals (velocity, geo-jump, structuring),
KYC identity verification, sanctions screening, AML alert
prioritization, and financial-fraud risk scoring.

Dependency-free (stdlib only).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Tuple

__all__ = [
    "Transaction",
    "CustomerIdentity",
    "SanctionsEntry",
    "TransactionVerdict",
    "KycVerdict",
    "SanctionsVerdict",
    "FraudRisk",
    "FinancialFraudError",
    "check_transaction",
    "check_kyc",
    "check_sanctions",
    "score_fraud_risk",
]


class FinancialFraudError(ValueError):
    """Raised on invalid financial-fraud model input."""


@dataclass(frozen=True)
class Transaction:
    transaction_id: str
    amount: float
    currency: str
    channel: str
    counterparty: str
    timestamp_hour: int

    def __post_init__(self) -> None:
        if not self.transaction_id:
            raise FinancialFraudError("transaction_id is required")
        if self.amount < 0.0:
            raise FinancialFraudError("amount must be non-negative")
        if not 0 <= self.timestamp_hour <= 23:
            raise FinancialFraudError("timestamp_hour must be 0-23")


@dataclass(frozen=True)
class CustomerIdentity:
    customer_id: str
    kyc_verified: bool
    risk_tier: str = "standard"

    def __post_init__(self) -> None:
        if not self.customer_id:
            raise FinancialFraudError("customer_id is required")
        if self.risk_tier not in ("standard", "high",
                                   "politically-exposed"):
            raise FinancialFraudError("invalid risk tier")


@dataclass(frozen=True)
class SanctionsEntry:
    entry_id: str
    name: str
    program: str
    matched: bool = False


@dataclass(frozen=True)
class TransactionVerdict:
    safe: bool
    reasons: Tuple[str, ...] = ()


@dataclass(frozen=True)
class KycVerdict:
    verified: bool
    reasons: Tuple[str, ...] = ()


@dataclass(frozen=True)
class SanctionsVerdict:
    clear: bool
    reasons: Tuple[str, ...] = ()


@dataclass(frozen=True)
class FraudRisk:
    score: float
    level: str
    factors: Tuple[str, ...] = ()


def check_transaction(tx: Transaction,
                      daily_velocity: float = 0.0,
                      prior_geo_regions: int = 1,
                      round_trip_hours: float = 0.0) -> TransactionVerdict:
    """Check a transaction against fraud signal thresholds:
    high-value round-trip, velocity, geo-jump, off-hours."""
    reasons: List[str] = []
    if tx.amount >= 10000.0 and round_trip_hours < 24.0:
        reasons.append("high-value-round-trip")
    if daily_velocity >= 50000.0:
        reasons.append("velocity-anomaly")
    if prior_geo_regions >= 3 and tx.channel == "international":
        reasons.append("geo-jump-anomaly")
    if tx.timestamp_hour < 6 or tx.timestamp_hour > 22:
        reasons.append("off-hours-transaction")
    return TransactionVerdict(safe=not reasons, reasons=tuple(reasons))


def check_kyc(identity: CustomerIdentity) -> KycVerdict:
    """Check KYC verification and risk-tier posture."""
    reasons: List[str] = []
    if not identity.kyc_verified:
        reasons.append("kyc-unverified")
    if identity.risk_tier == "politically-exposed" and \
            not identity.kyc_verified:
        reasons.append("pep-unverified")
    return KycVerdict(verified=not reasons, reasons=tuple(reasons))


def check_sanctions(name: str,
                    entries: Tuple[SanctionsEntry, ...]) -> SanctionsVerdict:
    """Screen a counterparty name against sanctions entries."""
    reasons: List[str] = []
    for entry in entries:
        if entry.name.lower() == name.lower() or \
                (entry.matched and entry.name in name):
            reasons.append(f"sanctions-match:{entry.program}")
    return SanctionsVerdict(clear=not reasons, reasons=tuple(reasons))


def score_fraud_risk(tx: TransactionVerdict,
                     kyc: KycVerdict,
                     sanctions: SanctionsVerdict,
                     structuring_suspected: bool) -> FraudRisk:
    """Score financial-fraud risk from transaction signals, KYC,
    sanctions screening, and structuring posture."""
    score = 0.0
    factors: List[str] = []
    if not sanctions.clear:
        score += 40.0
        factors.extend(sanctions.reasons)
    if not tx.safe:
        score += 25.0
        factors.extend(tx.reasons)
    if structuring_suspected:
        score += 20.0
        factors.append("structuring-suspected")
    if not kyc.verified:
        score += 15.0
        factors.extend(kyc.reasons)
    score = min(score, 100.0)
    if score >= 70:
        level = "critical"
    elif score >= 40:
        level = "high"
    elif score >= 20:
        level = "medium"
    else:
        level = "low"
    return FraudRisk(score, level, tuple(factors))
