"""Mobile security (S75): app permissions, mobile threat defense, BYOD.

A dependency-free reference model of the mobile-security layer, encoded
as tested primitives (stdlib only) so it can be trained against offline.

Covers:
- App permission model: dangerous permissions, risk-tier classification
- App review signals: signature, permissions, network-permission checks
- Mobile threat defense: risk scoring from device and app signals
- BYOD policy: split-profile model (personal vs corporate)
- Malicious-app detection heuristics (permission-permission combos)
"""

from __future__ import annotations

from dataclasses import dataclass, field

__all__ = [
    "MobileSecurityError",
    "Permission",
    "PermissionRisk",
    "AppManifest",
    "PermissionPolicy",
    "RiskAssessment",
    "DeviceSignal",
    "MobileThreatDefense",
    "BYODProfile",
    "BYODPolicy",
    "MaliciousAppVerdict",
    "classify_permission",
    "review_app",
    "assess_device_risk",
    "detect_malicious_app",
]


class MobileSecurityError(Exception):
    """Raised on invalid mobile-security inputs."""


# Permissions the OS restricts to explicit user grant / dangerous tier.
DANGEROUS_PERMISSIONS: frozenset[str] = frozenset({
    "camera",
    "microphone",
    "location",
    "read_contacts",
    "write_contacts",
    "call_phone",
    "read_call_log",
    "read_sms",
    "send_sms",
    "read_storage",
    "write_storage",
    "bluetooth_scan",
    "wifi_state",
    "install_apps",
    "access_notifications",
})

# Benign permissions with little privacy surface.
BENIGN_PERMISSIONS: frozenset[str] = frozenset({
    "internet",
    "vibration",
    "wake_lock",
    "battery_optimization",
    "receive_boot_completed",
})


class PermissionRisk:
    """Risk tiers for permissions."""

    NONE = "none"
    BENIGN = "benign"
    SENSITIVE = "sensitive"
    DANGEROUS = "dangerous"


@dataclass(frozen=True)
class Permission:
    """A single app permission with its risk classification."""

    name: str
    risk: PermissionRisk = PermissionRisk.NONE

    @property
    def dangerous(self) -> bool:
        return self.risk is PermissionRisk.DANGEROUS

    @property
    def sensitive(self) -> bool:
        return self.risk in (PermissionRisk.DANGEROUS, PermissionRisk.SENSITIVE)


def classify_permission(name: str) -> PermissionRisk:
    """Classify a permission name into a risk tier."""
    if name in DANGEROUS_PERMISSIONS:
        return PermissionRisk.DANGEROUS
    if name in BENIGN_PERMISSIONS:
        return PermissionRisk.BENIGN
    return PermissionRisk.SENSITIVE


@dataclass
class AppManifest:
    """An app's declared identity and permission set."""

    name: str
    package: str
    permissions: list[str] = field(default_factory=list)
    version: str = "1.0.0"
    signed: bool = True
    network_capable: bool = True

    def permission_objects(self) -> list[Permission]:
        return [Permission(p, classify_permission(p)) for p in self.permissions]

    def dangerous_permissions(self) -> list[Permission]:
        return [p for p in self.permission_objects() if p.dangerous]


@dataclass
class PermissionPolicy:
    """A permission policy: which permissions a policy allows."""

    allowed: frozenset[str] = frozenset()
    deny_dangerous: bool = True

    def allows(self, permission: str) -> bool:
        if self.deny_dangerous and classify_permission(permission) is \
                PermissionRisk.DANGEROUS:
            return False
        return permission in self.allowed

    def violations(self, manifest: AppManifest) -> list[str]:
        """Permissions the manifest requests but the policy forbids."""
        return [
            p for p in manifest.permissions
            if not self.allows(p)
        ]


@dataclass
class RiskAssessment:
    """A device- or app-level risk assessment."""

    subject: str
    risk_score: float
    risk_level: str
    factors: list[str] = field(default_factory=list)


@dataclass
class DeviceSignal:
    """A signal about a device's state for risk scoring."""

    device_id: str
    jailbroken: bool = False
    rooted: bool = False
    encrypted: bool = True
    os_up_to_date: bool = True
    security_patch_age_days: int = 0
    screen_locked: bool = True
    enterprise_managed: bool = False
    app_count: int = 0

    def risk_factors(self) -> list[str]:
        factors: list[str] = []
        if self.jailbroken:
            factors.append("jailbroken")
        if self.rooted:
            factors.append("rooted")
        if not self.encrypted:
            factors.append("unencrypted-storage")
        if not self.os_up_to_date:
            factors.append("outdated-os")
        if self.security_patch_age_days > 90:
            factors.append("stale-patch")
        if not self.screen_locked:
            factors.append("no-screen-lock")
        return factors


def assess_device_risk(signal: DeviceSignal) -> RiskAssessment:
    """Score device risk from its signals (0..100; higher = riskier)."""
    factors = signal.risk_factors()
    score = 0.0
    for factor in factors:
        if factor in ("jailbroken", "rooted"):
            score += 40.0
        elif factor == "unencrypted-storage":
            score += 25.0
        elif factor == "outdated-os":
            score += 20.0
        elif factor == "stale-patch":
            score += 10.0
        elif factor == "no-screen-lock":
            score += 15.0
    # Unmanaged devices with many apps carry more exposure.
    if not signal.enterprise_managed and signal.app_count > 30:
        score += 10.0
    score = min(score, 100.0)
    if factors and factors[0] in ("jailbroken", "rooted"):
        score = max(score, 70.0)  # a jailbroken/rooted device is critical alone
    if score >= 70:
        level = "critical"
    elif score >= 40:
        level = "high"
    elif score >= 20:
        level = "medium"
    else:
        level = "low"
    return RiskAssessment(signal.device_id, score, level, factors)


def review_app(manifest: AppManifest) -> RiskAssessment:
    """Score an app's risk from its manifest signals."""
    factors: list[str] = []
    if not manifest.signed:
        factors.append("unsigned")
        score = 40.0
    else:
        score = 0.0
    dangerous = manifest.dangerous_permissions()
    score += 8.0 * len(dangerous)
    factors.extend(p.name for p in dangerous)
    if len(dangerous) >= 4:
        factors.append("permission-cluster")
    if manifest.network_capable and not manifest.signed:
        factors.append("network-capable-unsigned")
    if not manifest.network_capable and dangerous:
        factors.append("dangerous-without-network")
    score = min(score, 100.0)
    if score >= 70:
        level = "critical"
    elif score >= 40:
        level = "high"
    elif score >= 20:
        level = "medium"
    else:
        level = "low"
    return RiskAssessment(manifest.package, score, level, factors)


@dataclass
class MobileThreatDefense:
    """Mobile threat defense engine: combines device and app signals."""

    device_assessments: dict[str, RiskAssessment] = field(default_factory=dict)
    app_assessments: dict[str, RiskAssessment] = field(default_factory=dict)

    def assess_device(self, signal: DeviceSignal) -> RiskAssessment:
        assessment = assess_device_risk(signal)
        self.device_assessments[signal.device_id] = assessment
        return assessment

    def assess_app(self, manifest: AppManifest) -> RiskAssessment:
        assessment = review_app(manifest)
        self.app_assessments[manifest.package] = assessment
        return assessment

    def device_risk(self, device_id: str) -> RiskAssessment | None:
        return self.device_assessments.get(device_id)

    def flagged_apps(self) -> list[RiskAssessment]:
        """Apps assessed at high or critical risk."""
        return [
            a for a in self.app_assessments.values()
            if a.risk_level in ("high", "critical")
        ]


@dataclass
class BYODProfile:
    """A BYOD split-profile: corporate vs personal boundary."""

    device_id: str
    corporate_container: bool = True
    data_separation: bool = True
    remote_wipe_capable: bool = True
    mdm_enrolled: bool = False

    @property
    def compliant(self) -> bool:
        """A BYOD profile is compliant when the corporate container and
        data separation are enforced and the device is MDM-enrolled."""
        return (
            self.corporate_container
            and self.data_separation
            and self.mdm_enrolled
        )


@dataclass
class BYODPolicy:
    """BYOD policy rules."""

    require_container: bool = True
    require_separation: bool = True
    require_mdm: bool = True
    allow_rooted_devices: bool = False

    def evaluate(self, profile: BYODProfile,
                 device: DeviceSignal) -> list[str]:
        """Violation messages for a BYOD profile + device."""
        violations: list[str] = []
        if self.require_container and not profile.corporate_container:
            violations.append("corporate-container-required")
        if self.require_separation and not profile.data_separation:
            violations.append("data-separation-required")
        if self.require_mdm and not profile.mdm_enrolled:
            violations.append("mdm-enrollment-required")
        if not self.allow_rooted_devices and (
                device.jailbroken or device.rooted):
            violations.append("rooted-device-not-allowed")
        return violations


@dataclass
class MaliciousAppVerdict:
    """Heuristic verdict on an app's maliciousness."""

    package: str
    suspicious: bool
    confidence: float
    reasons: list[str] = field(default_factory=list)


# Permission combinations that are typical of abusive apps.
SUSPICIOUS_COMBOS: tuple[tuple[str, str], ...] = (
    ("send_sms", "read_contacts"),
    ("send_sms", "call_phone"),
    ("read_sms", "send_sms"),
    ("location", "read_contacts"),
    ("camera", "microphone"),
    ("install_apps", "internet"),
)


def detect_malicious_app(manifest: AppManifest) -> MaliciousAppVerdict:
    """Heuristically flag a manifest as suspicious.

    Flags: unsigned + network-capable, dangerous permission clusters,
    and known suspicious permission combinations.
    """
    reasons: list[str] = []
    confidence = 0.0
    if not manifest.signed and manifest.network_capable:
        confidence += 0.4
        reasons.append("unsigned-network-app")
    dangerous = {p.name for p in manifest.dangerous_permissions()}
    for a, b in SUSPICIOUS_COMBOS:
        if a in dangerous and b in dangerous:
            confidence += 0.5
            reasons.append(f"suspicious-combination:{a}+{b}")
            break
    if len(dangerous) >= 5:
        confidence += 0.2
        reasons.append("dangerous-permission-cluster")
    if not manifest.signed:
        confidence += 0.1
    confidence = min(confidence, 1.0)
    return MaliciousAppVerdict(
        manifest.package, confidence >= 0.5, confidence, reasons
    )
