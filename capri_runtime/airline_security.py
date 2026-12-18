"""
S207 — Airline and airport-operations security.

Airlines and airports manage reservations, passenger screening,
baggage, and air-traffic-adjacent operations whose integrity affects
passenger safety, aviation security, and operational continuity. This
module models the security posture of an airline/airport operation,
the verification surfaces of reservations, screening, and ground
handling, and a composite airline-security risk score.

Dependency-free, stdlib-only; deterministic and side-effect free.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


class AirlineError(Exception):
    """Raised for invalid airline-security inputs."""


@dataclass(frozen=True)
class FlightReservation:
    """A flight reservation with its data and integrity posture."""
    reservation_id: str
    passenger_data_encrypted: bool
    reservation_integrity_verified: bool
    access_restricted: bool
    audit_logged: bool


    def __post_init__(self) -> None:
        if not self.reservation_id or not self.reservation_id.strip():
            raise AirlineError("FlightReservation requires a reservation_id")


@dataclass(frozen=True)
class AirportOperation:
    """An airport operation with its screening and access posture."""
    operation_id: str
    access_controlled: bool
    screening_active: bool
    baggage_screened: bool
    surveillance_active: bool


    def __post_init__(self) -> None:
        if not self.operation_id or not self.operation_id.strip():
            raise AirlineError("AirportOperation requires an operation_id")


@dataclass(frozen=True)
class AirlineOperation:
    """An airline workflow combining a reservation and airport ops."""
    operation_id: str
    reservation: FlightReservation
    airport: AirportOperation
    crew_credentials_verified: bool
    cargo_manifest_verified: bool


    def __post_init__(self) -> None:
        if not self.operation_id or not self.operation_id.strip():
            raise AirlineError("AirlineOperation requires an operation_id")


@dataclass(frozen=True)
class ReservationVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class AirportVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class AirlineRisk:
    score: float
    level: str
    factors: List[str] = field(default_factory=list)


def check_reservation(reservation: FlightReservation) -> ReservationVerdict:
    reasons: List[str] = []
    if not reservation.passenger_data_encrypted:
        reasons.append("passenger-data-unencrypted")
    if not reservation.reservation_integrity_verified:
        reasons.append("reservation-integrity-unverified")
    if not reservation.access_restricted:
        reasons.append("reservation-access-unrestricted")
    if not reservation.audit_logged:
        reasons.append("reservation-not-audited")
    return ReservationVerdict(not reasons, reasons)


def check_airport(airport: AirportOperation) -> AirportVerdict:
    reasons: List[str] = []
    if not airport.access_controlled:
        reasons.append("airport-access-uncontrolled")
    if not airport.screening_active:
        reasons.append("screening-inactive")
    if not airport.baggage_screened:
        reasons.append("baggage-unscreened")
    if not airport.surveillance_active:
        reasons.append("surveillance-inactive")
    return AirportVerdict(not reasons, reasons)


def score_airline_risk(
    operation: AirlineOperation, reservation_verdict: ReservationVerdict,
    airport_verdict: AirportVerdict, breach: bool = False,
) -> AirlineRisk:
    """Score an airline operation's security risk (0-100)."""
    score = 0.0
    factors: List[str] = []
    if breach:
        score += 30.0
        factors.append("passenger-data-breach")
    for reason in reservation_verdict.reasons:
        score += 20.0
        factors.append(reason)
    for reason in airport_verdict.reasons:
        score += 20.0
        factors.append(reason)
    if not operation.crew_credentials_verified:
        score += 15.0
        factors.append("crew-credentials-unverified")
    if not operation.cargo_manifest_verified:
        score += 10.0
        factors.append("cargo-manifest-unverified")
    score = min(score, 100.0)
    if score >= 70.0:
        level = "critical"
    elif score >= 40.0:
        level = "high"
    elif score >= 20.0:
        level = "medium"
    else:
        level = "low"
    return AirlineRisk(score, level, factors)


__all__ = [
    "FlightReservation",
    "AirportOperation",
    "AirlineOperation",
    "AirlineError",
    "ReservationVerdict",
    "AirportVerdict",
    "AirlineRisk",
    "check_reservation",
    "check_airport",
    "score_airline_risk",
]
