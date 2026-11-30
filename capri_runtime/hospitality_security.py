"""
S198 — Hospitality and travel security.

Hotels, travel, and tourism operations manage guest reservations,
payment data, and physical access whose integrity affects guest
privacy, payment safety, and operational continuity. This module
models the security posture of a hospitality/travel operation, the
verification surfaces of reservations, guest access, and payment
handling, and a composite hospitality-security risk score.

Dependency-free, stdlib-only; deterministic and side-effect free.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


class HospitalityError(Exception):
    """Raised for invalid hospitality-security inputs."""


@dataclass(frozen=True)
class Reservation:
    """A guest reservation with its data and integrity posture."""
    reservation_id: str
    guest_data_encrypted: bool
    reservation_integrity_verified: bool
    access_restricted: bool
    audit_logged: bool


    def __post_init__(self) -> None:
        if not self.reservation_id or not self.reservation_id.strip():
            raise HospitalityError("Reservation requires a reservation_id")


@dataclass(frozen=True)
class GuestAccess:
    """Physical/digital guest access with its control posture."""
    access_id: str
    access_controlled: bool
    credentials_verified: bool
    access_audited: bool
    physical_security_verified: bool


    def __post_init__(self) -> None:
        if not self.access_id or not self.access_id.strip():
            raise HospitalityError("GuestAccess requires an access_id")


@dataclass(frozen=True)
class HospitalityOperation:
    """A hospitality workflow combining a reservation and guest access."""
    operation_id: str
    reservation: Reservation
    access: GuestAccess
    payment_processing_secured: bool
    property_systems_secured: bool


    def __post_init__(self) -> None:
        if not self.operation_id or not self.operation_id.strip():
            raise HospitalityError("HospitalityOperation requires an operation_id")


@dataclass(frozen=True)
class ReservationVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class AccessVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class HospitalityRisk:
    score: float
    level: str
    factors: List[str] = field(default_factory=list)


def check_reservation(reservation: Reservation) -> ReservationVerdict:
    reasons: List[str] = []
    if not reservation.guest_data_encrypted:
        reasons.append("guest-data-unencrypted")
    if not reservation.reservation_integrity_verified:
        reasons.append("reservation-integrity-unverified")
    if not reservation.access_restricted:
        reasons.append("reservation-access-unrestricted")
    if not reservation.audit_logged:
        reasons.append("reservation-not-audited")
    return ReservationVerdict(not reasons, reasons)


def check_access(access: GuestAccess) -> AccessVerdict:
    reasons: List[str] = []
    if not access.access_controlled:
        reasons.append("guest-access-uncontrolled")
    if not access.credentials_verified:
        reasons.append("access-credentials-unverified")
    if not access.access_audited:
        reasons.append("access-not-audited")
    if not access.physical_security_verified:
        reasons.append("physical-security-unverified")
    return AccessVerdict(not reasons, reasons)


def score_hospitality_risk(
    operation: HospitalityOperation, reservation_verdict: ReservationVerdict,
    access_verdict: AccessVerdict, breach: bool = False,
) -> HospitalityRisk:
    """Score a hospitality operation's security risk (0-100)."""
    score = 0.0
    factors: List[str] = []
    if breach:
        score += 30.0
        factors.append("guest-data-breach")
    for reason in reservation_verdict.reasons:
        score += 20.0
        factors.append(reason)
    for reason in access_verdict.reasons:
        score += 20.0
        factors.append(reason)
    if not operation.payment_processing_secured:
        score += 15.0
        factors.append("payment-processing-unsecured")
    if not operation.property_systems_secured:
        score += 10.0
        factors.append("property-systems-unsecured")
    score = min(score, 100.0)
    if score >= 70.0:
        level = "critical"
    elif score >= 40.0:
        level = "high"
    elif score >= 20.0:
        level = "medium"
    else:
        level = "low"
    return HospitalityRisk(score, level, factors)


__all__ = [
    "Reservation",
    "GuestAccess",
    "HospitalityOperation",
    "HospitalityError",
    "ReservationVerdict",
    "AccessVerdict",
    "HospitalityRisk",
    "check_reservation",
    "check_access",
    "score_hospitality_risk",
]
