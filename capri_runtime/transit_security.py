"""
S189 — Mass-transit and public-transportation security.

Subways, metros, trams, buses, and ferries carry large passenger
volumes through shared, accessible infrastructure whose integrity
affects passenger safety and operational continuity. This module models
the security posture of a mass-transit operation, the verification
surfaces of vehicles, stations, and operational handling, and a
composite transit-security risk score.

Dependency-free, stdlib-only; deterministic and side-effect free.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


class TransitError(Exception):
    """Raised for invalid transit-security inputs."""


@dataclass(frozen=True)
class TransitVehicle:
    """A transit vehicle with its operational and access posture."""
    vehicle_id: str
    access_controlled: bool
    control_systems_secured: bool
    passenger_area_monitored: bool
    maintenance_verified: bool


    def __post_init__(self) -> None:
        if not self.vehicle_id or not self.vehicle_id.strip():
            raise TransitError("TransitVehicle requires a vehicle_id")


@dataclass(frozen=True)
class TransitStation:
    """A transit station with its facility and access posture."""
    station_id: str
    access_controlled: bool
    surveillance_active: bool
    emergency_systems_verified: bool
    baggage_screening_active: bool


    def __post_init__(self) -> None:
        if not self.station_id or not self.station_id.strip():
            raise TransitError("TransitStation requires a station_id")


@dataclass(frozen=True)
class TransitOperation:
    """A transit workflow combining a vehicle and a station."""
    operation_id: str
    vehicle: TransitVehicle
    station: TransitStation
    schedule_integrity_checked: bool
    operator_credentials_verified: bool


    def __post_init__(self) -> None:
        if not self.operation_id or not self.operation_id.strip():
            raise TransitError("TransitOperation requires an operation_id")


@dataclass(frozen=True)
class VehicleVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class StationVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class TransitRisk:
    score: float
    level: str
    factors: List[str] = field(default_factory=list)


def check_vehicle(vehicle: TransitVehicle) -> VehicleVerdict:
    reasons: List[str] = []
    if not vehicle.access_controlled:
        reasons.append("vehicle-access-uncontrolled")
    if not vehicle.control_systems_secured:
        reasons.append("vehicle-control-unsecured")
    if not vehicle.passenger_area_monitored:
        reasons.append("passenger-area-unmonitored")
    if not vehicle.maintenance_verified:
        reasons.append("vehicle-maintenance-unverified")
    return VehicleVerdict(not reasons, reasons)


def check_station(station: TransitStation) -> StationVerdict:
    reasons: List[str] = []
    if not station.access_controlled:
        reasons.append("station-access-uncontrolled")
    if not station.surveillance_active:
        reasons.append("station-surveillance-inactive")
    if not station.emergency_systems_verified:
        reasons.append("emergency-systems-unverified")
    if not station.baggage_screening_active:
        reasons.append("baggage-screening-inactive")
    return StationVerdict(not reasons, reasons)


def score_transit_risk(
    operation: TransitOperation, vehicle_verdict: VehicleVerdict,
    station_verdict: StationVerdict, intrusion: bool = False,
) -> TransitRisk:
    """Score a transit operation's security risk (0-100)."""
    score = 0.0
    factors: List[str] = []
    if intrusion:
        score += 30.0
        factors.append("facility-intrusion")
    for reason in vehicle_verdict.reasons:
        score += 20.0
        factors.append(reason)
    for reason in station_verdict.reasons:
        score += 20.0
        factors.append(reason)
    if not operation.schedule_integrity_checked:
        score += 15.0
        factors.append("schedule-integrity-unchecked")
    if not operation.operator_credentials_verified:
        score += 10.0
        factors.append("operator-credentials-unverified")
    score = min(score, 100.0)
    if score >= 70.0:
        level = "critical"
    elif score >= 40.0:
        level = "high"
    elif score >= 20.0:
        level = "medium"
    else:
        level = "low"
    return TransitRisk(score, level, factors)


__all__ = [
    "TransitVehicle",
    "TransitStation",
    "TransitOperation",
    "TransitError",
    "VehicleVerdict",
    "StationVerdict",
    "TransitRisk",
    "check_vehicle",
    "check_station",
    "score_transit_risk",
]
