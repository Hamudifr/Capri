"""Service mesh security (S155): control-plane modeling, mTLS
posture, sidecar and data-plane policy checks, east-west traffic
validation, and mesh risk scoring.

A dependency-free reference model of the service-mesh security layer,
encoded as tested primitives (stdlib only) so it can be trained
against offline.

Covers:
- Control plane: mesh control-plane components and versions
- Workloads: mesh workloads with identity and mTLS posture
- mTLS checks: workload-to-workload encryption and identity checks
- Data plane: sidecar proxy posture and policy enforcement
- East-west traffic: service-to-service policy validation
- Mesh risk scoring: control-plane, mTLS, and policy factors
"""

from __future__ import annotations

from dataclasses import dataclass, field

__all__ = [
    "MeshSecurityError",
    "ControlPlane",
    "MeshWorkload",
    "MTLSVerdict",
    "check_mtls",
    "SidecarPosture",
    "SidecarVerdict",
    "check_sidecar",
    "TrafficPolicy",
    "TrafficVerdict",
    "check_traffic_policy",
    "MeshRisk",
    "score_mesh_risk"
]


class MeshSecurityError(Exception):
    """Raised on invalid mesh-security inputs."""


@dataclass
class ControlPlane:
    """A service-mesh control plane."""

    name: str
    version: str = "1.0"
    api_encrypted: bool = False
    rbac_enabled: bool = False


@dataclass
class MeshWorkload:
    """A mesh workload (service instance)."""

    workload_id: str
    service: str = ""
    mtls_enabled: bool = False
    identity: str = ""

    def __post_init__(self) -> None:
        if not self.workload_id:
            raise MeshSecurityError("workload requires an id")


@dataclass
class MTLSVerdict:
    """Result of an mTLS check."""

    encrypted: bool
    authenticated: bool
    reasons: list[str] = field(default_factory=list)


def check_mtls(source: MeshWorkload,
               target: MeshWorkload) -> MTLSVerdict:
    """Check workload-to-workload mTLS posture."""
    reasons: list[str] = []
    encrypted = source.mtls_enabled and target.mtls_enabled
    authenticated = bool(source.identity) and bool(target.identity)
    if not encrypted:
        reasons.append("mtls-not-enabled")
    if not authenticated:
        reasons.append("workload-identity-missing")
    return MTLSVerdict(encrypted, authenticated, reasons)


@dataclass
class SidecarPosture:
    """A sidecar proxy posture."""

    present: bool = False
    policy_enforced: bool = False
    telemetry_enabled: bool = False


@dataclass
class SidecarVerdict:
    """Result of a sidecar check."""

    healthy: bool
    reasons: list[str] = field(default_factory=list)


def check_sidecar(posture: SidecarPosture) -> SidecarVerdict:
    """Check sidecar proxy posture."""
    reasons: list[str] = []
    if not posture.present:
        reasons.append("sidecar-absent")
    if not posture.policy_enforced:
        reasons.append("policy-not-enforced")
    return SidecarVerdict(not reasons, reasons)


@dataclass
class TrafficPolicy:
    """An east-west traffic policy."""

    source_service: str
    target_service: str
    allowed: bool = False
    requires_mtls: bool = True


@dataclass
class TrafficVerdict:
    """Result of a traffic-policy check."""

    allowed: bool
    reason: str


def check_traffic_policy(policy: TrafficPolicy,
                         mtls: MTLSVerdict) -> TrafficVerdict:
    """Validate an east-west traffic policy."""
    if not policy.allowed:
        return TrafficVerdict(False, "policy-denied")
    if policy.requires_mtls and not mtls.encrypted:
        return TrafficVerdict(False, "mtls-required")
    return TrafficVerdict(True, "policy-allowed")


@dataclass
class MeshRisk:
    """A service-mesh risk assessment."""

    score: float
    level: str
    factors: list[str] = field(default_factory=list)


def score_mesh_risk(control: ControlPlane,
                    mtls: MTLSVerdict,
                    sidecar: SidecarVerdict,
                    traffic: TrafficVerdict) -> MeshRisk:
    """Score mesh risk from control plane, mTLS, sidecar, and policy."""
    score = 0.0
    factors: list[str] = []
    if not control.api_encrypted:
        score += 25.0
        factors.append("control-plane-api-unencrypted")
    if not control.rbac_enabled:
        score += 15.0
        factors.append("control-plane-rbac-disabled")
    if not mtls.encrypted:
        score += 25.0
        factors.extend(mtls.reasons)
    if not sidecar.healthy:
        score += 20.0
        factors.extend(sidecar.reasons)
    if not traffic.allowed:
        score += 15.0
        factors.append(f"traffic:{traffic.reason}")
    score = min(score, 100.0)
    if score >= 70:
        level = "critical"
    elif score >= 40:
        level = "high"
    elif score >= 20:
        level = "medium"
    else:
        level = "low"
    return MeshRisk(score, level, factors)
