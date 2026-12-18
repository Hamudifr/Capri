"""
S192 — Tax and fiscal-administration security.

Tax and fiscal systems process revenue collection, taxpayer records, and
fiscal reporting whose integrity affects government revenue,
compliance, and public trust. This module models the security posture
of a tax/fiscal operation, the verification surfaces of filing,
collection, and reporting handling, and a composite tax-security risk
score.

Dependency-free, stdlib-only; deterministic and side-effect free.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


class TaxError(Exception):
    """Raised for invalid tax-security inputs."""


@dataclass(frozen=True)
class TaxFiling:
    """A taxpayer filing with its integrity and confidentiality posture."""
    filing_id: str
    filing_integrity_verified: bool
    taxpayer_identity_verified: bool
    data_encrypted: bool
    access_restricted: bool


    def __post_init__(self) -> None:
        if not self.filing_id or not self.filing_id.strip():
            raise TaxError("TaxFiling requires a filing_id")


@dataclass(frozen=True)
class RevenueRecord:
    """A revenue/collection record with its handling posture."""
    record_id: str
    amount_verified: bool
    payment_authenticated: bool
    reconciliation_performed: bool
    audit_logged: bool


    def __post_init__(self) -> None:
        if not self.record_id or not self.record_id.strip():
            raise TaxError("RevenueRecord requires a record_id")


@dataclass(frozen=True)
class TaxOperation:
    """A tax workflow combining a filing and a revenue record."""
    operation_id: str
    filing: TaxFiling
    revenue: RevenueRecord
    reporting_integrity_checked: bool
    system_access_controlled: bool


    def __post_init__(self) -> None:
        if not self.operation_id or not self.operation_id.strip():
            raise TaxError("TaxOperation requires an operation_id")


@dataclass(frozen=True)
class FilingVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class RevenueVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class TaxRisk:
    score: float
    level: str
    factors: List[str] = field(default_factory=list)


def check_filing(filing: TaxFiling) -> FilingVerdict:
    reasons: List[str] = []
    if not filing.filing_integrity_verified:
        reasons.append("filing-integrity-unverified")
    if not filing.taxpayer_identity_verified:
        reasons.append("taxpayer-identity-unverified")
    if not filing.data_encrypted:
        reasons.append("filing-data-unencrypted")
    if not filing.access_restricted:
        reasons.append("filing-access-unrestricted")
    return FilingVerdict(not reasons, reasons)


def check_revenue(revenue: RevenueRecord) -> RevenueVerdict:
    reasons: List[str] = []
    if not revenue.amount_verified:
        reasons.append("revenue-amount-unverified")
    if not revenue.payment_authenticated:
        reasons.append("payment-unauthenticated")
    if not revenue.reconciliation_performed:
        reasons.append("reconciliation-not-performed")
    if not revenue.audit_logged:
        reasons.append("revenue-not-audited")
    return RevenueVerdict(not reasons, reasons)


def score_tax_risk(
    operation: TaxOperation, filing_verdict: FilingVerdict,
    revenue_verdict: RevenueVerdict, fraud: bool = False,
) -> TaxRisk:
    """Score a tax operation's security risk (0-100)."""
    score = 0.0
    factors: List[str] = []
    if fraud:
        score += 30.0
        factors.append("tax-fraud")
    for reason in filing_verdict.reasons:
        score += 20.0
        factors.append(reason)
    for reason in revenue_verdict.reasons:
        score += 20.0
        factors.append(reason)
    if not operation.reporting_integrity_checked:
        score += 15.0
        factors.append("reporting-integrity-unchecked")
    if not operation.system_access_controlled:
        score += 10.0
        factors.append("system-access-uncontrolled")
    score = min(score, 100.0)
    if score >= 70.0:
        level = "critical"
    elif score >= 40.0:
        level = "high"
    elif score >= 20.0:
        level = "medium"
    else:
        level = "low"
    return TaxRisk(score, level, factors)


__all__ = [
    "TaxFiling",
    "RevenueRecord",
    "TaxOperation",
    "TaxError",
    "FilingVerdict",
    "RevenueVerdict",
    "TaxRisk",
    "check_filing",
    "check_revenue",
    "score_tax_risk",
]
