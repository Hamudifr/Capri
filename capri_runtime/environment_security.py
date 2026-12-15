"""
S190 — Environmental and wildlife-protection security.

Environmental monitoring, protected areas, and wildlife-conservation
operations depend on sensor-data integrity, anti-poaching posture, and
compliance with conservation mandates. This module models the security
posture of an environmental/wildlife operation, the verification
surfaces of monitoring, protection, and compliance handling, and a
composite environment-security risk score.

Dependency-free, stdlib-only; deterministic and side-effect free.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


class EnvironmentError(Exception):
    """Raised for invalid environment-security inputs."""


@dataclass(frozen=True)
class MonitoringStation:
    """An environmental monitoring station with its data posture."""
    station_id: str
    sensor_data_authenticated: bool
    data_encrypted_in_transit: bool
    tamper_detected: bool
    station_access_controlled: bool


    def __post_init__(self) -> None:
        if not self.station_id or not self.station_id.strip():
            raise EnvironmentError("MonitoringStation requires a station_id")


@dataclass(frozen=True)
class ProtectionZone:
    """A protected area/zone with its security posture."""
    zone_id: str
    boundary_monitored: bool
    access_controlled: bool
    patrol_active: bool
    intrusion_detected: bool


    def __post_init__(self) -> None:
        if not self.zone_id or not self.zone_id.strip():
            raise EnvironmentError("ProtectionZone requires a zone_id")


@dataclass(frozen=True)
class EnvironmentOperation:
    """An environment workflow combining a station and a zone."""
    operation_id: str
    station: MonitoringStation
    zone: ProtectionZone
    compliance_audited: bool
    incident_response_verified: bool


    def __post_init__(self) -> None:
        if not self.operation_id or not self.operation_id.strip():
            raise EnvironmentError("EnvironmentOperation requires an operation_id")


@dataclass(frozen=True)
class StationVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class ZoneVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class EnvironmentRisk:
    score: float
    level: str
    factors: List[str] = field(default_factory=list)


def check_station(station: MonitoringStation) -> StationVerdict:
    reasons: List[str] = []
    if not station.sensor_data_authenticated:
        reasons.append("sensor-data-unauthenticated")
    if not station.data_encrypted_in_transit:
        reasons.append("data-unencrypted-in-transit")
    if not station.tamper_detected:
        reasons.append("sensor-tamper-undetected")
    if not station.station_access_controlled:
        reasons.append("station-access-uncontrolled")
    return StationVerdict(not reasons, reasons)


def check_zone(zone: ProtectionZone) -> ZoneVerdict:
    reasons: List[str] = []
    if not zone.boundary_monitored:
        reasons.append("boundary-unmonitored")
    if not zone.access_controlled:
        reasons.append("zone-access-uncontrolled")
    if not zone.patrol_active:
        reasons.append("patrol-inactive")
    if not zone.intrusion_detected:
        reasons.append("intrusion-undetected")
    return ZoneVerdict(not reasons, reasons)


def score_environment_risk(
    operation: EnvironmentOperation, station_verdict: StationVerdict,
    zone_verdict: ZoneVerdict, poaching: bool = False,
) -> EnvironmentRisk:
    """Score an environment operation's security risk (0-100)."""
    score = 0.0
    factors: List[str] = []
    if poaching:
        score += 30.0
        factors.append("wildlife-poaching")
    for reason in station_verdict.reasons:
        score += 20.0
        factors.append(reason)
    for reason in zone_verdict.reasons:
        score += 20.0
        factors.append(reason)
    if not operation.compliance_audited:
        score += 15.0
        factors.append("compliance-unaudited")
    if not operation.incident_response_verified:
        score += 10.0
        factors.append("incident-response-unverified")
    score = min(score, 100.0)
    if score >= 70.0:
        level = "critical"
    elif score >= 40.0:
        level = "high"
    elif score >= 20.0:
        level = "medium"
    else:
        level = "low"
    return EnvironmentRisk(score, level, factors)


__all__ = [
    "MonitoringStation",
    "ProtectionZone",
    "EnvironmentOperation",
    "EnvironmentError",
    "StationVerdict",
    "ZoneVerdict",
    "EnvironmentRisk",
    "check_station",
    "check_zone",
    "score_environment_risk",
]
