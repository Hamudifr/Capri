"""IoT security (S117): device identity, firmware updates, protocol
security, and device risk scoring.

A dependency-free reference model of the IoT-security layer,
encoded as tested primitives (stdlib only) so it can be trained
against offline.

Covers:
- Device model: device identity, kind, capabilities
- Device inventory: registry with posture state
- Firmware updates: signed updates, version rollback protection,
  update policy
- Protocol security: MQTT/CoAP-style topic and payload checks,
  plaintext protocol detection
- Device telemetry: connection and traffic signals
- Device risk scoring: identity, update, protocol, and posture
  factors
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field

__all__ = [
    "IoTSecurityError",
    "IoTDevice",
    "DeviceRegistry",
    "FirmwareImage",
    "UpdatePolicy",
    "UpdateVerdict",
    "evaluate_update",
    "ProtocolProfile",
    "ProtocolVerdict",
    "check_protocol",
    "DeviceTelemetry",
    "DeviceRisk",
    "score_device_risk",
]


class IoTSecurityError(Exception):
    """Raised on invalid IoT-security inputs."""


@dataclass
class IoTDevice:
    """An IoT device."""

    device_id: str
    kind: str = "sensor"           # sensor, gateway, camera, actuator
    firmware_version: str = "1.0.0"
    enrolled: bool = False

    def __post_init__(self) -> None:
        if self.kind not in ("sensor", "gateway", "camera", "actuator"):
            raise IoTSecurityError(f"unknown device kind: {self.kind}")


@dataclass
class DeviceRegistry:
    """A registry of IoT devices."""

    devices: dict[str, IoTDevice] = field(default_factory=dict)

    def register(self, device: IoTDevice) -> None:
        self.devices[device.device_id] = device

    def device(self, device_id: str) -> IoTDevice | None:
        return self.devices.get(device_id)


@dataclass
class FirmwareImage:
    """A signed firmware image."""

    name: str
    version: str
    signature: str

    def digest(self) -> str:
        return hashlib.sha256(
            f"{self.name}:{self.version}".encode()).hexdigest()


@dataclass
class UpdatePolicy:
    """A firmware update policy."""

    require_signature: bool = True
    allow_downgrade: bool = False
    min_version: str = "1.0.0"


@dataclass
class UpdateVerdict:
    """Result of an update evaluation."""

    allowed: bool
    reason: str


def _version_tuple(version: str) -> tuple[int, ...]:
    return tuple(int(part) for part in version.split("."))


def evaluate_update(image: FirmwareImage, current_version: str,
                    policy: UpdatePolicy,
                    valid_signatures: frozenset[str] = frozenset()
                    ) -> UpdateVerdict:
    """Evaluate whether a firmware update is allowed."""
    if policy.require_signature \
            and image.signature not in valid_signatures:
        return UpdateVerdict(False, "invalid-signature")
    if _version_tuple(image.version) < _version_tuple(policy.min_version):
        return UpdateVerdict(False, "below-minimum-version")
    if not policy.allow_downgrade \
            and _version_tuple(image.version) < _version_tuple(
                current_version):
        return UpdateVerdict(False, "downgrade-not-allowed")
    return UpdateVerdict(True, "update-allowed")


@dataclass
class ProtocolProfile:
    """A protocol security profile for a device."""

    device_id: str
    protocol: str = "mqtt"      # mqtt, coap, http, zigbee
    tls: bool = False
    topic_allowlist: frozenset[str] = frozenset()


@dataclass
class ProtocolVerdict:
    """Result of a protocol-security check."""

    safe: bool
    reasons: list[str] = field(default_factory=list)


def check_protocol(profile: ProtocolProfile, topic: str = ""
                   ) -> ProtocolVerdict:
    """Check a device protocol profile for security weaknesses."""
    reasons: list[str] = []
    if profile.protocol in ("http", "zigbee") and not profile.tls:
        reasons.append("plaintext-protocol")
    if not profile.tls:
        reasons.append("no-tls")
    if topic and topic not in profile.topic_allowlist:
        reasons.append("topic-not-allowed")
    return ProtocolVerdict(not reasons, reasons)


@dataclass
class DeviceTelemetry:
    """Device telemetry signals."""

    device_id: str
    unexpected_connections: int = 0
    failed_auth_attempts: int = 0
    open_ports: int = 0


@dataclass
class DeviceRisk:
    """A device-risk assessment."""

    score: float
    level: str
    factors: list[str] = field(default_factory=list)


def score_device_risk(device: IoTDevice,
                      protocol: ProtocolProfile | None = None,
                      telemetry: DeviceTelemetry | None = None
                      ) -> DeviceRisk:
    """Score a device's risk from posture, protocol, and telemetry."""
    score = 0.0
    factors: list[str] = []
    if not device.enrolled:
        score += 30.0
        factors.append("not-enrolled")
    if protocol is not None:
        verdict = check_protocol(protocol)
        if not verdict.safe:
            score += 30.0
            factors.extend(verdict.reasons)
    if telemetry is not None:
        score += min(telemetry.unexpected_connections * 10.0, 30.0)
        if telemetry.unexpected_connections:
            factors.append("unexpected-connections")
        score += min(telemetry.failed_auth_attempts * 5.0, 20.0)
        if telemetry.failed_auth_attempts:
            factors.append("failed-auth")
        score += min(telemetry.open_ports * 5.0, 20.0)
        if telemetry.open_ports:
            factors.append("open-ports")
    score = min(score, 100.0)
    if score >= 70:
        level = "critical"
    elif score >= 40:
        level = "high"
    elif score >= 20:
        level = "medium"
    else:
        level = "low"
    return DeviceRisk(score, level, factors)
