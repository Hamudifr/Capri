"""
S187 — Industrial control system (ICS/SCADA/PLC) security.

Industrial control systems operate power, manufacturing, and
process-critical equipment. Their integrity requirements center on
segmentation, device authentication, and safe remote-operation
control. This module models the security posture of an ICS
environment, the verification surfaces of controllers, network, and
operational handling, and a composite ICS-security risk score.

Dependency-free, stdlib-only; deterministic and side-effect free.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


class ICSError(Exception):
    """Raised for invalid ICS-security inputs."""


@dataclass(frozen=True)
class ICSController:
    """A PLC/controller with its operational-security posture."""
    controller_id: str
    firmware_verified: bool
    authentication_enabled: bool
    patched: bool
    default_credentials_changed: bool


    def __post_init__(self) -> None:
        if not self.controller_id or not self.controller_id.strip():
            raise ICSError("ICSController requires a controller_id")


@dataclass(frozen=True)
class ICSNetwork:
    """The ICS control network with its segmentation posture."""
    network_id: str
    segmented_from_it: bool
    protocol_whitelisted: bool
    intrusion_detected: bool
    remote_access_controlled: bool


    def __post_init__(self) -> None:
        if not self.network_id or not self.network_id.strip():
            raise ICSError("ICSNetwork requires a network_id")


@dataclass(frozen=True)
class ICSOperation:
    """An ICS workflow combining controllers and the control network."""
    operation_id: str
    controller: ICSController
    network: ICSNetwork
    safety_interlock_verified: bool
    change_management_audited: bool


    def __post_init__(self) -> None:
        if not self.operation_id or not self.operation_id.strip():
            raise ICSError("ICSOperation requires an operation_id")


@dataclass(frozen=True)
class ControllerVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class NetworkVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class ICSSecurityRisk:
    score: float
    level: str
    factors: List[str] = field(default_factory=list)


def check_controller(controller: ICSController) -> ControllerVerdict:
    reasons: List[str] = []
    if not controller.firmware_verified:
        reasons.append("controller-firmware-unverified")
    if not controller.authentication_enabled:
        reasons.append("controller-authentication-disabled")
    if not controller.patched:
        reasons.append("controller-unpatched")
    if not controller.default_credentials_changed:
        reasons.append("default-credentials-active")
    return ControllerVerdict(not reasons, reasons)


def check_network(network: ICSNetwork) -> NetworkVerdict:
    reasons: List[str] = []
    if not network.segmented_from_it:
        reasons.append("ics-it-unsegmented")
    if not network.protocol_whitelisted:
        reasons.append("protocol-unwhitelisted")
    if not network.intrusion_detected:
        reasons.append("intrusion-undetected")
    if not network.remote_access_controlled:
        reasons.append("remote-access-uncontrolled")
    return NetworkVerdict(not reasons, reasons)


def score_ics_risk(
    operation: ICSOperation, controller_verdict: ControllerVerdict,
    network_verdict: NetworkVerdict, compromise: bool = False,
) -> ICSSecurityRisk:
    """Score an ICS environment's security risk (0-100)."""
    score = 0.0
    factors: List[str] = []
    if compromise:
        score += 30.0
        factors.append("controller-compromise")
    for reason in controller_verdict.reasons:
        score += 20.0
        factors.append(reason)
    for reason in network_verdict.reasons:
        score += 20.0
        factors.append(reason)
    if not operation.safety_interlock_verified:
        score += 15.0
        factors.append("safety-interlock-unverified")
    if not operation.change_management_audited:
        score += 10.0
        factors.append("change-management-unaudited")
    score = min(score, 100.0)
    if score >= 70.0:
        level = "critical"
    elif score >= 40.0:
        level = "high"
    elif score >= 20.0:
        level = "medium"
    else:
        level = "low"
    return ICSSecurityRisk(score, level, factors)


__all__ = [
    "ICSController",
    "ICSNetwork",
    "ICSOperation",
    "ICSError",
    "ControllerVerdict",
    "NetworkVerdict",
    "ICSSecurityRisk",
    "check_controller",
    "check_network",
    "score_ics_risk",
]
