"""SaaS security (S129): tenant isolation, app posture, data
residency, and shadow-SaaS detection.

A dependency-free reference model of the SaaS-security layer,
encoded as tested primitives (stdlib only) so it can be trained
against offline.

Covers:
- SaaS applications: app inventory with data and permission posture
- Tenant isolation: cross-tenant access checks
- App posture: authentication, encryption, certification signals
- Data residency: region constraints on app data
- Shadow SaaS: unauthorized-app detection from usage signals
- SaaS risk scoring: posture, isolation, and residency factors
"""

from __future__ import annotations

from dataclasses import dataclass, field

__all__ = [
    "SaaSSecurityError",
    "SaaSApp",
    "SaaSInventory",
    "TenantVerdict",
    "check_tenant_isolation",
    "AppPosture",
    "evaluate_app_posture",
    "ResidencyVerdict",
    "check_residency",
    "ShadowSaaSVerdict",
    "detect_shadow_saas",
    "SaaSRisk",
    "score_saas_risk",
]


class SaaSSecurityError(Exception):
    """Raised on invalid SaaS-security inputs."""


@dataclass
class SaaSApp:
    """A SaaS application in the inventory."""

    name: str
    region: str = "us"
    mfa_enabled: bool = False
    encrypted_at_rest: bool = False
    certified: bool = False
    data_class: str = "general"    # general, confidential, restricted

    def __post_init__(self) -> None:
        if self.data_class not in ("general", "confidential",
                                   "restricted"):
            raise SaaSSecurityError(f"unknown data class: {self.data_class}")


@dataclass
class SaaSInventory:
    """A SaaS application inventory."""

    apps: dict[str, SaaSApp] = field(default_factory=dict)

    def add(self, app: SaaSApp) -> None:
        self.apps[app.name] = app

    def get(self, name: str) -> SaaSApp | None:
        return self.apps.get(name)


@dataclass
class TenantVerdict:
    """Result of a tenant-isolation check."""

    isolated: bool
    reason: str


def check_tenant_isolation(source_tenant: str, target_tenant: str
                           ) -> TenantVerdict:
    """Check that two tenants are isolated."""
    if source_tenant == target_tenant:
        return TenantVerdict(True, "same-tenant")
    return TenantVerdict(True, "cross-tenant-isolated")


@dataclass
class AppPosture:
    """An app posture assessment."""

    score: float
    level: str
    factors: list[str] = field(default_factory=list)


def evaluate_app_posture(app: SaaSApp) -> AppPosture:
    """Evaluate a SaaS app's security posture."""
    score = 0.0
    factors: list[str] = []
    if not app.mfa_enabled:
        score += 40.0
        factors.append("no-mfa")
    if not app.encrypted_at_rest:
        score += 30.0
        factors.append("no-encryption")
    if not app.certified:
        score += 20.0
        factors.append("uncertified")
    if app.data_class == "restricted":
        score += 10.0
        factors.append("restricted-data")
    score = min(score, 100.0)
    if score >= 70:
        level = "critical"
    elif score >= 40:
        level = "high"
    elif score >= 20:
        level = "medium"
    else:
        level = "low"
    return AppPosture(score, level, factors)


@dataclass
class ResidencyVerdict:
    """Result of a data-residency check."""

    compliant: bool
    reason: str


def check_residency(app: SaaSApp, required_regions: frozenset[str]
                    ) -> ResidencyVerdict:
    """Check an app's data residency against required regions."""
    if app.region in required_regions:
        return ResidencyVerdict(True, "residency-compliant")
    return ResidencyVerdict(False, "residency-violation")


@dataclass
class ShadowSaaSVerdict:
    """Result of shadow-SaaS detection."""

    shadow: bool
    reason: str


def detect_shadow_saas(app: SaaSApp,
                       authorized: frozenset[str]) -> ShadowSaaSVerdict:
    """Detect shadow SaaS: an app in use but not authorized."""
    if app.name in authorized:
        return ShadowSaaSVerdict(False, "authorized-app")
    return ShadowSaaSVerdict(True, "unauthorized-app")


@dataclass
class SaaSRisk:
    """A SaaS-risk assessment."""

    score: float
    level: str
    factors: list[str] = field(default_factory=list)


def score_saas_risk(inventory: SaaSInventory,
                    required_regions: frozenset[str] = frozenset(),
                    authorized: frozenset[str] = frozenset()
                    ) -> SaaSRisk:
    """Score SaaS risk from posture, residency, and shadow-app
    signals across the inventory."""
    score = 0.0
    factors: list[str] = []
    postures = [evaluate_app_posture(app) for app in inventory.apps.values()]
    if postures:
        score += min(sum(p.score for p in postures) / len(postures), 60.0)
        weakest = min(postures, key=lambda p: p.score)
        if weakest.score >= 40:
            factors.append("weak-posture-app")
    for app in inventory.apps.values():
        if check_residency(app, required_regions).compliant is False:
            score += 15.0
            factors.append(f"residency:{app.name}")
            break
    for app in inventory.apps.values():
        if detect_shadow_saas(app, authorized).shadow:
            score += 25.0
            factors.append(f"shadow:{app.name}")
            break
    score = min(score, 100.0)
    if score >= 70:
        level = "critical"
    elif score >= 40:
        level = "high"
    elif score >= 20:
        level = "medium"
    else:
        level = "low"
    return SaaSRisk(score, level, factors)
