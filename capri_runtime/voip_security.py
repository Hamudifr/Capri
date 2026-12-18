"""VoIP / SIP security (S146): SIP registrar and proxy modeling,
call-signaling checks, registration hijack detection, media-plane
posture, and VoIP risk scoring.

A dependency-free reference model of the VoIP-security layer,
encoded as tested primitives (stdlib only) so it can be trained
against offline.

Covers:
- SIP identities: SIP URIs, users, and domain registrations
- SIP messages: REGISTER, INVITE, BYE, and message validation
- Registration checks: digest authentication and hijack detection
- Call signaling: INVITE/BYE sequence validation and call-id checks
- Media posture: RTP encryption and SRTP posture
- VoIP risk scoring: registration, signaling, and media factors
"""

from __future__ import annotations

from dataclasses import dataclass, field

__all__ = [
    "VoIPSecurityError",
    "SIPIdentity",
    "SIPMessage",
    "MessageVerdict",
    "validate_sip_message",
    "RegistrationVerdict",
    "check_registration",
    "CallVerdict",
    "validate_call",
    "MediaVerdict",
    "check_media_posture",
    "VoIPRisk",
    "score_voip_risk"
]


class VoIPSecurityError(Exception):
    """Raised on invalid VoIP-security inputs."""


@dataclass
class SIPIdentity:
    """A SIP identity (user)."""

    sip_uri: str
    domain: str = ""
    password_hash: str = ""

    def __post_init__(self) -> None:
        if not self.sip_uri.startswith("sip:"):
            raise VoIPSecurityError("sip_uri must start with 'sip:'")
        if not self.domain:
            self.domain = self.sip_uri.split("@")[-1] if "@" in self.sip_uri else ""


@dataclass
class SIPMessage:
    """A SIP signaling message."""

    method: str = "REGISTER"     # REGISTER, INVITE, BYE, ACK
    call_id: str = ""
    from_uri: str = ""
    to_uri: str = ""
    auth_present: bool = False


@dataclass
class MessageVerdict:
    """Result of SIP message validation."""

    valid: bool
    reasons: list[str] = field(default_factory=list)


def validate_sip_message(message: SIPMessage) -> MessageVerdict:
    """Validate a SIP message's fields."""
    reasons: list[str] = []
    if message.method not in ("REGISTER", "INVITE", "BYE", "ACK"):
        reasons.append("unknown-method")
    if not message.call_id:
        reasons.append("missing-call-id")
    if not message.from_uri:
        reasons.append("missing-from")
    if not message.to_uri:
        reasons.append("missing-to")
    return MessageVerdict(not reasons, reasons)


@dataclass
class RegistrationVerdict:
    """Result of a registration check."""

    authenticated: bool
    hijacked: bool
    reasons: list[str] = field(default_factory=list)


def check_registration(identity: SIPIdentity,
                       registered_by: str = "",
                       auth_required: bool = True) -> RegistrationVerdict:
    """Check SIP registration authentication and hijack signals."""
    reasons: list[str] = []
    hijacked = False
    if auth_required and not identity.password_hash:
        reasons.append("no-registration-credentials")
    if registered_by and registered_by != identity.sip_uri:
        hijacked = True
        reasons.append("registration-hijack")
    if identity.domain == "":
        reasons.append("missing-domain")
    return RegistrationVerdict(not reasons, hijacked, reasons)


@dataclass
class CallVerdict:
    """Result of a call-signaling check."""

    valid: bool
    reasons: list[str] = field(default_factory=list)


def validate_call(invite: SIPMessage, bye: SIPMessage | None) -> CallVerdict:
    """Validate a call's INVITE/BYE signaling sequence."""
    reasons: list[str] = []
    invite_v = validate_sip_message(invite)
    reasons.extend(invite_v.reasons)
    if bye is not None:
        bye_v = validate_sip_message(bye)
        reasons.extend(bye_v.reasons)
        if bye.call_id != invite.call_id:
            reasons.append("call-id-mismatch")
    return CallVerdict(not reasons, reasons)


@dataclass
class MediaVerdict:
    """Result of a media-plane posture check."""

    safe: bool
    reasons: list[str] = field(default_factory=list)


def check_media_posture(srtp_enabled: bool = False,
                        rtp_port_open: bool = True,
                        dtls_enabled: bool = False) -> MediaVerdict:
    """Check RTP/SRTP media-plane posture."""
    reasons: list[str] = []
    if not srtp_enabled:
        reasons.append("media-not-encrypted")
    if not dtls_enabled:
        reasons.append("media-no-dtls")
    return MediaVerdict(not reasons, reasons)


@dataclass
class VoIPRisk:
    """A VoIP-security risk assessment."""

    score: float
    level: str
    factors: list[str] = field(default_factory=list)


def score_voip_risk(message: MessageVerdict,
                    registration: RegistrationVerdict,
                    call: CallVerdict,
                    media: MediaVerdict) -> VoIPRisk:
    """Score VoIP risk from signaling, registration, call, and media."""
    score = 0.0
    factors: list[str] = []
    if not message.valid:
        score += 25.0
        factors.extend(message.reasons)
    if not registration.authenticated:
        score += 30.0
        factors.extend(registration.reasons)
    if registration.hijacked:
        score += 30.0
        factors.append("registration-hijack")
    if not call.valid:
        score += 20.0
        factors.extend(call.reasons)
    if not media.safe:
        score += 20.0
        factors.extend(media.reasons)
    score = min(score, 100.0)
    if score >= 70:
        level = "critical"
    elif score >= 40:
        level = "high"
    elif score >= 20:
        level = "medium"
    else:
        level = "low"
    return VoIPRisk(score, level, factors)
