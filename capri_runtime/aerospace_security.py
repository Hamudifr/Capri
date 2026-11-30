"""
S188 — Aerospace and launch-operations security.

Launch vehicles, satellites, and space-ground links carry
high-consequence payloads whose integrity affects national security,
scientific missions, and downstream space-based services. This module
models the security posture of an aerospace/launch operation, the
verification surfaces of launch, vehicle, and space-link handling, and
a composite aerospace-security risk score.

Dependency-free, stdlib-only; deterministic and side-effect free.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


class AerospaceError(Exception):
    """Raised for invalid aerospace-security inputs."""


@dataclass(frozen=True)
class LaunchVehicle:
    """A launch vehicle with its flight and payload posture."""
    vehicle_id: str
    command_authenticated: bool
    flight_software_verified: bool
    payload_integrity_checked: bool
    range_safety_verified: bool


    def __post_init__(self) -> None:
        if not self.vehicle_id or not self.vehicle_id.strip():
            raise AerospaceError("LaunchVehicle requires a vehicle_id")


@dataclass(frozen=True)
class SpaceLink:
    """A space-to-ground or inter-satellite communications link."""
    link_id: str
    encryption_enabled: bool
    authentication_enabled: bool
    ground_station_verified: bool
    command_integrity_checked: bool


    def __post_init__(self) -> None:
        if not self.link_id or not self.link_id.strip():
            raise AerospaceError("SpaceLink requires a link_id")


@dataclass(frozen=True)
class AerospaceOperation:
    """An aerospace workflow combining a vehicle and a space link."""
    operation_id: str
    vehicle: LaunchVehicle
    link: SpaceLink
    mission_authorization_verified: bool
    telemetry_validated: bool


    def __post_init__(self) -> None:
        if not self.operation_id or not self.operation_id.strip():
            raise AerospaceError("AerospaceOperation requires an operation_id")


@dataclass(frozen=True)
class VehicleVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class LinkVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class AerospaceRisk:
    score: float
    level: str
    factors: List[str] = field(default_factory=list)


def check_vehicle(vehicle: LaunchVehicle) -> VehicleVerdict:
    reasons: List[str] = []
    if not vehicle.command_authenticated:
        reasons.append("vehicle-command-unauthenticated")
    if not vehicle.flight_software_verified:
        reasons.append("flight-software-unverified")
    if not vehicle.payload_integrity_checked:
        reasons.append("payload-integrity-unchecked")
    if not vehicle.range_safety_verified:
        reasons.append("range-safety-unverified")
    return VehicleVerdict(not reasons, reasons)


def check_space_link(link: SpaceLink) -> LinkVerdict:
    reasons: List[str] = []
    if not link.encryption_enabled:
        reasons.append("space-link-unencrypted")
    if not link.authentication_enabled:
        reasons.append("space-link-unauthenticated")
    if not link.ground_station_verified:
        reasons.append("ground-station-unverified")
    if not link.command_integrity_checked:
        reasons.append("command-integrity-unchecked")
    return LinkVerdict(not reasons, reasons)


def score_aerospace_risk(
    operation: AerospaceOperation, vehicle_verdict: VehicleVerdict,
    link_verdict: LinkVerdict, command_injection: bool = False,
) -> AerospaceRisk:
    """Score an aerospace operation's security risk (0-100)."""
    score = 0.0
    factors: List[str] = []
    if command_injection:
        score += 30.0
        factors.append("command-injection")
    for reason in vehicle_verdict.reasons:
        score += 20.0
        factors.append(reason)
    for reason in link_verdict.reasons:
        score += 20.0
        factors.append(reason)
    if not operation.mission_authorization_verified:
        score += 15.0
        factors.append("mission-authorization-unverified")
    if not operation.telemetry_validated:
        score += 10.0
        factors.append("telemetry-unvalidated")
    score = min(score, 100.0)
    if score >= 70.0:
        level = "critical"
    elif score >= 40.0:
        level = "high"
    elif score >= 20.0:
        level = "medium"
    else:
        level = "low"
    return AerospaceRisk(score, level, factors)


__all__ = [
    "LaunchVehicle",
    "SpaceLink",
    "AerospaceOperation",
    "AerospaceError",
    "VehicleVerdict",
    "LinkVerdict",
    "AerospaceRisk",
    "check_vehicle",
    "check_space_link",
    "score_aerospace_risk",
]
