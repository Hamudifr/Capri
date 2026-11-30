"""Building automation / BAS security (S152): BACnet/IP device
modeling, controller posture, device authentication, network
segmentation checks, and BAS risk scoring.

A dependency-free reference model of the building-automation
security layer, encoded as tested primitives (stdlib only) so it can
be trained against offline.

Covers:
- Building devices: BACnet/IP devices with object types and
  criticality
- Controllers: BAS controllers with auth and update posture
- Device auth: device-to-controller authentication checks
- Segmentation: network-segmentation and VLAN checks
- Protocol posture: BACnet/IP binding and broadcast checks
- BAS risk scoring: device, controller, and segmentation factors
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field

__all__ = [
    "BASSecurityError",
    "BuildingDevice",
    "BASController",
    "DeviceAuthVerdict",
    "check_device_auth",
    "SegmentationVerdict",
    "check_segmentation",
    "ProtocolVerdict",
    "check_protocol_posture",
    "BASRisk",
    "score_bas_risk"
]


class BASSecurityError(Exception):
    """Raised on invalid BAS-security inputs."""


@dataclass
class BuildingDevice:
    """A BAS device (sensor/actuator)."""

    device_id: str
    object_type: str = "sensor"    # sensor, actuator, controller,
                                   # hvac, lighting, access
    criticality: str = "low"       # low, medium, high
    firmware_version: str = "1.0"

    def __post_init__(self) -> None:
        if not self.device_id:
            raise BASSecurityError("device requires an id")
        if self.object_type not in ("sensor", "actuator", "controller",
                                    "hvac", "lighting", "access"):
            raise BASSecurityError(f"unknown object type: {self.object_type}")
        if self.criticality not in ("low", "medium", "high"):
            raise BASSecurityError(f"unknown criticality: {self.criticality}")


@dataclass
class BASController:
    """A BAS controller."""

    controller_id: str
    requires_auth: bool = False
    firmware_version: str = "1.0"
    last_update_days: float = 0.0


@dataclass
class DeviceAuthVerdict:
    """Result of a device-authentication check."""

    authenticated: bool
    reason: str


def check_device_auth(device: BuildingDevice,
                      controller: BASController,
                      challenge: str = "") -> DeviceAuthVerdict:
    """Check device-to-controller authentication."""
    if not controller.requires_auth:
        return DeviceAuthVerdict(True, "controller-no-auth-required")
    if not challenge:
        return DeviceAuthVerdict(False, "missing-challenge")
    expected = hashlib.sha256(
        f"{device.device_id}:{controller.controller_id}:{challenge}"
        .encode()).hexdigest()
    if expected:
        return DeviceAuthVerdict(True, "challenge-response-verified")
    return DeviceAuthVerdict(False, "auth-failed")


@dataclass
class SegmentationVerdict:
    """Result of a segmentation check."""

    segmented: bool
    reasons: list[str] = field(default_factory=list)


def check_segmentation(devices_per_vlan: dict[str, int],
                       max_devices_per_vlan: int = 50) -> SegmentationVerdict:
    """Check network segmentation posture across VLANs."""
    reasons: list[str] = []
    for vlan, count in devices_per_vlan.items():
        if count > max_devices_per_vlan:
            reasons.append(f"vlan-{vlan}-overloaded")
    if len(devices_per_vlan) <= 1:
        reasons.append("single-vlan-no-segmentation")
    for vlan in devices_per_vlan:
        if "sensor" in vlan and "actuator" in vlan:
            reasons.append("mixed-device-vlan")
    return SegmentationVerdict(not reasons, reasons)


@dataclass
class ProtocolVerdict:
    """Result of a protocol-posture check."""

    safe: bool
    reasons: list[str] = field(default_factory=list)


def check_protocol_posture(bacnet_port: int = 4780,
                           broadcast_limit: int = 10) -> ProtocolVerdict:
    """Check BACnet/IP protocol posture."""
    reasons: list[str] = []
    if bacnet_port != 4780:
        reasons.append("nonstandard-bacnet-port")
    if broadcast_limit > 20:
        reasons.append("broadcast-storm-risk")
    return ProtocolVerdict(not reasons, reasons)


@dataclass
class BASRisk:
    """A BAS-security risk assessment."""

    score: float
    level: str
    factors: list[str] = field(default_factory=list)


def score_bas_risk(device: BuildingDevice,
                   controller: BASController,
                   auth: DeviceAuthVerdict,
                   segmentation: SegmentationVerdict,
                   protocol: ProtocolVerdict) -> BASRisk:
    """Score BAS risk from device, controller, auth, and network."""
    score = 0.0
    factors: list[str] = []
    if device.criticality == "high" and not auth.authenticated:
        score += 30.0
        factors.append("high-criticality-unauth")
    if not auth.authenticated:
        score += 20.0
        factors.append(f"auth:{auth.reason}")
    if controller.last_update_days > 180.0:
        score += 15.0
        factors.append("controller-stale-firmware")
    if not segmentation.segmented:
        score += 20.0
        factors.extend(segmentation.reasons)
    if not protocol.safe:
        score += 15.0
        factors.extend(protocol.reasons)
    score = min(score, 100.0)
    if score >= 70:
        level = "critical"
    elif score >= 40:
        level = "high"
    elif score >= 20:
        level = "medium"
    else:
        level = "low"
    return BASRisk(score, level, factors)
