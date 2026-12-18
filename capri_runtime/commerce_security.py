"""
S194 — Commerce and online-marketplace security.

Online commerce and marketplace platforms handle transactions,
merchant/seller identity, product listings, and buyer data whose
integrity affects trust, fraud prevention, and platform reputation.
This module models the security posture of a commerce operation, the
verification surfaces of transaction, seller, and listing handling,
and a composite commerce-security risk score.

Dependency-free, stdlib-only; deterministic and side-effect free.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


class CommerceError(Exception):
    """Raised for invalid commerce-security inputs."""


@dataclass(frozen=True)
class CommerceTransaction:
    """A marketplace transaction with its integrity posture."""
    transaction_id: str
    payment_authenticated: bool
    transaction_integrity_verified: bool
    dispute_recorded: bool
    data_encrypted: bool


    def __post_init__(self) -> None:
        if not self.transaction_id or not self.transaction_id.strip():
            raise CommerceError("CommerceTransaction requires a transaction_id")


@dataclass(frozen=True)
class SellerRecord:
    """A marketplace seller/merchant record with its verification posture."""
    seller_id: str
    identity_verified: bool
    listings_authenticity_checked: bool
    access_controlled: bool
    reputation_audited: bool


    def __post_init__(self) -> None:
        if not self.seller_id or not self.seller_id.strip():
            raise CommerceError("SellerRecord requires a seller_id")


@dataclass(frozen=True)
class CommerceOperation:
    """A commerce workflow combining a transaction and a seller record."""
    operation_id: str
    transaction: CommerceTransaction
    seller: SellerRecord
    platform_fraud_detected: bool
    buyer_protection_active: bool


    def __post_init__(self) -> None:
        if not self.operation_id or not self.operation_id.strip():
            raise CommerceError("CommerceOperation requires an operation_id")


@dataclass(frozen=True)
class TransactionVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class SellerVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class CommerceRisk:
    score: float
    level: str
    factors: List[str] = field(default_factory=list)


def check_transaction(transaction: CommerceTransaction) -> TransactionVerdict:
    reasons: List[str] = []
    if not transaction.payment_authenticated:
        reasons.append("payment-unauthenticated")
    if not transaction.transaction_integrity_verified:
        reasons.append("transaction-integrity-unverified")
    if not transaction.dispute_recorded:
        reasons.append("dispute-not-recorded")
    if not transaction.data_encrypted:
        reasons.append("transaction-data-unencrypted")
    return TransactionVerdict(not reasons, reasons)


def check_seller(seller: SellerRecord) -> SellerVerdict:
    reasons: List[str] = []
    if not seller.identity_verified:
        reasons.append("seller-identity-unverified")
    if not seller.listings_authenticity_checked:
        reasons.append("listings-authenticity-unchecked")
    if not seller.access_controlled:
        reasons.append("seller-access-uncontrolled")
    if not seller.reputation_audited:
        reasons.append("seller-reputation-unaudited")
    return SellerVerdict(not reasons, reasons)


def score_commerce_risk(
    operation: CommerceOperation, transaction_verdict: TransactionVerdict,
    seller_verdict: SellerVerdict, fraud: bool = False,
) -> CommerceRisk:
    """Score a commerce operation's security risk (0-100)."""
    score = 0.0
    factors: List[str] = []
    if fraud:
        score += 30.0
        factors.append("marketplace-fraud")
    for reason in transaction_verdict.reasons:
        score += 20.0
        factors.append(reason)
    for reason in seller_verdict.reasons:
        score += 20.0
        factors.append(reason)
    if operation.platform_fraud_detected:
        score += 15.0
        factors.append("fraud-detected")
    if not operation.buyer_protection_active:
        score += 10.0
        factors.append("buyer-protection-inactive")
    score = min(score, 100.0)
    if score >= 70.0:
        level = "critical"
    elif score >= 40.0:
        level = "high"
    elif score >= 20.0:
        level = "medium"
    else:
        level = "low"
    return CommerceRisk(score, level, factors)


__all__ = [
    "CommerceTransaction",
    "SellerRecord",
    "CommerceOperation",
    "CommerceError",
    "TransactionVerdict",
    "SellerVerdict",
    "CommerceRisk",
    "check_transaction",
    "check_seller",
    "score_commerce_risk",
]
