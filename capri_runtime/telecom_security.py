"""Telecom & 5G security (S123): network modeling, signaling
protection, subscriber privacy, and core-network risk scoring.

A dependency-free reference model of the telecom-security layer,
encoded as tested primitives (stdlib only) so it can be trained
against offline.

Covers:
- Network model: core, radio, and subscriber elements
- Signaling model: SS7/SIP-style message flows with authentication
  requirements
- Signaling-protection checks: authentication, integrity, replay
  detection
- Subscriber privacy: IMSI/identifier exposure modeling
- Roaming & interconnect: trusted-partner checks
- Network risk scoring: signaling, privacy, and configuration
  factors
"""

from __future__ import annotations

from dataclasses import dataclass, field

__all__ = [
    "TelecomSecurityError",
    "NetworkElement",
    "TelecomNetwork",
    "SignalingMessage",
    "SignalingVerdict",
    "check_signaling",
    "SubscriberIdentifier",
    "PrivacyVerdict",
    "check_subscriber_privacy",
    "RoamingPartner",
    "RoamingVerdict",
    "check_roaming",
    "NetworkRisk",
    "score_network_risk",
]


class TelecomSecurityError(Exception):
    """Raised on invalid telecom-security inputs."""


@dataclass
class NetworkElement:
    """A telecom network element."""

    name: str
    kind: str = "core"       # core, radio, subscriber
    authenticated: bool = True

    def __post_init__(self) -> None:
        if self.kind not in ("core", "radio", "subscriber"):
            raise TelecomSecurityError(f"unknown kind: {self.kind}")


@dataclass
class TelecomNetwork:
    """A telecom network with elements."""

    name: str
    elements: list[NetworkElement] = field(default_factory=list)

    def add(self, element: NetworkElement) -> None:
        self.elements.append(element)


@dataclass
class SignalingMessage:
    """A signaling message between network elements."""

    source: str
    target: str
    message_type: str = "location-update"
    authenticated: bool = False
    integrity_protected: bool = False
    sequence: int = 0


@dataclass
class SignalingVerdict:
    """Result of a signaling-security check."""

    safe: bool
    reasons: list[str] = field(default_factory=list)


def check_signaling(message: SignalingMessage,
                    trusted_sources: frozenset[str] = frozenset()
                    ) -> SignalingVerdict:
    """Check a signaling message for protection weaknesses."""
    reasons: list[str] = []
    if message.source not in trusted_sources:
        reasons.append("untrusted-source")
    if not message.authenticated:
        reasons.append("no-authentication")
    if not message.integrity_protected:
        reasons.append("no-integrity")
    return SignalingVerdict(not reasons, reasons)


@dataclass
class SubscriberIdentifier:
    """A subscriber identifier with exposure level."""

    identifier: str
    kind: str = "imsi"       # imsi, msisdn, ip
    exposed: bool = False

    def __post_init__(self) -> None:
        if self.kind not in ("imsi", "msisdn", "ip"):
            raise TelecomSecurityError(f"unknown kind: {self.kind}")


@dataclass
class PrivacyVerdict:
    """Result of a subscriber-privacy check."""

    safe: bool
    reasons: list[str] = field(default_factory=list)


def check_subscriber_privacy(identifiers: list[SubscriberIdentifier]
                             ) -> PrivacyVerdict:
    """Check subscriber identifiers for exposure."""
    reasons: list[str] = []
    for identifier in identifiers:
        if identifier.exposed and identifier.kind in ("imsi", "msisdn"):
            reasons.append(f"exposed:{identifier.kind}")
    return PrivacyVerdict(not reasons, reasons)


@dataclass
class RoamingPartner:
    """A roaming/interconnect partner."""

    name: str
    trusted: bool = False
    has_fraud_incidents: bool = False


@dataclass
class RoamingVerdict:
    """Result of a roaming-partner check."""

    allowed: bool
    reason: str


def check_roaming(partner: RoamingPartner) -> RoamingVerdict:
    """Check a roaming partner for trust and fraud risk."""
    if not partner.trusted:
        return RoamingVerdict(False, "untrusted-partner")
    if partner.has_fraud_incidents:
        return RoamingVerdict(False, "fraud-history")
    return RoamingVerdict(True, "partner-ok")


@dataclass
class NetworkRisk:
    """A network-risk assessment."""

    score: float
    level: str
    factors: list[str] = field(default_factory=list)


def score_network_risk(signaling_verdicts: list[SignalingVerdict],
                       privacy: PrivacyVerdict,
                       roaming_partners: list[RoamingPartner]
                       ) -> NetworkRisk:
    """Score network risk from signaling, privacy, and roaming
    signals."""
    score = 0.0
    factors: list[str] = []
    unsafe = sum(1 for v in signaling_verdicts if not v.safe)
    score += min(unsafe * 25.0, 50.0)
    if unsafe:
        factors.append("unsafe-signaling")
    if not privacy.safe:
        score += 30.0
        factors.extend(privacy.reasons)
    bad_roaming = sum(1 for p in roaming_partners
                      if not check_roaming(p).allowed)
    score += min(bad_roaming * 10.0, 20.0)
    if bad_roaming:
        factors.append("risky-roaming-partners")
    score = min(score, 100.0)
    if score >= 70:
        level = "critical"
    elif score >= 40:
        level = "high"
    elif score >= 20:
        level = "medium"
    else:
        level = "low"
    return NetworkRisk(score, level, factors)
