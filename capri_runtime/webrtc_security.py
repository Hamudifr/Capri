"""WebRTC / real-time media security (S156): peer-connection
modeling, signaling-auth checks, DTLS-SRTP media validation, data
channel posture, and WebRTC risk scoring.

A dependency-free reference model of the WebRTC-security layer,
encoded as tested primitives (stdlib only) so it can be trained
against offline.

Covers:
- Peer connections: WebRTC peer connections with role and state
- Signaling: signaling-channel authentication and integrity
- Media: DTLS-SRTP media encryption and SRTCP checks
- Data channels: data-channel encryption and origin checks
- Offer/answer: SDP offer/answer validation
- WebRTC risk scoring: signaling, media, and data-channel factors
"""

from __future__ import annotations

from dataclasses import dataclass, field

__all__ = [
    "WebRTCSecurityError",
    "PeerConnection",
    "SignalingChannel",
    "SignalingVerdict",
    "check_signaling",
    "MediaConfig",
    "MediaVerdict",
    "check_media",
    "DataChannelConfig",
    "DataChannelVerdict",
    "check_data_channel",
    "SDPOffer",
    "OfferVerdict",
    "validate_sdp_offer",
    "WebRTCRisk",
    "score_webrtc_risk"
]


class WebRTCSecurityError(Exception):
    """Raised on invalid WebRTC-security inputs."""


@dataclass
class PeerConnection:
    """A WebRTC peer connection."""

    connection_id: str
    role: str = "offerer"        # offerer, answerer
    state: str = "new"           # new, connecting, connected, closed
    dtls_enabled: bool = False

    def __post_init__(self) -> None:
        if self.role not in ("offerer", "answerer"):
            raise WebRTCSecurityError(f"unknown role: {self.role}")
        if self.state not in ("new", "connecting", "connected", "closed"):
            raise WebRTCSecurityError(f"unknown state: {self.state}")


@dataclass
class SignalingChannel:
    """A WebRTC signaling channel."""

    channel_id: str
    encrypted: bool = False
    authenticated: bool = False
    origin_checked: bool = False


@dataclass
class SignalingVerdict:
    """Result of a signaling check."""

    safe: bool
    reasons: list[str] = field(default_factory=list)


def check_signaling(channel: SignalingChannel) -> SignalingVerdict:
    """Check the signaling channel's posture."""
    reasons: list[str] = []
    if not channel.encrypted:
        reasons.append("signaling-not-encrypted")
    if not channel.authenticated:
        reasons.append("signaling-not-authenticated")
    if not channel.origin_checked:
        reasons.append("signaling-origin-unchecked")
    return SignalingVerdict(not reasons, reasons)


@dataclass
class MediaConfig:
    """A media-stream configuration."""

    dtls_enabled: bool = False
    srtcp_enabled: bool = False
    mixed_ciphers: bool = False


@dataclass
class MediaVerdict:
    """Result of a media check."""

    safe: bool
    reasons: list[str] = field(default_factory=list)


def check_media(config: MediaConfig) -> MediaVerdict:
    """Check DTLS-SRTP media posture."""
    reasons: list[str] = []
    if not config.dtls_enabled:
        reasons.append("dtls-not-enabled")
    if not config.srtcp_enabled:
        reasons.append("srtcp-not-enabled")
    if config.mixed_ciphers:
        reasons.append("mixed-cipher-suites")
    return MediaVerdict(not reasons, reasons)


@dataclass
class DataChannelConfig:
    """A data-channel configuration."""

    encrypted: bool = False
    origin_restricted: bool = False
    negotiated: bool = False


@dataclass
class DataChannelVerdict:
    """Result of a data-channel check."""

    safe: bool
    reasons: list[str] = field(default_factory=list)


def check_data_channel(config: DataChannelConfig) -> DataChannelVerdict:
    """Check data-channel posture."""
    reasons: list[str] = []
    if not config.encrypted:
        reasons.append("data-channel-not-encrypted")
    if not config.origin_restricted:
        reasons.append("data-channel-origin-unrestricted")
    if not config.negotiated:
        reasons.append("data-channel-not-negotiated")
    return DataChannelVerdict(not reasons, reasons)


@dataclass
class SDPOffer:
    """An SDP offer."""

    offer_id: str
    ice_candidates: int = 0
    dtls_fingerprint: str = ""
    valid: bool = True


@dataclass
class OfferVerdict:
    """Result of an SDP offer validation."""

    valid: bool
    reasons: list[str] = field(default_factory=list)


def validate_sdp_offer(offer: SDPOffer) -> OfferVerdict:
    """Validate an SDP offer."""
    reasons: list[str] = []
    if not offer.offer_id:
        reasons.append("missing-offer-id")
    if not offer.dtls_fingerprint:
        reasons.append("missing-dtls-fingerprint")
    if not offer.valid:
        reasons.append("offer-invalid")
    return OfferVerdict(not reasons, reasons)


@dataclass
class WebRTCRisk:
    """A WebRTC-security risk assessment."""

    score: float
    level: str
    factors: list[str] = field(default_factory=list)


def score_webrtc_risk(peer: PeerConnection,
                      signaling: SignalingVerdict,
                      media: MediaVerdict,
                      data: DataChannelVerdict,
                      offer: OfferVerdict) -> WebRTCRisk:
    """Score WebRTC risk from signaling, media, data, and offer."""
    score = 0.0
    factors: list[str] = []
    if not signaling.safe:
        score += 30.0
        factors.extend(signaling.reasons)
    if not media.safe:
        score += 30.0
        factors.extend(media.reasons)
    if not data.safe:
        score += 20.0
        factors.extend(data.reasons)
    if not offer.valid:
        score += 20.0
        factors.extend(offer.reasons)
    score = min(score, 100.0)
    if score >= 70:
        level = "critical"
    elif score >= 40:
        level = "high"
    elif score >= 20:
        level = "medium"
    else:
        level = "low"
    return WebRTCRisk(score, level, factors)
