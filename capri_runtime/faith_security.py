"""
S200 — Faith, charity, and nonprofit-organization security.

Religious institutions, charities, and nonprofits manage donations,
member/community records, and community-facility access whose
integrity affects donor trust, community safety, and organizational
reputation. This module models the security posture of a faith/charity
operation, the verification surfaces of donations, community records,
and facility handling, and a composite faith-organization risk score.

Dependency-free, stdlib-only; deterministic and side-effect free.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


class FaithError(Exception):
    """Raised for invalid faith-organization-security inputs."""


@dataclass(frozen=True)
class DonationRecord:
    """A donation/contribution record with its integrity posture."""
    donation_id: str
    amount_verified: bool
    donor_data_encrypted: bool
    receipt_integrity_verified: bool
    audit_logged: bool


    def __post_init__(self) -> None:
        if not self.donation_id or not self.donation_id.strip():
            raise FaithError("DonationRecord requires a donation_id")


@dataclass(frozen=True)
class CommunityRecord:
    """A member/community record with its confidentiality posture."""
    record_id: str
    data_encrypted: bool
    access_restricted: bool
    integrity_verified: bool
    access_audited: bool


    def __post_init__(self) -> None:
        if not self.record_id or not self.record_id.strip():
            raise FaithError("CommunityRecord requires a record_id")


@dataclass(frozen=True)
class FaithOperation:
    """A faith/charity workflow combining donations and community."""
    operation_id: str
    donation: DonationRecord
    community: CommunityRecord
    facility_access_controlled: bool
    governance_audited: bool


    def __post_init__(self) -> None:
        if not self.operation_id or not self.operation_id.strip():
            raise FaithError("FaithOperation requires an operation_id")


@dataclass(frozen=True)
class DonationVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class CommunityVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class FaithRisk:
    score: float
    level: str
    factors: List[str] = field(default_factory=list)


def check_donation(donation: DonationRecord) -> DonationVerdict:
    reasons: List[str] = []
    if not donation.amount_verified:
        reasons.append("donation-amount-unverified")
    if not donation.donor_data_encrypted:
        reasons.append("donor-data-unencrypted")
    if not donation.receipt_integrity_verified:
        reasons.append("receipt-integrity-unverified")
    if not donation.audit_logged:
        reasons.append("donation-not-audited")
    return DonationVerdict(not reasons, reasons)


def check_community(community: CommunityRecord) -> CommunityVerdict:
    reasons: List[str] = []
    if not community.data_encrypted:
        reasons.append("community-data-unencrypted")
    if not community.access_restricted:
        reasons.append("community-access-unrestricted")
    if not community.integrity_verified:
        reasons.append("community-integrity-unverified")
    if not community.access_audited:
        reasons.append("community-not-audited")
    return CommunityVerdict(not reasons, reasons)


def score_faith_risk(
    operation: FaithOperation, donation_verdict: DonationVerdict,
    community_verdict: CommunityVerdict, misappropriation: bool = False,
) -> FaithRisk:
    """Score a faith/charity operation's security risk (0-100)."""
    score = 0.0
    factors: List[str] = []
    if misappropriation:
        score += 30.0
        factors.append("funds-misappropriation")
    for reason in donation_verdict.reasons:
        score += 20.0
        factors.append(reason)
    for reason in community_verdict.reasons:
        score += 20.0
        factors.append(reason)
    if not operation.facility_access_controlled:
        score += 15.0
        factors.append("facility-access-uncontrolled")
    if not operation.governance_audited:
        score += 10.0
        factors.append("governance-unaudited")
    score = min(score, 100.0)
    if score >= 70.0:
        level = "critical"
    elif score >= 40.0:
        level = "high"
    elif score >= 20.0:
        level = "medium"
    else:
        level = "low"
    return FaithRisk(score, level, factors)


__all__ = [
    "DonationRecord",
    "CommunityRecord",
    "FaithOperation",
    "FaithError",
    "DonationVerdict",
    "CommunityVerdict",
    "FaithRisk",
    "check_donation",
    "check_community",
    "score_faith_risk",
]
