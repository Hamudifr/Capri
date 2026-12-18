"""
S186 — Water and wastewater security.

Drinking-water and wastewater systems are critical infrastructure whose
integrity directly affects public health; contamination or tampering
with treatment or distribution is a high-consequence event. This module
models the security posture of a water operation, the verification
surfaces of supply, treatment, and distribution handling, and a
composite water-security risk score.

Dependency-free, stdlib-only; deterministic and side-effect free.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


class WaterError(Exception):
    """Raised for invalid water-security inputs."""


@dataclass(frozen=True)
class TreatmentFacility:
    """A water/wastewater treatment facility with its posture."""
    facility_id: str
    access_controlled: bool
    treatment_verified: bool
    monitoring_active: bool
    chemical_inventory_controlled: bool


    def __post_init__(self) -> None:
        if not self.facility_id or not self.facility_id.strip():
            raise WaterError("TreatmentFacility requires a facility_id")


@dataclass(frozen=True)
class WaterDistribution:
    """A water distribution network with its integrity posture."""
    network_id: str
    pressure_monitored: bool
    integrity_checked: bool
    tamper_detected: bool
    sampling_verified: bool


    def __post_init__(self) -> None:
        if not self.network_id or not self.network_id.strip():
            raise WaterError("WaterDistribution requires a network_id")


@dataclass(frozen=True)
class WaterOperation:
    """A water workflow combining a treatment facility and network."""
    operation_id: str
    facility: TreatmentFacility
    network: WaterDistribution
    source_protected: bool
    compliance_audited: bool


    def __post_init__(self) -> None:
        if not self.operation_id or not self.operation_id.strip():
            raise WaterError("WaterOperation requires an operation_id")


@dataclass(frozen=True)
class FacilityVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class NetworkVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class WaterRisk:
    score: float
    level: str
    factors: List[str] = field(default_factory=list)


def check_facility(facility: TreatmentFacility) -> FacilityVerdict:
    reasons: List[str] = []
    if not facility.access_controlled:
        reasons.append("facility-access-uncontrolled")
    if not facility.treatment_verified:
        reasons.append("treatment-unverified")
    if not facility.monitoring_active:
        reasons.append("monitoring-inactive")
    if not facility.chemical_inventory_controlled:
        reasons.append("chemical-inventory-uncontrolled")
    return FacilityVerdict(not reasons, reasons)


def check_network(network: WaterDistribution) -> NetworkVerdict:
    reasons: List[str] = []
    if not network.pressure_monitored:
        reasons.append("pressure-unmonitored")
    if not network.integrity_checked:
        reasons.append("integrity-unchecked")
    if not network.tamper_detected:
        reasons.append("tamper-undetected")
    if not network.sampling_verified:
        reasons.append("sampling-unverified")
    return NetworkVerdict(not reasons, reasons)


def score_water_risk(
    operation: WaterOperation, facility_verdict: FacilityVerdict,
    network_verdict: NetworkVerdict, contamination: bool = False,
) -> WaterRisk:
    """Score a water operation's security risk (0-100)."""
    score = 0.0
    factors: List[str] = []
    if contamination:
        score += 35.0
        factors.append("water-contamination")
    for reason in facility_verdict.reasons:
        score += 20.0
        factors.append(reason)
    for reason in network_verdict.reasons:
        score += 20.0
        factors.append(reason)
    if not operation.source_protected:
        score += 15.0
        factors.append("source-unprotected")
    if not operation.compliance_audited:
        score += 10.0
        factors.append("compliance-unaudited")
    score = min(score, 100.0)
    if score >= 70.0:
        level = "critical"
    elif score >= 40.0:
        level = "high"
    elif score >= 20.0:
        level = "medium"
    else:
        level = "low"
    return WaterRisk(score, level, factors)


__all__ = [
    "TreatmentFacility",
    "WaterDistribution",
    "WaterOperation",
    "WaterError",
    "FacilityVerdict",
    "NetworkVerdict",
    "WaterRisk",
    "check_facility",
    "check_network",
    "score_water_risk",
]
