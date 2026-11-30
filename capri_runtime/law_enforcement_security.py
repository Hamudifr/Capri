"""
S181 — Law-enforcement and judicial-system security.

Police, court, and corrections systems manage arrests, evidence,
judgments, and incarceration — decisions with severe consequences that
demand strong evidence-integrity, evidence-chain-of-custody, and
access-control guarantees. This module models the security posture of
a law-enforcement/judicial workflow, the verification surfaces of
evidence, records, and custody, and a composite law-enforcement risk
score.

Dependency-free, stdlib-only; deterministic and side-effect free.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


class LawEnforcementError(Exception):
    """Raised for invalid law-enforcement-security inputs."""


@dataclass(frozen=True)
class EvidenceRecord:
    """An item of evidence with its integrity and custody posture."""
    evidence_id: str
    collected_securely: bool
    sealed_and_logged: bool
    integrity_verified: bool
    access_restricted: bool


    def __post_init__(self) -> None:
        if not self.evidence_id or not self.evidence_id.strip():
            raise LawEnforcementError("EvidenceRecord requires an evidence_id")


@dataclass(frozen=True)
class CustodyEvent:
    """A custody transfer or detention event in the judicial workflow."""
    event_id: str
    detainee_identified: bool
    transfer_documented: bool
    custody_location_verified: bool
    authorized_personnel_only: bool


    def __post_init__(self) -> None:
        if not self.event_id or not self.event_id.strip():
            raise LawEnforcementError("CustodyEvent requires an event_id")


@dataclass(frozen=True)
class LawEnforcementOperation:
    """A law-enforcement workflow combining evidence and custody."""
    operation_id: str
    evidence: EvidenceRecord
    custody: CustodyEvent
    court_record_integrity_checked: bool
    personnel_credentials_verified: bool


    def __post_init__(self) -> None:
        if not self.operation_id or not self.operation_id.strip():
            raise LawEnforcementError(
                "LawEnforcementOperation requires an operation_id")


@dataclass(frozen=True)
class EvidenceVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class CustodyVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class LawEnforcementRisk:
    score: float
    level: str
    factors: List[str] = field(default_factory=list)


def check_evidence(evidence: EvidenceRecord) -> EvidenceVerdict:
    reasons: List[str] = []
    if not evidence.collected_securely:
        reasons.append("evidence-collection-insecure")
    if not evidence.sealed_and_logged:
        reasons.append("evidence-not-sealed")
    if not evidence.integrity_verified:
        reasons.append("evidence-integrity-unverified")
    if not evidence.access_restricted:
        reasons.append("evidence-access-unrestricted")
    return EvidenceVerdict(not reasons, reasons)


def check_custody(custody: CustodyEvent) -> CustodyVerdict:
    reasons: List[str] = []
    if not custody.detainee_identified:
        reasons.append("detainee-unidentified")
    if not custody.transfer_documented:
        reasons.append("transfer-undocumented")
    if not custody.custody_location_verified:
        reasons.append("custody-location-unverified")
    if not custody.authorized_personnel_only:
        reasons.append("nonauthorized-access")
    return CustodyVerdict(not reasons, reasons)


def score_law_enforcement_risk(
    operation: LawEnforcementOperation, evidence_verdict: EvidenceVerdict,
    custody_verdict: CustodyVerdict, integrity_breach: bool = False,
) -> LawEnforcementRisk:
    """Score a law-enforcement workflow's security risk (0-100)."""
    score = 0.0
    factors: List[str] = []
    if integrity_breach:
        score += 30.0
        factors.append("records-integrity-breach")
    for reason in evidence_verdict.reasons:
        score += 20.0
        factors.append(reason)
    for reason in custody_verdict.reasons:
        score += 20.0
        factors.append(reason)
    if not operation.court_record_integrity_checked:
        score += 15.0
        factors.append("court-records-unchecked")
    if not operation.personnel_credentials_verified:
        score += 10.0
        factors.append("personnel-credentials-unverified")
    score = min(score, 100.0)
    if score >= 70.0:
        level = "critical"
    elif score >= 40.0:
        level = "high"
    elif score >= 20.0:
        level = "medium"
    else:
        level = "low"
    return LawEnforcementRisk(score, level, factors)


__all__ = [
    "EvidenceRecord",
    "CustodyEvent",
    "LawEnforcementOperation",
    "LawEnforcementError",
    "EvidenceVerdict",
    "CustodyVerdict",
    "LawEnforcementRisk",
    "check_evidence",
    "check_custody",
    "score_law_enforcement_risk",
]
