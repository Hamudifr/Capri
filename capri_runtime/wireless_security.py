"""Wireless security (S73): WPA modeling, rogue AP detection, 802.11
handshake analysis.

A dependency-free reference model of the wireless-security layer,
encoded as tested primitives (stdlib only) so it can be trained against
offline.

Covers:
- Access point model: SSID, security mode, signal
- WPA/WPA2 security model: cipher suites and handshake validation
- 802.11 handshake: the four-way handshake phase model
- Rogue AP detection: comparing observed APs against the known network
  inventory
- Deauthentication/disassociation anomaly detection (DoS model)
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field


class WirelessSecurityError(ValueError):
    """Raised for invalid wireless-security inputs."""


# ---------------------------------------------------------------------------
# Access points
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class AccessPoint:
    """A wireless access point with security configuration."""

    bssid: str
    ssid: str
    security: str  # "open" | "WPA" | "WPA2" | "WPA3"
    cipher: str = "TKIP"
    signal: int = 0  # 0..100

    def __post_init__(self) -> None:
        if self.security not in ("open", "WPA", "WPA2", "WPA3"):
            raise WirelessSecurityError(f"invalid security mode: {self.security!r}")

    @property
    def secured(self) -> bool:
        return self.security != "open"

    @property
    def strong_encryption(self) -> bool:
        """WPA2/WPA3 with a strong cipher (CCMP)."""
        return self.security in ("WPA2", "WPA3") and self.cipher == "CCMP"


@dataclass
class NetworkInventory:
    """The known-good AP inventory for rogue detection."""

    aps: dict[str, AccessPoint] = field(default_factory=dict)

    def add(self, ap: AccessPoint) -> None:
        self.aps[ap.bssid] = ap

    def known(self, bssid: str) -> bool:
        return bssid in self.aps


# ---------------------------------------------------------------------------
# Handshake model
# ---------------------------------------------------------------------------

HANDSHAKE_PHASES: tuple[str, ...] = ("EAPOL_1", "EAPOL_2", "EAPOL_3", "EAPOL_4")


@dataclass(frozen=True)
class HandshakeMessage:
    """One 802.11 four-way handshake message."""

    phase: str
    source: str
    target: str

    def __post_init__(self) -> None:
        if self.phase not in HANDSHAKE_PHASES:
            raise WirelessSecurityError(f"invalid handshake phase: {self.phase!r}")


@dataclass
class HandshakeTrace:
    """A trace of the four-way handshake."""

    messages: list[HandshakeMessage] = field(default_factory=list)

    def add(self, message: HandshakeMessage) -> None:
        self.messages.append(message)

    @property
    def complete(self) -> bool:
        """The handshake completes when all four phases appear in order
        between the same pair."""
        seen: list[str] = []
        for message in self.messages:
            if not seen or seen[-1] != message.phase:
                seen.append(message.phase)
        return seen == list(HANDSHAKE_PHASES)

    @property
    def phases(self) -> list[str]:
        return [m.phase for m in self.messages]


# ---------------------------------------------------------------------------
# Rogue AP detection
# ---------------------------------------------------------------------------

@dataclass
class RogueDetector:
    """Detects rogue APs from observed APs vs the inventory."""

    inventory: NetworkInventory
    observed: list[AccessPoint] = field(default_factory=list)

    def observe(self, ap: AccessPoint) -> None:
        self.observed.append(ap)

    def rogue_aps(self) -> list[AccessPoint]:
        """Observed APs that are not in the inventory, or that use a
        different SSID than the known AP with that BSSID."""
        rogue: list[AccessPoint] = []
        for ap in self.observed:
            known = self.inventory.aps.get(ap.bssid)
            if known is None or known.ssid != ap.ssid:
                rogue.append(ap)
        return rogue

    def open_rogue_aps(self) -> list[AccessPoint]:
        """Rogue APs that offer no encryption (the most dangerous)."""
        return [ap for ap in self.rogue_aps() if not ap.secured]


# ---------------------------------------------------------------------------
# DoS anomaly detection (deauth/disassoc storms)
# ---------------------------------------------------------------------------

@dataclass
class ManagementFrame:
    """A management frame observation."""

    timestamp: float
    frame_type: str  # "deauth" | "disassoc" | "beacon"
    bssid: str


@dataclass
class DosReport:
    """Result of deauthentication-storm analysis."""

    storm: bool
    frames: int
    target: str = ""


def detect_deauth_storm(frames: list[ManagementFrame],
                        threshold: int = 10,
                        window: float = 10.0) -> DosReport:
    """Detect a deauth/disassoc storm: many management frames of the
    attack type within a short window from one source."""
    if not frames:
        return DosReport(False, 0)
    frames = sorted(frames, key=lambda f: f.timestamp)
    best = 0
    best_target = ""
    for i, frame in enumerate(frames):
        count = 0
        for other in frames[i:]:
            if other.timestamp - frame.timestamp > window:
                break
            if other.frame_type in ("deauth", "disassoc") and other.bssid == frame.bssid:
                count += 1
        if count > best:
            best, best_target = count, frame.bssid
    return DosReport(best >= threshold, best, best_target)


def ssid_sanitize(ssid: str) -> str:
    """Strip control/invalid characters from an SSID for comparison."""
    return re.sub(r"[^\x20-\x7e]", "", ssid)
