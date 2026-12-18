"""5G core / NFV security (S153): network-function modeling, slice
posture, NFV orchestration checks, subscription-manager integrity,
and 5G-core risk scoring.

A dependency-free reference model of the 5G-core security layer,
encoded as tested primitives (stdlib only) so it can be trained
against offline.

Covers:
- Network functions: 5G core functions (AMF, SMF, UPF) with roles
  and versions
- Slices: network slices with isolation and SLA posture
- NFV: virtualized function placement and management checks
- Subscription manager: subscription data and SUPI integrity
- Signaling posture: N2/N11 interface protection checks
- 5G-core risk scoring: function, slice, NFV, and signaling factors
"""

from __future__ import annotations

from dataclasses import dataclass, field

__all__ = [
    "CoreSecurityError",
    "CoreFunction",
    "NetworkSlice",
    "NFVPlacement",
    "NFVVerdict",
    "check_nfv",
    "SliceVerdict",
    "check_slice",
    "SubscriptionManager",
    "SubscriptionVerdict",
    "check_subscription",
    "InterfaceVerdict",
    "check_interface",
    "CoreRisk",
    "score_core_risk"
]


class CoreSecurityError(Exception):
    """Raised on invalid 5G-core-security inputs."""


@dataclass
class CoreFunction:
    """A 5G core network function."""

    name: str
    function_type: str = "amf"   # amf, smf, upf, ausf, udr
    version: str = "1.0"
    auth_required: bool = True

    def __post_init__(self) -> None:
        if self.function_type not in ("amf", "smf", "upf", "ausf", "udr"):
            raise CoreSecurityError(
                f"unknown function type: {self.function_type}")


@dataclass
class NetworkSlice:
    """A 5G network slice."""

    slice_id: str
    isolation: str = "partial"   # full, partial, none
    sla_mbps: float = 100.0
    dedicated_upf: bool = False

    def __post_init__(self) -> None:
        if self.isolation not in ("full", "partial", "none"):
            raise CoreSecurityError(f"unknown isolation: {self.isolation}")


@dataclass
class NFVPlacement:
    """An NFV function placement."""

    function_name: str
    host_zone: str = "core"
    managed: bool = False
    resource_isolated: bool = False


@dataclass
class NFVVerdict:
    """Result of an NFV check."""

    safe: bool
    reasons: list[str] = field(default_factory=list)


def check_nfv(placement: NFVPlacement) -> NFVVerdict:
    """Check NFV function placement posture."""
    reasons: list[str] = []
    if not placement.managed:
        reasons.append("function-unmanaged")
    if not placement.resource_isolated:
        reasons.append("resources-not-isolated")
    return NFVVerdict(not reasons, reasons)


@dataclass
class SliceVerdict:
    """Result of a slice check."""

    safe: bool
    reasons: list[str] = field(default_factory=list)


def check_slice(slice_: NetworkSlice) -> SliceVerdict:
    """Check a network slice's isolation posture."""
    reasons: list[str] = []
    if slice_.isolation == "none":
        reasons.append("no-slice-isolation")
    if not slice_.dedicated_upf and slice_.isolation == "full":
        reasons.append("full-isolation-no-dedicated-upf")
    return SliceVerdict(not reasons, reasons)


@dataclass
class SubscriptionManager:
    """A subscription manager holding subscriber data."""

    manager_id: str
    suppi_protected: bool = False
    data_encrypted: bool = False
    profiles_segmented: bool = False


@dataclass
class SubscriptionVerdict:
    """Result of a subscription check."""

    safe: bool
    reasons: list[str] = field(default_factory=list)


def check_subscription(manager: SubscriptionManager) -> SubscriptionVerdict:
    """Check subscription-manager data posture."""
    reasons: list[str] = []
    if not manager.suppi_protected:
        reasons.append("suppi-unprotected")
    if not manager.data_encrypted:
        reasons.append("subscription-data-unencrypted")
    if not manager.profiles_segmented:
        reasons.append("profiles-not-segmented")
    return SubscriptionVerdict(not reasons, reasons)


@dataclass
class InterfaceVerdict:
    """Result of a core-interface check."""

    protected: bool
    reasons: list[str] = field(default_factory=list)


def check_interface(name: str, encrypted: bool = False,
                    authenticated: bool = False) -> InterfaceVerdict:
    """Check an N2/N11-style core interface."""
    reasons: list[str] = []
    if not encrypted:
        reasons.append(f"{name}-not-encrypted")
    if not authenticated:
        reasons.append(f"{name}-not-authenticated")
    return InterfaceVerdict(not reasons, reasons)


@dataclass
class CoreRisk:
    """A 5G-core-security risk assessment."""

    score: float
    level: str
    factors: list[str] = field(default_factory=list)


def score_core_risk(function: CoreFunction,
                    slice_: NetworkSlice,
                    nfv: NFVVerdict,
                    subscription: SubscriptionVerdict,
                    interface: InterfaceVerdict) -> CoreRisk:
    """Score 5G-core risk from function, slice, NFV, subscription,
    and interface factors."""
    score = 0.0
    factors: list[str] = []
    if not function.auth_required:
        score += 25.0
        factors.append("function-no-auth")
    if not slice_.isolation or slice_.isolation == "none":
        score += 25.0
        factors.append("slice-unisolated")
    if not nfv.safe:
        score += 20.0
        factors.extend(nfv.reasons)
    if not subscription.safe:
        score += 20.0
        factors.extend(subscription.reasons)
    if not interface.protected:
        score += 15.0
        factors.extend(interface.reasons)
    score = min(score, 100.0)
    if score >= 70:
        level = "critical"
    elif score >= 40:
        level = "high"
    elif score >= 20:
        level = "medium"
    else:
        level = "low"
    return CoreRisk(score, level, factors)
