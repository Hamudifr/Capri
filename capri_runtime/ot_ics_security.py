"""S160: operational technology / ICS / SCADA security.

Encodes the industrial-control object model: control devices (PLC,
RTU, DCS controller), engineering workstations, field protocols
(Modbus, DNP3, OPC-UA, IEC-104), safety-system isolation, and OT
risk scoring.

Dependency-free (stdlib only).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Tuple

__all__ = [
    "ControlDevice",
    "EngineeringWorkstation",
    "FieldProtocol",
    "OTError",
    "ProtocolVerdict",
    "DeviceVerdict",
    "NetworkVerdict",
    "OTSafetyVerdict",
    "OTRisk",
    "check_protocol",
    "check_device",
    "check_ot_network",
    "check_ot_safety",
    "score_ot_risk",
]

# (unencrypted-reason, no-auth-reason) per field protocol; the
# reason fires only when the matching flag is off.
_PROTOCOL_WEAKNESSES = {
    "modbus-tcp": ("modbus-tcp-unencrypted", "modbus-tcp-no-auth"),
    "dnp3": ("dnp3-unencrypted", "dnp3-no-auth"),
    "iec-104": ("iec-104-unencrypted", "iec-104-no-auth"),
    "s7": ("s7-unencrypted", "s7-no-auth"),
    "profinet": (None, "profinet-no-auth"),
    "opc-ua": ("opc-ua-not-secured", "opc-ua-no-auth"),
}


class OTError(ValueError):
    """Raised on invalid OT model input."""


@dataclass(frozen=True)
class ControlDevice:
    device_id: str
    kind: str
    firmware_version: str
    safety_critical: bool = False

    def __post_init__(self) -> None:
        if not self.device_id:
            raise OTError("device_id is required")
        if self.kind not in ("plc", "rtu", "dcs", "io-module",
                             "sensor", "actuator"):
            raise OTError("invalid control device kind")


@dataclass(frozen=True)
class EngineeringWorkstation:
    station_id: str
    patched: bool
    admin_mfa: bool
    connected_to_ot_network: bool


@dataclass(frozen=True)
class FieldProtocol:
    protocol: str
    encrypted: bool
    authenticated: bool
    allowed_devices: Tuple[str, ...] = ()


@dataclass(frozen=True)
class ProtocolVerdict:
    safe: bool
    reasons: Tuple[str, ...] = ()


@dataclass(frozen=True)
class DeviceVerdict:
    safe: bool
    reasons: Tuple[str, ...] = ()


@dataclass(frozen=True)
class NetworkVerdict:
    segmented: bool
    reasons: Tuple[str, ...] = ()


@dataclass(frozen=True)
class OTSafetyVerdict:
    safe: bool
    reasons: Tuple[str, ...] = ()


@dataclass(frozen=True)
class OTRisk:
    score: float
    level: str
    factors: Tuple[str, ...] = ()


def check_protocol(protocol: FieldProtocol) -> ProtocolVerdict:
    """Check a field protocol's encryption and authentication posture."""
    reasons: List[str] = []
    if protocol.protocol in _PROTOCOL_WEAKNESSES:
        enc_reason, auth_reason = _PROTOCOL_WEAKNESSES[protocol.protocol]
    else:
        enc_reason, auth_reason = "protocol-not-encrypted", \
            "protocol-not-authenticated"
    if not protocol.encrypted:
        reasons.append(enc_reason)
    if not protocol.authenticated:
        reasons.append(auth_reason)
    if protocol.protocol == "opc-ua" and protocol.encrypted and \
            not protocol.authenticated:
        reasons.append("opc-ua-signing-disabled")
    return ProtocolVerdict(safe=not reasons, reasons=tuple(reasons))


def check_device(device: ControlDevice,
                 patched: bool,
                 protocol: ProtocolVerdict) -> DeviceVerdict:
    """Check a control device's firmware and protocol posture."""
    reasons: List[str] = []
    if not patched:
        reasons.append("device-unpatched")
    if not protocol.safe:
        reasons.extend(protocol.reasons)
    if device.safety_critical and not protocol.safe:
        reasons.append("safety-critical-unprotected")
    return DeviceVerdict(safe=not reasons, reasons=tuple(reasons))


def check_ot_network(segmented: bool,
                     it_ot_bridged: bool,
                     remote_access_exposed: bool) -> NetworkVerdict:
    """Check OT network segmentation and IT/OT bridging posture."""
    reasons: List[str] = []
    if not segmented:
        reasons.append("ot-network-unsegmented")
    if it_ot_bridged and not segmented:
        reasons.append("it-ot-bridged-unsegmented")
    if remote_access_exposed:
        reasons.append("remote-access-exposed")
    return NetworkVerdict(segmented=not reasons, reasons=tuple(reasons))


def check_ot_safety(safety_interlocked: bool,
                    fail_safe: bool,
                    man_mode_enabled: bool) -> OTSafetyVerdict:
    """Check safety-system integrity (interlocks, fail-safe, manual
    mode)."""
    reasons: List[str] = []
    if not safety_interlocked:
        reasons.append("safety-not-interlocked")
    if not fail_safe:
        reasons.append("fail-safe-disabled")
    if man_mode_enabled:
        reasons.append("manual-mode-enabled")
    return OTSafetyVerdict(safe=not reasons, reasons=tuple(reasons))


def score_ot_risk(device: DeviceVerdict,
                  protocol: ProtocolVerdict,
                  network: NetworkVerdict,
                  safety: OTSafetyVerdict,
                  workstation: EngineeringWorkstation) -> OTRisk:
    """Score OT/ICS risk from device, protocol, network, safety, and
    workstation posture."""
    score = 0.0
    factors: List[str] = []
    if not network.segmented:
        score += 30.0
        factors.extend(network.reasons)
    if not safety.safe:
        score += 25.0
        factors.extend(safety.reasons)
    if not protocol.safe:
        score += 20.0
        factors.extend(protocol.reasons)
    if not device.safe:
        score += 15.0
        factors.extend(device.reasons)
    if workstation.connected_to_ot_network and not workstation.patched:
        score += 10.0
        factors.append("unpatched-workstation-on-ot")
    score = min(score, 100.0)
    if score >= 70:
        level = "critical"
    elif score >= 40:
        level = "high"
    elif score >= 20:
        level = "medium"
    else:
        level = "low"
    return OTRisk(score, level, tuple(factors))
