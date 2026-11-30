"""
S191 — Immigration and identity-document security.

Immigration, visa, passport, and citizenship systems determine who may
enter and reside in a country; their integrity affects border
security, identity management, and the rule of law. This module models
the security posture of an immigration operation, the verification
surfaces of document, adjudication, and registry handling, and a
composite immigration-security risk score.

Dependency-free, stdlib-only; deterministic and side-effect free.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


class ImmigrationError(Exception):
    """Raised for invalid immigration-security inputs."""


@dataclass(frozen=True)
class IdentityDocument:
    """A passport/visa/identity document with its integrity posture."""
    document_id: str
    document_authentic: bool
    issuer_verified: bool
    integrity_verified: bool
    access_restricted: bool


    def __post_init__(self) -> None:
        if not self.document_id or not self.document_id.strip():
            raise ImmigrationError("IdentityDocument requires a document_id")


@dataclass(frozen=True)
class AdjudicationRecord:
    """An immigration adjudication/case record with its handling posture."""
    case_id: str
    applicant_identity_verified: bool
    decision_integrity_checked: bool
    audit_logged: bool
    access_controlled: bool


    def __post_init__(self) -> None:
        if not self.case_id or not self.case_id.strip():
            raise ImmigrationError("AdjudicationRecord requires a case_id")


@dataclass(frozen=True)
class ImmigrationOperation:
    """An immigration workflow combining a document and a case."""
    operation_id: str
    document: IdentityDocument
    case: AdjudicationRecord
    registry_integrity_checked: bool
    biometric_verification_performed: bool


    def __post_init__(self) -> None:
        if not self.operation_id or not self.operation_id.strip():
            raise ImmigrationError("ImmigrationOperation requires an operation_id")


@dataclass(frozen=True)
class DocumentVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class AdjudicationVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class ImmigrationRisk:
    score: float
    level: str
    factors: List[str] = field(default_factory=list)


def check_document(document: IdentityDocument) -> DocumentVerdict:
    reasons: List[str] = []
    if not document.document_authentic:
        reasons.append("document-not-authentic")
    if not document.issuer_verified:
        reasons.append("issuer-unverified")
    if not document.integrity_verified:
        reasons.append("document-integrity-unverified")
    if not document.access_restricted:
        reasons.append("document-access-unrestricted")
    return DocumentVerdict(not reasons, reasons)


def check_adjudication(case: AdjudicationRecord) -> AdjudicationVerdict:
    reasons: List[str] = []
    if not case.applicant_identity_verified:
        reasons.append("applicant-identity-unverified")
    if not case.decision_integrity_checked:
        reasons.append("decision-integrity-unchecked")
    if not case.audit_logged:
        reasons.append("adjudication-not-audited")
    if not case.access_controlled:
        reasons.append("adjudication-access-uncontrolled")
    return AdjudicationVerdict(not reasons, reasons)


def score_immigration_risk(
    operation: ImmigrationOperation, document_verdict: DocumentVerdict,
    adjudication_verdict: AdjudicationVerdict, forgery: bool = False,
) -> ImmigrationRisk:
    """Score an immigration operation's security risk (0-100)."""
    score = 0.0
    factors: List[str] = []
    if forgery:
        score += 30.0
        factors.append("document-forgery")
    for reason in document_verdict.reasons:
        score += 20.0
        factors.append(reason)
    for reason in adjudication_verdict.reasons:
        score += 20.0
        factors.append(reason)
    if not operation.registry_integrity_checked:
        score += 15.0
        factors.append("registry-integrity-unchecked")
    if not operation.biometric_verification_performed:
        score += 10.0
        factors.append("biometric-verification-not-performed")
    score = min(score, 100.0)
    if score >= 70.0:
        level = "critical"
    elif score >= 40.0:
        level = "high"
    elif score >= 20.0:
        level = "medium"
    else:
        level = "low"
    return ImmigrationRisk(score, level, factors)


__all__ = [
    "IdentityDocument",
    "AdjudicationRecord",
    "ImmigrationOperation",
    "ImmigrationError",
    "DocumentVerdict",
    "AdjudicationVerdict",
    "ImmigrationRisk",
    "check_document",
    "check_adjudication",
    "score_immigration_risk",
]
