"""
S214 — Diplomacy and diplomatic-mission security.

Diplomatic missions (embassies and consulates) and diplomatic
operations carry privileges and immunities whose integrity depends on
facility security, diplomatic-communication confidentiality, and
personnel protection. This module models the security posture of a
diplomatic operation, the verification surfaces of mission facilities,
communications, and personnel, and a composite diplomacy-security risk
score.

Dependency-free, stdlib-only; deterministic and side-effect free.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


class DiplomacyError(Exception):
    """Raised for invalid diplomacy-security inputs."""


@dataclass(frozen=True)
class MissionFacility:
    """A diplomatic mission facility with its security posture."""
    facility_id: str
    compound_secured: bool
    access_controlled: bool
    surveillance_active: bool
    panic_alert_ready: bool


    def __post_init__(self) -> None:
        if not self.facility_id or not self.facility_id.strip():
            raise DiplomacyError("MissionFacility requires a facility_id")


@dataclass(frozen=True)
class DiplomaticCommunication:
    """A diplomatic communication channel with its confidentiality posture."""
    channel_id: str
    encryption_enabled: bool
    channel_integrity_verified: bool
    access_restricted: bool
    audit_logged: bool


    def __post_init__(self) -> None:
        if not self.channel_id or not self.channel_id.strip():
            raise DiplomacyError("DiplomaticCommunication requires a channel_id")


@dataclass(frozen=True)
class DiplomaticOperation:
    """A diplomatic workflow combining a facility and a communication."""
    operation_id: str
    facility: MissionFacility
    communication: DiplomaticCommunication
    personnel_protected: bool
    immunity_respected: bool


    def __post_init__(self) -> None:
        if not self.operation_id or not self.operation_id.strip():
            raise DiplomacyError("DiplomaticOperation requires an operation_id")


@dataclass(frozen=True)
class FacilityVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class CommunicationVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class DiplomacyRisk:
    score: float
    level: str
    factors: List[str] = field(default_factory=list)


def check_facility(facility: MissionFacility) -> FacilityVerdict:
    reasons: List[str] = []
    if not facility.compound_secured:
        reasons.append("compound-unsecured")
    if not facility.access_controlled:
        reasons.append("mission-access-uncontrolled")
    if not facility.surveillance_active:
        reasons.append("surveillance-inactive")
    if not facility.panic_alert_ready:
        reasons.append("panic-alert-unready")
    return FacilityVerdict(not reasons, reasons)


def check_communication(communication: DiplomaticCommunication) -> CommunicationVerdict:
    reasons: List[str] = []
    if not communication.encryption_enabled:
        reasons.append("communication-unencrypted")
    if not communication.channel_integrity_verified:
        reasons.append("communication-integrity-unverified")
    if not communication.access_restricted:
        reasons.append("communication-access-unrestricted")
    if not communication.audit_logged:
        reasons.append("communication-not-audited")
    return CommunicationVerdict(not reasons, reasons)


def score_diplomacy_risk(
    operation: DiplomaticOperation, facility_verdict: FacilityVerdict,
    communication_verdict: CommunicationVerdict, breach: bool = False,
) -> DiplomacyRisk:
    """Score a diplomatic operation's security risk (0-100)."""
    score = 0.0
    factors: List[str] = []
    if breach:
        score += 30.0
        factors.append("diplomatic-breach")
    for reason in facility_verdict.reasons:
        score += 20.0
        factors.append(reason)
    for reason in communication_verdict.reasons:
        score += 20.0
        factors.append(reason)
    if not operation.personnel_protected:
        score += 15.0
        factors.append("personnel-unprotected")
    if not operation.immunity_respected:
        score += 10.0
        factors.append("immunity-not-respected")
    score = min(score, 100.0)
    if score >= 70.0:
        level = "critical"
    elif score >= 40.0:
        level = "high"
    elif score >= 20.0:
        level = "medium"
    else:
        level = "low"
    return DiplomacyRisk(score, level, factors)


__all__ = [
    "MissionFacility",
    "DiplomaticCommunication",
    "DiplomaticOperation",
    "DiplomacyError",
    "FacilityVerdict",
    "CommunicationVerdict",
    "DiplomacyRisk",
    "check_facility",
    "check_communication",
    "score_diplomacy_risk",
]
