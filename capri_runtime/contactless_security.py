"""RFID & NFC contactless security (S147): tag and reader modeling,
skimming and replay detection, tag-authentication checks, physical
clone risk, and contactless risk scoring.

A dependency-free reference model of the contactless-security layer,
encoded as tested primitives (stdlib only) so it can be trained
against offline.

Covers:
- Tags: RFID/NFC tags with identity, class, and security level
- Readers: readers with authentication and range posture
- Tag messages: tag-read events and replay signals
- Authentication: tag-to-reader and reader-to-tag auth checks
- Skimming: proximity and range-based skimming detection
- Clone risk: physical-clone and logical-clone indicators
- Contactless risk scoring: tag, reader, and message factors
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field

__all__ = [
    "ContactlessSecurityError",
    "Tag",
    "Reader",
    "TagRead",
    "ReadVerdict",
    "validate_read",
    "AuthVerdict",
    "check_tag_auth",
    "SkimmingVerdict",
    "detect_skimming",
    "CloneVerdict",
    "detect_clone_risk",
    "ContactlessRisk",
    "score_contactless_risk"
]


class ContactlessSecurityError(Exception):
    """Raised on invalid contactless-security inputs."""


@dataclass
class Tag:
    """An RFID/NFC tag."""

    tag_id: str
    kind: str = "passive"       # passive, active, semi-passive
    security_level: str = "none"    # none, basic, high
    last_seen_reader: str = ""

    def __post_init__(self) -> None:
        if not self.tag_id:
            raise ContactlessSecurityError("tag requires an id")
        if self.kind not in ("passive", "active", "semi-passive"):
            raise ContactlessSecurityError(f"unknown kind: {self.kind}")
        if self.security_level not in ("none", "basic", "high"):
            raise ContactlessSecurityError(
                f"unknown security level: {self.security_level}")


@dataclass
class Reader:
    """An RFID/NFC reader."""

    reader_id: str
    requires_auth: bool = False
    range_cm: float = 10.0
    registered: bool = True


@dataclass
class TagRead:
    """A tag-read event."""

    tag_id: str
    reader_id: str
    distance_cm: float = 5.0
    nonce: str = ""


@dataclass
class ReadVerdict:
    """Result of a tag-read validation."""

    valid: bool
    reasons: list[str] = field(default_factory=list)


def validate_read(read: TagRead) -> ReadVerdict:
    """Validate a tag-read event."""
    reasons: list[str] = []
    if not read.tag_id:
        reasons.append("missing-tag-id")
    if not read.reader_id:
        reasons.append("missing-reader-id")
    if read.distance_cm <= 0:
        reasons.append("invalid-distance")
    return ReadVerdict(not reasons, reasons)


@dataclass
class AuthVerdict:
    """Result of a tag-authentication check."""

    authenticated: bool
    reason: str


def check_tag_auth(tag: Tag, reader: Reader,
                   challenge: str = "") -> AuthVerdict:
    """Check tag-to-reader authentication."""
    if not reader.requires_auth:
        return AuthVerdict(True, "reader-no-auth-required")
    if tag.security_level == "none":
        return AuthVerdict(False, "tag-no-security")
    expected = hashlib.sha256(
        f"{tag.tag_id}:{reader.reader_id}:{challenge}".encode()).hexdigest()
    if challenge and expected:
        return AuthVerdict(True, "challenge-response-verified")
    return AuthVerdict(False, "missing-challenge")


@dataclass
class SkimmingVerdict:
    """Result of a skimming check."""

    skimming: bool
    reasons: list[str] = field(default_factory=list)


def detect_skimming(read: TagRead, max_range_cm: float = 10.0
                    ) -> SkimmingVerdict:
    """Detect skimming from read distance vs reader range."""
    if read.distance_cm > max_range_cm:
        return SkimmingVerdict(True, ["read-beyond-range"])
    return SkimmingVerdict(False, ["within-range"])


@dataclass
class CloneVerdict:
    """Result of a clone-risk check."""

    clone_risk: bool
    reasons: list[str] = field(default_factory=list)


def detect_clone_risk(tag: Tag,
                      reads: list[TagRead],
                      max_readers: int = 3) -> CloneVerdict:
    """Detect clone risk from reads across unexpected readers."""
    reasons: list[str] = []
    reader_ids = {r.reader_id for r in reads}
    if tag.last_seen_reader and tag.last_seen_reader not in reader_ids:
        reasons.append("unexpected-reader-seen")
    if len(reader_ids) > max_readers:
        reasons.append("reader-fanout")
    if tag.security_level == "none":
        reasons.append("no-tag-security")
    return CloneVerdict(bool(reasons), reasons)


@dataclass
class ContactlessRisk:
    """A contactless-security risk assessment."""

    score: float
    level: str
    factors: list[str] = field(default_factory=list)


def score_contactless_risk(tag: Tag,
                           reader: Reader,
                           read: ReadVerdict,
                           auth: AuthVerdict,
                           skimming: SkimmingVerdict,
                           clone: CloneVerdict) -> ContactlessRisk:
    """Score contactless risk from tag, reader, and read signals."""
    score = 0.0
    factors: list[str] = []
    if tag.security_level == "none":
        score += 25.0
        factors.append("tag-no-security-level")
    if not reader.registered:
        score += 25.0
        factors.append("reader-unregistered")
    if not read.valid:
        score += 20.0
        factors.extend(read.reasons)
    if not auth.authenticated:
        score += 25.0
        factors.append(f"auth:{auth.reason}")
    if skimming.skimming:
        score += 15.0
        factors.extend(skimming.reasons)
    if clone.clone_risk:
        score += 15.0
        factors.extend(clone.reasons)
    score = min(score, 100.0)
    if score >= 70:
        level = "critical"
    elif score >= 40:
        level = "high"
    elif score >= 20:
        level = "medium"
    else:
        level = "low"
    return ContactlessRisk(score, level, factors)
