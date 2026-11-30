"""Biometric & modern authentication security (S83): presentation
attacks, template protection, MFA risk scoring.

A dependency-free reference model of the biometric-security layer,
encoded as tested primitives (stdlib only) so it can be trained against
offline.

Covers:
- Biometric template model: features, hashed templates, revocation
- Match scoring: thresholds, false-match/false-nonmatch rates
- Presentation-attack detection: liveness heuristics
- MFA risk scoring: channel and context signals
- Template revocation: re-issuing a fresh template from the same
  biometric
"""

from __future__ import annotations

import hashlib
import random
from dataclasses import dataclass, field

__all__ = [
    "BiometricError",
    "BiometricTemplate",
    "MatchVerdict",
    "match_biometric",
    "BiometricSystem",
    "PresentationAttackVerdict",
    "detect_presentation_attack",
    "MFASignal",
    "MFARisk",
    "score_mfa_risk",
]


class BiometricError(Exception):
    """Raised on invalid biometric-security inputs."""


def _template_hash(features: str, salt: str) -> str:
    return hashlib.sha256(f"{features}:{salt}".encode()).hexdigest()


@dataclass
class BiometricTemplate:
    """A protected biometric template (features + salted hash)."""

    subject: str
    kind: str  # fingerprint, face, iris, voice
    features: str
    salt: str = ""
    template_id: str = ""

    def __post_init__(self) -> None:
        if not self.salt:
            self.salt = hashlib.sha256(
                f"{self.subject}:{self.kind}:{random.random()}".encode()
            ).hexdigest()[:16]
        if not self.template_id:
            self.template_id = _template_hash(
                f"{self.subject}:{self.kind}", self.salt)[:16]

    @property
    def digest(self) -> str:
        return _template_hash(self.features, self.salt)

    def matches(self, probe_features: str,
                tolerance: float = 0.05) -> bool:
        """True if the probe features hash within tolerance of the
        template digest (Hamming-distance model over the hex)."""
        probe = _template_hash(probe_features, self.salt)
        distance = sum(
            a != b for a, b in zip(probe, self.digest)
        )
        threshold = tolerance * len(probe)
        return distance <= threshold


@dataclass
class MatchVerdict:
    """Result of a biometric match."""

    matched: bool
    score: float
    reason: str = ""


def match_biometric(template: BiometricTemplate,
                    probe_features: str,
                    threshold: float = 0.05) -> MatchVerdict:
    """Match a probe against a template."""
    probe = _template_hash(probe_features, template.salt)
    distance = sum(a != b for a, b in zip(probe, template.digest))
    max_distance = len(probe)
    score = 1.0 - distance / max_distance
    matched = distance <= threshold * max_distance
    reason = "threshold-exceeded" if not matched else "match"
    return MatchVerdict(matched, score, reason)


@dataclass
class BiometricSystem:
    """A biometric system with enrollment and matching."""

    templates: dict[str, BiometricTemplate] = field(default_factory=dict)

    def enroll(self, template: BiometricTemplate) -> None:
        self.templates[template.subject] = template

    def authenticate(self, subject: str,
                     probe_features: str) -> MatchVerdict:
        template = self.templates.get(subject)
        if template is None:
            return MatchVerdict(False, 0.0, "no-template")
        return match_biometric(template, probe_features)

    def revoke(self, subject: str) -> BiometricTemplate | None:
        """Revoke a template and re-issue a fresh one from the same
        features (revocable biometrics)."""
        template = self.templates.pop(subject, None)
        if template is None:
            return None
        return BiometricTemplate(
            subject=subject, kind=template.kind, features=template.features)


@dataclass
class PresentationAttackVerdict:
    """Result of a presentation-attack (liveness) check."""

    accepted: bool
    confidence: float
    signals: list[str] = field(default_factory=list)


def detect_presentation_attack(signals: dict[str, float]) -> PresentationAttackVerdict:
    """Detect presentation attacks from liveness signal scores.

    Each signal is 0..1 (higher = more likely a live presentation).
    The verdict is accepted when the mean liveness score is high.
    Signals: texture, motion, depth, challenge-response.
    """
    if not signals:
        raise BiometricError("no liveness signals provided")
    total = sum(signals.values())
    mean = total / len(signals)
    confidence = mean
    # Weak signals across the board indicate a replay/fake.
    weak = [name for name, value in signals.items() if value < 0.5]
    return PresentationAttackVerdict(
        mean >= 0.7, confidence, [f"weak:{w}" for w in weak])


@dataclass
class MFASignal:
    """A signal for MFA risk scoring."""

    channel: str = "app"          # app, sms, email, push, webauthn
    new_device: bool = False
    unusual_location: bool = False
    new_ip: bool = False
    step_up_required: bool = False


@dataclass
class MFARisk:
    """An MFA risk assessment."""

    risk_score: float
    risk_level: str
    recommendations: list[str] = field(default_factory=list)


def score_mfa_risk(signal: MFASignal) -> MFARisk:
    """Score the risk of an MFA authentication attempt.

    Channel trust: app/webauthn (push-based, device-bound) are
    strongest; sms/email are weaker (interception, SIM swap).
    Context signals add risk: new device, unusual location, new IP.
    """
    score = 0.0
    recommendations: list[str] = []
    channel_risk = {
        "webauthn": 0.0,
        "app": 0.1,
        "push": 0.1,
        "sms": 0.4,
        "email": 0.4,
    }
    score += channel_risk.get(signal.channel, 0.5)
    if signal.new_device:
        score += 0.3
        recommendations.append("step-up-challenge-new-device")
    if signal.unusual_location:
        score += 0.3
        recommendations.append("step-up-challenge-location")
    if signal.new_ip:
        score += 0.2
        recommendations.append("step-up-challenge-ip")
    if signal.channel in ("sms", "email"):
        recommendations.append("prefer-app-or-webauthn")
    score = min(score, 1.0)
    if score >= 0.7:
        level = "high"
    elif score >= 0.4:
        level = "medium"
    else:
        level = "low"
    return MFARisk(score, level, recommendations)
