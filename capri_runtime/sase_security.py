"""SASE / SD-WAN security (S134): secure-access modeling, edge
posture, policy enforcement, and SASE-risk scoring.

A dependency-free reference model of the SASE/SD-WAN layer,
encoded as tested primitives (stdlib only) so it can be trained
against offline.

Covers:
- SASE sites: branch/edge sites with identity and posture
- Access policies: SASE-style access rules per site and user
- Edge posture: device posture signals at the edge
- Policy enforcement: access decisions from policy + posture
- Tunnel security: encrypted tunnel posture for WAN links
- SASE risk scoring: posture, policy, and tunnel factors
"""

from __future__ import annotations

from dataclasses import dataclass, field

__all__ = [
    "SASESecurityError",
    "SASESite",
    "SASENetwork",
    "AccessPolicy",
    "AccessVerdict",
    "check_access",
    "EdgePosture",
    "PostureVerdict",
    "evaluate_edge_posture",
    "TunnelProfile",
    "TunnelVerdict",
    "check_tunnel",
    "SASERisk",
    "score_sase_risk"
]


class SASESecurityError(Exception):
    """Raised on invalid SASE-security inputs."""


@dataclass
class SASESite:
    """A SASE/SD-WAN edge site."""

    name: str
    kind: str = "branch"      # branch, datacenter, remote
    authorized: bool = True

    def __post_init__(self) -> None:
        if self.kind not in ("branch", "datacenter", "remote"):
            raise SASESecurityError(f"unknown kind: {self.kind}")


@dataclass
class SASENetwork:
    """A SASE network of sites."""

    sites: dict[str, SASESite] = field(default_factory=dict)

    def add(self, site: SASESite) -> None:
        self.sites[site.name] = site


@dataclass
class AccessPolicy:
    """A SASE access policy rule."""

    name: str
    site: str = ""
    required_posture: float = 0.0    # minimum posture score
    allow_remote: bool = False


@dataclass
class AccessVerdict:
    """Result of a SASE access decision."""

    allowed: bool
    reason: str


def check_access(site: SASESite, policy: AccessPolicy,
                 posture_score: float) -> AccessVerdict:
    """Check SASE access: site authorization, posture, and policy."""
    if not site.authorized:
        return AccessVerdict(False, "site-unauthorized")
    if posture_score < policy.required_posture:
        return AccessVerdict(False, "posture-below-required")
    if site.kind == "remote" and not policy.allow_remote:
        return AccessVerdict(False, "remote-not-allowed")
    return AccessVerdict(True, "access-granted")


@dataclass
class EdgePosture:
    """Edge device posture signals."""

    site: str
    posture_score: float = 0.0
    encryption_enabled: bool = False
    patch_level: int = 0


@dataclass
class PostureVerdict:
    """Result of edge-posture evaluation."""

    healthy: bool
    reasons: list[str] = field(default_factory=list)


def evaluate_edge_posture(edge: EdgePosture,
                          min_patch_level: int = 3) -> PostureVerdict:
    """Evaluate edge posture from signals."""
    reasons: list[str] = []
    if not edge.encryption_enabled:
        reasons.append("encryption-disabled")
    if edge.patch_level < min_patch_level:
        reasons.append("patch-below-minimum")
    if edge.posture_score < 40.0:
        reasons.append("weak-posture-score")
    return PostureVerdict(not reasons, reasons)


@dataclass
class TunnelProfile:
    """A WAN tunnel profile."""

    tunnel_id: str
    encrypted: bool = False
    mutual_auth: bool = False
    lifetime_hours: float = 0.0


@dataclass
class TunnelVerdict:
    """Result of a tunnel-security check."""

    safe: bool
    reasons: list[str] = field(default_factory=list)


def check_tunnel(tunnel: TunnelProfile) -> TunnelVerdict:
    """Check a tunnel for encryption and authentication."""
    reasons: list[str] = []
    if not tunnel.encrypted:
        reasons.append("no-encryption")
    if not tunnel.mutual_auth:
        reasons.append("no-mutual-auth")
    if tunnel.lifetime_hours > 168.0:
        reasons.append("lifetime-too-long")
    return TunnelVerdict(not reasons, reasons)


@dataclass
class SASERisk:
    """A SASE-risk assessment."""

    score: float
    level: str
    factors: list[str] = field(default_factory=list)


def score_sase_risk(network: SASENetwork,
                    postures: list[EdgePosture],
                    tunnels: list[TunnelProfile]) -> SASERisk:
    """Score SASE risk from site posture and tunnel posture."""
    score = 0.0
    factors: list[str] = []
    unauthorized = sum(1 for s in network.sites.values()
                       if not s.authorized)
    score += min(unauthorized * 25.0, 40.0)
    if unauthorized:
        factors.append("unauthorized-sites")
    weak_postures = sum(1 for p in postures
                        if not evaluate_edge_posture(p).healthy)
    score += min(weak_postures * 20.0, 40.0)
    if weak_postures:
        factors.append("weak-edge-posture")
    unsafe_tunnels = sum(1 for t in tunnels
                         if not check_tunnel(t).safe)
    score += min(unsafe_tunnels * 10.0, 20.0)
    if unsafe_tunnels:
        factors.append("unsafe-tunnels")
    score = min(score, 100.0)
    if score >= 70:
        level = "critical"
    elif score >= 40:
        level = "high"
    elif score >= 20:
        level = "medium"
    else:
        level = "low"
    return SASERisk(score, level, factors)
