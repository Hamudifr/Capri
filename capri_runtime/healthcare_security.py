"""Healthcare security (S124): medical-device security, PHI
protection, access control, and healthcare-risk scoring.

A dependency-free reference model of the healthcare-security layer,
encoded as tested primitives (stdlib only) so it can be trained
against offline.

Covers:
- Medical devices: device inventory with safety criticality
- PHI model: protected health information records with
  classification
- Access control: role-based PHI access with least-privilege checks
- Breach impact: PHI exposure impact estimation (record counts,
  patient harm)
- Medical-device risk: device-risk scoring from posture and
  network factors
- Healthcare risk scoring: PHI, device, and access factors
"""

from __future__ import annotations

from dataclasses import dataclass, field

__all__ = [
    "HealthcareSecurityError",
    "MedicalDevice",
    "DeviceRegistry",
    "PHIRecord",
    "PHIAccessPolicy",
    "AccessVerdict",
    "check_phi_access",
    "BreachImpact",
    "estimate_breach_impact",
    "DeviceRisk",
    "score_device_risk",
    "HealthcareRisk",
    "score_healthcare_risk",
]


class HealthcareSecurityError(Exception):
    """Raised on invalid healthcare-security inputs."""


@dataclass
class MedicalDevice:
    """A medical device."""

    name: str
    kind: str = "monitor"      # monitor, imaging, infusion, diagnostic
    networked: bool = False
    criticality: str = "high"  # critical, high, standard
    firmware_updated: bool = True

    def __post_init__(self) -> None:
        if self.kind not in ("monitor", "imaging", "infusion",
                             "diagnostic"):
            raise HealthcareSecurityError(f"unknown kind: {self.kind}")
        if self.criticality not in ("critical", "high", "standard"):
            raise HealthcareSecurityError(
                f"unknown criticality: {self.criticality}")


@dataclass
class DeviceRegistry:
    """A registry of medical devices."""

    devices: dict[str, MedicalDevice] = field(default_factory=dict)

    def add(self, device: MedicalDevice) -> None:
        self.devices[device.name] = device


@dataclass
class PHIRecord:
    """A protected health information record."""

    record_id: str
    patient_id: str
    classification: str = "confidential"   # sensitive, confidential
    fields: frozenset[str] = frozenset()

    def __post_init__(self) -> None:
        if self.classification not in ("sensitive", "confidential"):
            raise HealthcareSecurityError(
                f"unknown classification: {self.classification}")


@dataclass
class PHIAccessPolicy:
    """A PHI access policy."""

    role: str
    allowed_records: frozenset[str] = frozenset()
    require_break_glass: bool = False


@dataclass
class AccessVerdict:
    """Result of a PHI-access check."""

    allowed: bool
    reason: str


def check_phi_access(record: PHIRecord, policy: PHIAccessPolicy,
                     break_glass: bool = False) -> AccessVerdict:
    """Check PHI access under a role policy."""
    if record.record_id not in policy.allowed_records:
        if policy.require_break_glass and break_glass:
            return AccessVerdict(True, "break-glass-approved")
        return AccessVerdict(False, "record-not-allowed")
    return AccessVerdict(True, "allowed")


@dataclass
class BreachImpact:
    """A breach-impact assessment."""

    severity: str
    record_count: int
    factors: list[str] = field(default_factory=list)


def estimate_breach_impact(records: list[PHIRecord],
                           notification_required: bool = True
                           ) -> BreachImpact:
    """Estimate breach impact from record counts and sensitivity."""
    sensitive = sum(1 for r in records
                    if r.classification == "sensitive")
    record_count = len(records)
    score = 0.0
    factors: list[str] = []
    score += min(record_count * 0.1, 40.0)
    if sensitive:
        score += 30.0
        factors.append("sensitive-records")
    if notification_required:
        score += 10.0
        factors.append("notification-required")
    if record_count >= 500:
        score += 10.0
        factors.append("mass-record-count")
    if score >= 70:
        severity = "critical"
    elif score >= 40:
        severity = "high"
    elif score >= 20:
        severity = "medium"
    else:
        severity = "low"
    return BreachImpact(severity, record_count, factors)


@dataclass
class DeviceRisk:
    """A medical-device risk assessment."""

    score: float
    level: str
    factors: list[str] = field(default_factory=list)


def score_device_risk(device: MedicalDevice) -> DeviceRisk:
    """Score a medical device's risk."""
    score = 0.0
    factors: list[str] = []
    if device.networked and device.criticality in ("critical", "high"):
        score += 40.0
        factors.append("networked-critical-device")
    if not device.firmware_updated:
        score += 30.0
        factors.append("stale-firmware")
    if device.criticality == "critical":
        score += 20.0
        factors.append("critical-device")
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


@dataclass
class HealthcareRisk:
    """A healthcare-risk assessment."""

    score: float
    level: str
    factors: list[str] = field(default_factory=list)


def score_healthcare_risk(device_risks: list[DeviceRisk],
                          breach: BreachImpact | None = None,
                          access_denied: int = 0) -> HealthcareRisk:
    """Score healthcare risk from device, breach, and access
    signals."""
    score = 0.0
    factors: list[str] = []
    risky_devices = sum(1 for d in device_risks
                        if d.level in ("critical", "high"))
    score += min(risky_devices * 35.0, 50.0)
    if risky_devices:
        factors.append("risky-devices-at-risk")
    if breach is not None:
        severity_weight = {"critical": 40.0, "high": 25.0,
                           "medium": 12.0, "low": 5.0}
        score += severity_weight.get(breach.severity, 0.0)
        factors.append(f"breach:{breach.severity}")
    score += min(access_denied * 5.0, 15.0)
    if access_denied:
        factors.append("phi-access-denied")
    score = min(score, 100.0)
    if score >= 70:
        level = "critical"
    elif score >= 40:
        level = "high"
    elif score >= 20:
        level = "medium"
    else:
        level = "low"
    return HealthcareRisk(score, level, factors)
