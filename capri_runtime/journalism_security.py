"""
S218 — Journalism and press-freedom security.

Journalism operates under threats to press freedom: source
confidentiality, newsroom integrity, reporter physical safety, and
attacks on the accuracy of reporting. This module models the security
posture of a journalistic operation, the verification surfaces of
source protection, newsroom integrity, and reporting integrity, and a
composite journalism-security risk score.

Dependency-free, stdlib-only; deterministic and side-effect free.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


class JournalismError(Exception):
    """Raised for invalid journalism-security inputs."""


@dataclass(frozen=True)
class SourceProtection:
    """A source-protection arrangement with its confidentiality posture."""
    protection_id: str
    source_identity_protected: bool
    communications_secured: bool
    access_restricted: bool
    audit_logged: bool


    def __post_init__(self) -> None:
        if not self.protection_id or not self.protection_id.strip():
            raise JournalismError("SourceProtection requires a protection_id")


@dataclass(frozen=True)
class NewsroomIntegrity:
    """A newsroom with its editorial and physical-security posture."""
    newsroom_id: str
    editorial_integrity_verified: bool
    access_controlled: bool
    reporting_verified: bool
    surveillance_detected: bool


    def __post_init__(self) -> None:
        if not self.newsroom_id or not self.newsroom_id.strip():
            raise JournalismError("NewsroomIntegrity requires a newsroom_id")


@dataclass(frozen=True)
class JournalismOperation:
    """A journalistic workflow combining source protection and newsroom."""
    operation_id: str
    source: SourceProtection
    newsroom: NewsroomIntegrity
    reporter_safety_active: bool
    legal_defense_ready: bool


    def __post_init__(self) -> None:
        if not self.operation_id or not self.operation_id.strip():
            raise JournalismError("JournalismOperation requires an operation_id")


@dataclass(frozen=True)
class SourceVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class NewsroomVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class JournalismRisk:
    score: float
    level: str
    factors: List[str] = field(default_factory=list)


def check_source(source: SourceProtection) -> SourceVerdict:
    reasons: List[str] = []
    if not source.source_identity_protected:
        reasons.append("source-identity-unprotected")
    if not source.communications_secured:
        reasons.append("source-communications-unsecured")
    if not source.access_restricted:
        reasons.append("source-access-unrestricted")
    if not source.audit_logged:
        reasons.append("source-not-audited")
    return SourceVerdict(not reasons, reasons)


def check_newsroom(newsroom: NewsroomIntegrity) -> NewsroomVerdict:
    reasons: List[str] = []
    if not newsroom.editorial_integrity_verified:
        reasons.append("editorial-integrity-unverified")
    if not newsroom.access_controlled:
        reasons.append("newsroom-access-uncontrolled")
    if not newsroom.reporting_verified:
        reasons.append("reporting-unverified")
    if not newsroom.surveillance_detected:
        reasons.append("surveillance-undetected")
    return NewsroomVerdict(not reasons, reasons)


def score_journalism_risk(
    operation: JournalismOperation, source_verdict: SourceVerdict,
    newsroom_verdict: NewsroomVerdict, attack: bool = False,
) -> JournalismRisk:
    """Score a journalistic operation's security risk (0-100)."""
    score = 0.0
    factors: List[str] = []
    if attack:
        score += 30.0
        factors.append("press-attack")
    for reason in source_verdict.reasons:
        score += 20.0
        factors.append(reason)
    for reason in newsroom_verdict.reasons:
        score += 20.0
        factors.append(reason)
    if not operation.reporter_safety_active:
        score += 15.0
        factors.append("reporter-safety-inactive")
    if not operation.legal_defense_ready:
        score += 10.0
        factors.append("legal-defense-unready")
    score = min(score, 100.0)
    if score >= 70.0:
        level = "critical"
    elif score >= 40.0:
        level = "high"
    elif score >= 20.0:
        level = "medium"
    else:
        level = "low"
    return JournalismRisk(score, level, factors)


__all__ = [
    "SourceProtection",
    "NewsroomIntegrity",
    "JournalismOperation",
    "JournalismError",
    "SourceVerdict",
    "NewsroomVerdict",
    "JournalismRisk",
    "check_source",
    "check_newsroom",
    "score_journalism_risk",
]
