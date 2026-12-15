"""
S208 — Telecom-carrier, fiber, and undersea-cable security.

Telecom carriers operate fiber-optic and undersea-cable backbones
whose integrity affects national communications, critical
infrastructure, and the confidentiality of transiting traffic. This
module models the security posture of a carrier operation, the
verification surfaces of backbone, cable, and access handling, and a
composite carrier-security risk score.

Dependency-free, stdlib-only; deterministic and side-effect free.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


class CarrierError(Exception):
    """Raised for invalid carrier-security inputs."""


@dataclass(frozen=True)
class FiberBackbone:
    """A fiber-optic backbone segment with its integrity posture."""
    backbone_id: str
    integrity_checked: bool
    access_controlled: bool
    tap_detected: bool
    encryption_enabled: bool


    def __post_init__(self) -> None:
        if not self.backbone_id or not self.backbone_id.strip():
            raise CarrierError("FiberBackbone requires a backbone_id")


@dataclass(frozen=True)
class UnderseaCable:
    """An undersea cable segment with its physical and access posture."""
    cable_id: str
    landfall_access_controlled: bool
    cable_integrity_checked: bool
    landing_station_secured: bool
    monitoring_active: bool


    def __post_init__(self) -> None:
        if not self.cable_id or not self.cable_id.strip():
            raise CarrierError("UnderseaCable requires a cable_id")


@dataclass(frozen=True)
class CarrierOperation:
    """A carrier workflow combining a backbone and an undersea cable."""
    operation_id: str
    backbone: FiberBackbone
    cable: UnderseaCable
    network_operations_secured: bool
    compliance_audited: bool


    def __post_init__(self) -> None:
        if not self.operation_id or not self.operation_id.strip():
            raise CarrierError("CarrierOperation requires an operation_id")


@dataclass(frozen=True)
class BackboneVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class CableVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class CarrierRisk:
    score: float
    level: str
    factors: List[str] = field(default_factory=list)


def check_backbone(backbone: FiberBackbone) -> BackboneVerdict:
    reasons: List[str] = []
    if not backbone.integrity_checked:
        reasons.append("backbone-integrity-unchecked")
    if not backbone.access_controlled:
        reasons.append("backbone-access-uncontrolled")
    if not backbone.tap_detected:
        reasons.append("backbone-tap-undetected")
    if not backbone.encryption_enabled:
        reasons.append("backbone-unencrypted")
    return BackboneVerdict(not reasons, reasons)


def check_cable(cable: UnderseaCable) -> CableVerdict:
    reasons: List[str] = []
    if not cable.landfall_access_controlled:
        reasons.append("landfall-access-uncontrolled")
    if not cable.cable_integrity_checked:
        reasons.append("cable-integrity-unchecked")
    if not cable.landing_station_secured:
        reasons.append("landing-station-unsecured")
    if not cable.monitoring_active:
        reasons.append("cable-monitoring-inactive")
    return CableVerdict(not reasons, reasons)


def score_carrier_risk(
    operation: CarrierOperation, backbone_verdict: BackboneVerdict,
    cable_verdict: CableVerdict, interception: bool = False,
) -> CarrierRisk:
    """Score a carrier operation's security risk (0-100)."""
    score = 0.0
    factors: List[str] = []
    if interception:
        score += 30.0
        factors.append("traffic-interception")
    for reason in backbone_verdict.reasons:
        score += 20.0
        factors.append(reason)
    for reason in cable_verdict.reasons:
        score += 20.0
        factors.append(reason)
    if not operation.network_operations_secured:
        score += 15.0
        factors.append("network-operations-unsecured")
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
    return CarrierRisk(score, level, factors)


__all__ = [
    "FiberBackbone",
    "UnderseaCable",
    "CarrierOperation",
    "CarrierError",
    "BackboneVerdict",
    "CableVerdict",
    "CarrierRisk",
    "check_backbone",
    "check_cable",
    "score_carrier_risk",
]
