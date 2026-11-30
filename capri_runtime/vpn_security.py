"""VPN & tunnel-protocol security (S151): VPN-protocol modeling,
tunnel-authentication checks, key-exchange posture, endpoint
posture, and VPN risk scoring.

A dependency-free reference model of the VPN-security layer,
encoded as tested primitives (stdlib only) so it can be trained
against offline.

Covers:
- VPN protocols: IKEv2/IPsec, WireGuard, and legacy VPN stacks
- Tunnels: VPN tunnels with endpoints and lifetime
- Auth checks: pre-shared-key vs certificate authentication
- Key exchange: IKE/key-exchange posture and rekey signals
- Endpoint posture: VPN endpoint hardening (client, gateway)
- Split-tunnel policy: traffic-routing policy validation
- VPN risk scoring: protocol, auth, key-exchange, and endpoint
  factors
"""

from __future__ import annotations

from dataclasses import dataclass, field

__all__ = [
    "VPNSecurityError",
    "VPNProtocol",
    "VPNTunnel",
    "AuthVerdict",
    "check_tunnel_auth",
    "KeyExchangeVerdict",
    "check_key_exchange",
    "EndpointPosture",
    "EndpointVerdict",
    "check_endpoint",
    "SplitPolicyVerdict",
    "check_split_tunnel",
    "VPNRisk",
    "score_vpn_risk"
]


class VPNSecurityError(Exception):
    """Raised on invalid VPN-security inputs."""


@dataclass
class VPNProtocol:
    """A VPN protocol stack."""

    protocol: str = "wireguard"    # wireguard, ipsec, pptp, l2tp
    min_cipher: str = "aes-256"
    supports_pfs: bool = True
    modern: bool = True

    def __post_init__(self) -> None:
        if self.protocol not in ("wireguard", "ipsec", "pptp", "l2tp"):
            raise VPNSecurityError(f"unknown protocol: {self.protocol}")
        if self.protocol in ("pptp", "l2tp"):
            self.modern = False


@dataclass
class VPNTunnel:
    """A VPN tunnel."""

    tunnel_id: str
    protocol: VPNProtocol = field(default_factory=VPNProtocol)
    endpoint_a: str = ""
    endpoint_b: str = ""
    auth_method: str = "psk"       # psk, certificate, eap
    lifetime_hours: float = 8.0


@dataclass
class AuthVerdict:
    """Result of a tunnel-authentication check."""

    secure: bool
    reasons: list[str] = field(default_factory=list)


def check_tunnel_auth(tunnel: VPNTunnel) -> AuthVerdict:
    """Check a tunnel's authentication posture."""
    reasons: list[str] = []
    if tunnel.auth_method == "psk" and tunnel.protocol.protocol == "ipsec":
        reasons.append("ipsec-psk-weak-auth")
    if not tunnel.endpoint_a or not tunnel.endpoint_b:
        reasons.append("missing-endpoint")
    return AuthVerdict(not reasons, reasons)


@dataclass
class KeyExchangeVerdict:
    """Result of a key-exchange check."""

    secure: bool
    reasons: list[str] = field(default_factory=list)


def check_key_exchange(protocol: VPNProtocol,
                       rekey_hours: float = 8.0,
                       pfs_enabled: bool = True) -> KeyExchangeVerdict:
    """Check the key-exchange posture of a protocol."""
    reasons: list[str] = []
    if not protocol.supports_pfs:
        reasons.append("pfs-unsupported")
    if not pfs_enabled:
        reasons.append("pfs-disabled")
    if rekey_hours > 24.0:
        reasons.append("rekey-interval-too-long")
    return KeyExchangeVerdict(not reasons, reasons)


@dataclass
class EndpointPosture:
    """A VPN endpoint's hardening posture."""

    client_patched: bool = False
    gateway_patched: bool = False
    mfa_enforced: bool = False


@dataclass
class EndpointVerdict:
    """Result of an endpoint check."""

    healthy: bool
    reasons: list[str] = field(default_factory=list)


def check_endpoint(posture: EndpointPosture) -> EndpointVerdict:
    """Check VPN endpoint hardening posture."""
    reasons: list[str] = []
    if not posture.client_patched:
        reasons.append("client-unpatched")
    if not posture.gateway_patched:
        reasons.append("gateway-unpatched")
    if not posture.mfa_enforced:
        reasons.append("no-mfa")
    return EndpointVerdict(not reasons, reasons)


@dataclass
class SplitPolicyVerdict:
    """Result of a split-tunnel policy check."""

    safe: bool
    reasons: list[str] = field(default_factory=list)


def check_split_tunnel(split_enabled: bool = False,
                       sensitive_routes_remote: bool = True) -> SplitPolicyVerdict:
    """Check split-tunnel routing policy."""
    reasons: list[str] = []
    if split_enabled and sensitive_routes_remote:
        reasons.append("sensitive-traffic-local")
    return SplitPolicyVerdict(not reasons, reasons)


@dataclass
class VPNRisk:
    """A VPN-security risk assessment."""

    score: float
    level: str
    factors: list[str] = field(default_factory=list)


def score_vpn_risk(tunnel: VPNTunnel,
                   auth: AuthVerdict,
                   key_exchange: KeyExchangeVerdict,
                   endpoint: EndpointVerdict,
                   split: SplitPolicyVerdict) -> VPNRisk:
    """Score VPN risk from protocol, auth, keys, endpoint, and policy."""
    score = 0.0
    factors: list[str] = []
    if not tunnel.protocol.modern:
        score += 35.0
        factors.append("legacy-protocol")
    if not auth.secure:
        score += 25.0
        factors.extend(auth.reasons)
    if not key_exchange.secure:
        score += 20.0
        factors.extend(key_exchange.reasons)
    if not endpoint.healthy:
        score += 15.0
        factors.extend(endpoint.reasons)
    if not split.safe:
        score += 15.0
        factors.extend(split.reasons)
    score = min(score, 100.0)
    if score >= 70:
        level = "critical"
    elif score >= 40:
        level = "high"
    elif score >= 20:
        level = "medium"
    else:
        level = "low"
    return VPNRisk(score, level, factors)
