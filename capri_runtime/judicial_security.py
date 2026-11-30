"""
S204 — Judicial and court-system security.

Courts and judicial systems manage case records, hearings, judgments,
and judicial officers whose integrity affects the rule of law, due
process, and public trust. This module models the security posture of a
judicial operation, the verification surfaces of case records, hearings,
and judicial handling, and a composite judicial-security risk score.

Dependency-free, stdlib-only; deterministic and side-effect free.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


class JudicialError(Exception):
    """Raised for invalid judicial-security inputs."""


@dataclass(frozen=True)
class CaseDocket:
    """A court case docket with its integrity and access posture."""
    docket_id: str
    record_integrity_verified: bool
    access_restricted: bool
    audit_logged: bool
    confidentiality_protected: bool


    def __post_init__(self) -> None:
        if not self.docket_id or not self.docket_id.strip():
            raise JudicialError("CaseDocket requires a docket_id")


@dataclass(frozen=True)
class HearingSession:
    """A court hearing session with its proceeding integrity posture."""
    hearing_id: str
    proceeding_integrity_verified: bool
    recording_secured: bool
    participant_access_controlled: bool
    ruling_integrity_checked: bool


    def __post_init__(self) -> None:
        if not self.hearing_id or not self.hearing_id.strip():
            raise JudicialError("HearingSession requires a hearing_id")


@dataclass(frozen=True)
class JudicialOperation:
    """A judicial workflow combining a docket and a hearing."""
    operation_id: str
    docket: CaseDocket
    hearing: HearingSession
    judicial_officer_credentials_verified: bool
    public_record_integrity_checked: bool


    def __post_init__(self) -> None:
        if not self.operation_id or not self.operation_id.strip():
            raise JudicialError("JudicialOperation requires an operation_id")


@dataclass(frozen=True)
class DocketVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class HearingVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class JudicialRisk:
    score: float
    level: str
    factors: List[str] = field(default_factory=list)


def check_docket(docket: CaseDocket) -> DocketVerdict:
    reasons: List[str] = []
    if not docket.record_integrity_verified:
        reasons.append("docket-integrity-unverified")
    if not docket.access_restricted:
        reasons.append("docket-access-unrestricted")
    if not docket.audit_logged:
        reasons.append("docket-not-audited")
    if not docket.confidentiality_protected:
        reasons.append("docket-confidentiality-unprotected")
    return DocketVerdict(not reasons, reasons)


def check_hearing(hearing: HearingSession) -> HearingVerdict:
    reasons: List[str] = []
    if not hearing.proceeding_integrity_verified:
        reasons.append("proceeding-integrity-unverified")
    if not hearing.recording_secured:
        reasons.append("hearing-recording-unsecured")
    if not hearing.participant_access_controlled:
        reasons.append("participant-access-uncontrolled")
    if not hearing.ruling_integrity_checked:
        reasons.append("ruling-integrity-unchecked")
    return HearingVerdict(not reasons, reasons)


def score_judicial_risk(
    operation: JudicialOperation, docket_verdict: DocketVerdict,
    hearing_verdict: HearingVerdict, tampering: bool = False,
) -> JudicialRisk:
    """Score a judicial operation's security risk (0-100)."""
    score = 0.0
    factors: List[str] = []
    if tampering:
        score += 30.0
        factors.append("judicial-record-tampering")
    for reason in docket_verdict.reasons:
        score += 20.0
        factors.append(reason)
    for reason in hearing_verdict.reasons:
        score += 20.0
        factors.append(reason)
    if not operation.judicial_officer_credentials_verified:
        score += 15.0
        factors.append("officer-credentials-unverified")
    if not operation.public_record_integrity_checked:
        score += 10.0
        factors.append("public-record-integrity-unchecked")
    score = min(score, 100.0)
    if score >= 70.0:
        level = "critical"
    elif score >= 40.0:
        level = "high"
    elif score >= 20.0:
        level = "medium"
    else:
        level = "low"
    return JudicialRisk(score, level, factors)


__all__ = [
    "CaseDocket",
    "HearingSession",
    "JudicialOperation",
    "JudicialError",
    "DocketVerdict",
    "HearingVerdict",
    "JudicialRisk",
    "check_docket",
    "check_hearing",
    "score_judicial_risk",
]
