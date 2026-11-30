"""
S193 — Corrections and detention-facility security.

Prisons, detention centers, and correctional facilities manage
incarcerated persons, whose security posture affects inmate safety,
escape prevention, and the integrity of the judicial custody chain.
This module models the security posture of a corrections operation,
the verification surfaces of facility, inmate, and custody handling,
and a composite corrections-security risk score.

Dependency-free, stdlib-only; deterministic and side-effect free.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


class CorrectionsError(Exception):
    """Raised for invalid corrections-security inputs."""


@dataclass(frozen=True)
class FacilityRecord:
    """A correctional facility with its physical and systems posture."""
    facility_id: str
    perimeter_secured: bool
    access_controlled: bool
    surveillance_active: bool
    systems_access_controlled: bool


    def __post_init__(self) -> None:
        if not self.facility_id or not self.facility_id.strip():
            raise CorrectionsError("FacilityRecord requires a facility_id")


@dataclass(frozen=True)
class InmateRecord:
    """An inmate/detainee record with its custody and access posture."""
    inmate_id: str
    identity_verified: bool
    custody_class_correct: bool
    movement_documented: bool
    record_access_restricted: bool


    def __post_init__(self) -> None:
        if not self.inmate_id or not self.inmate_id.strip():
            raise CorrectionsError("InmateRecord requires an inmate_id")


@dataclass(frozen=True)
class CorrectionsOperation:
    """A corrections workflow combining a facility and an inmate record."""
    operation_id: str
    facility: FacilityRecord
    inmate: InmateRecord
    staff_credentials_verified: bool
    release_authorization_checked: bool


    def __post_init__(self) -> None:
        if not self.operation_id or not self.operation_id.strip():
            raise CorrectionsError("CorrectionsOperation requires an operation_id")


@dataclass(frozen=True)
class FacilityVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class InmateVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class CorrectionsRisk:
    score: float
    level: str
    factors: List[str] = field(default_factory=list)


def check_facility(facility: FacilityRecord) -> FacilityVerdict:
    reasons: List[str] = []
    if not facility.perimeter_secured:
        reasons.append("perimeter-unsecured")
    if not facility.access_controlled:
        reasons.append("facility-access-uncontrolled")
    if not facility.surveillance_active:
        reasons.append("surveillance-inactive")
    if not facility.systems_access_controlled:
        reasons.append("systems-access-uncontrolled")
    return FacilityVerdict(not reasons, reasons)


def check_inmate(inmate: InmateRecord) -> InmateVerdict:
    reasons: List[str] = []
    if not inmate.identity_verified:
        reasons.append("inmate-identity-unverified")
    if not inmate.custody_class_correct:
        reasons.append("custody-class-incorrect")
    if not inmate.movement_documented:
        reasons.append("movement-undocumented")
    if not inmate.record_access_restricted:
        reasons.append("record-access-unrestricted")
    return InmateVerdict(not reasons, reasons)


def score_corrections_risk(
    operation: CorrectionsOperation, facility_verdict: FacilityVerdict,
    inmate_verdict: InmateVerdict, escape: bool = False,
) -> CorrectionsRisk:
    """Score a corrections operation's security risk (0-100)."""
    score = 0.0
    factors: List[str] = []
    if escape:
        score += 30.0
        factors.append("escape-incident")
    for reason in facility_verdict.reasons:
        score += 20.0
        factors.append(reason)
    for reason in inmate_verdict.reasons:
        score += 20.0
        factors.append(reason)
    if not operation.staff_credentials_verified:
        score += 15.0
        factors.append("staff-credentials-unverified")
    if not operation.release_authorization_checked:
        score += 10.0
        factors.append("release-authorization-unchecked")
    score = min(score, 100.0)
    if score >= 70.0:
        level = "critical"
    elif score >= 40.0:
        level = "high"
    elif score >= 20.0:
        level = "medium"
    else:
        level = "low"
    return CorrectionsRisk(score, level, factors)


__all__ = [
    "FacilityRecord",
    "InmateRecord",
    "CorrectionsOperation",
    "CorrectionsError",
    "FacilityVerdict",
    "InmateVerdict",
    "CorrectionsRisk",
    "check_facility",
    "check_inmate",
    "score_corrections_risk",
]
