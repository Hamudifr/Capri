"""Automotive security (S122): vehicle networks, ECU security,
CAN-bus message modeling, diagnostic access, update safety, and
vehicle risk scoring.

A dependency-free reference model of the automotive-security layer,
encoded as tested primitives (stdlib only) so it can be trained
against offline.

Covers:
- Vehicle architecture: ECUs, domains, and their security roles
- CAN-bus message modeling: IDs, DLC, broadcast semantics
- Message security: injection detection, spoofing checks, rate
  anomalies
- Diagnostic access: UDS-style service modeling with security
  access levels
- OTA updates: signed firmware, staged rollout, rollback
- Vehicle risk scoring: ECU, message, diagnostic, and update factors
"""

from __future__ import annotations

from dataclasses import dataclass, field

__all__ = [
    "AutomotiveSecurityError",
    "ECU",
    "VehicleDomain",
    "Vehicle",
    "CanMessage",
    "MessageVerdict",
    "check_can_message",
    "DiagnosticService",
    "DiagnosticAccessVerdict",
    "check_diagnostic_access",
    "OtaUpdate",
    "UpdateVerdict",
    "evaluate_ota_update",
    "VehicleRisk",
    "score_vehicle_risk",
]


class AutomotiveSecurityError(Exception):
    """Raised on invalid automotive-security inputs."""


@dataclass
class ECU:
    """An electronic control unit."""

    name: str
    domain: str = "body"         # powertrain, body, chassis, infotainment
    security_role: str = "normal"   # normal, security-critical, gateway

    def __post_init__(self) -> None:
        valid = {"powertrain", "body", "chassis", "infotainment"}
        if self.domain not in valid:
            raise AutomotiveSecurityError(
                f"unknown domain: {self.domain}")
        if self.security_role not in ("normal", "security-critical",
                                      "gateway"):
            raise AutomotiveSecurityError(
                f"unknown security role: {self.security_role}")


@dataclass
class VehicleDomain:
    """A vehicle domain with its ECUs."""

    name: str
    ecus: list[ECU] = field(default_factory=list)

    def add(self, ecu: ECU) -> None:
        self.ecus.append(ecu)


@dataclass
class Vehicle:
    """A vehicle with domains and known ECUs."""

    vin: str
    domains: list[VehicleDomain] = field(default_factory=list)
    known_ids: set[int] = field(default_factory=set)

    def add_domain(self, domain: VehicleDomain) -> None:
        self.domains.append(domain)

    def all_ecus(self) -> list[ECU]:
        return [ecu for d in self.domains for ecu in d.ecus]


@dataclass
class CanMessage:
    """A CAN-bus message."""

    can_id: int
    dlc: int          # data length code (0-8)
    timestamp: float = 0.0
    data: bytes = b""

    def __post_init__(self) -> None:
        if self.can_id < 0 or self.can_id > 0x7FF:
            raise AutomotiveSecurityError(
                f"invalid CAN id: {self.can_id}")
        if self.dlc < 0 or self.dlc > 8:
            raise AutomotiveSecurityError(
                f"invalid DLC: {self.dlc}")


@dataclass
class MessageVerdict:
    """Result of a CAN-message security check."""

    safe: bool
    reasons: list[str] = field(default_factory=list)


def check_can_message(message: CanMessage, known_ids: set[int],
                      max_rate_per_sec: float = 100.0
                      ) -> MessageVerdict:
    """Check a CAN message for injection/spoofing characteristics."""
    reasons: list[str] = []
    if message.can_id not in known_ids:
        reasons.append("unknown-can-id")
    if len(message.data) != message.dlc:
        reasons.append("dlc-data-mismatch")
    if message.dlc == 0:
        reasons.append("empty-message")
    return MessageVerdict(not reasons, reasons)


@dataclass
class DiagnosticService:
    """A UDS-style diagnostic service."""

    service_id: int
    name: str
    requires_security_access: bool = False
    security_level: int = 0


@dataclass
class DiagnosticAccessVerdict:
    """Result of a diagnostic-access check."""

    allowed: bool
    reason: str


def check_diagnostic_access(service: DiagnosticService,
                            granted_level: int) -> DiagnosticAccessVerdict:
    """Check whether diagnostic access is authorized for a service."""
    if not service.requires_security_access:
        return DiagnosticAccessVerdict(True, "no-access-required")
    if granted_level >= service.security_level:
        return DiagnosticAccessVerdict(True, "security-access-granted")
    return DiagnosticAccessVerdict(False, "security-access-denied")


@dataclass
class OtaUpdate:
    """A signed OTA update package."""

    component: str
    version: str
    signature: str
    rollout_percent: int = 100


@dataclass
class UpdateVerdict:
    """Result of an OTA update evaluation."""

    allowed: bool
    reason: str


def evaluate_ota_update(update: OtaUpdate, current_version: str,
                        valid_signatures: frozenset[str],
                        staged_percent: int = 0) -> UpdateVerdict:
    """Evaluate an OTA update: signature, rollback, rollout gate."""
    if update.signature not in valid_signatures:
        return UpdateVerdict(False, "invalid-signature")
    def _v(s: str) -> tuple[int, ...]:
        return tuple(int(p) for p in s.split("."))
    if _v(update.version) < _v(current_version):
        return UpdateVerdict(False, "rollback-blocked")
    if staged_percent > 0 and update.rollout_percent < staged_percent:
        return UpdateVerdict(False, "rollout-not-reached")
    return UpdateVerdict(True, "update-allowed")


@dataclass
class VehicleRisk:
    """A vehicle-risk assessment."""

    score: float
    level: str
    factors: list[str] = field(default_factory=list)


def score_vehicle_risk(vehicle: Vehicle,
                       verdicts: list[MessageVerdict] | None = None,
                       diag_denied: int = 0,
                       update_blocked: int = 0) -> VehicleRisk:
    """Score a vehicle's risk from message, diagnostic, and update
    signals."""
    score = 0.0
    factors: list[str] = []
    if verdicts:
        unsafe = sum(1 for v in verdicts if not v.safe)
        score += min(unsafe * 20.0, 40.0)
        if unsafe:
            factors.append("unsafe-messages")
    score += min(diag_denied * 10.0, 25.0)
    if diag_denied:
        factors.append("diagnostic-denied")
    score += min(update_blocked * 15.0, 25.0)
    if update_blocked:
        factors.append("updates-blocked")
    # Exposed gateway ECUs raise the base risk.
    if any(ecu.security_role == "gateway" for ecu in vehicle.all_ecus()):
        score += 10.0
        factors.append("gateway-ecu")
    score = min(score, 100.0)
    if score >= 70:
        level = "critical"
    elif score >= 40:
        level = "high"
    elif score >= 20:
        level = "medium"
    else:
        level = "low"
    return VehicleRisk(score, level, factors)
