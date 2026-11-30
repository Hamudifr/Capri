"""Credential security (S119): password strength, offline-cracking
resistance, credential-stuffing detection, and credential-policy
enforcement.

A dependency-free reference model of the credential layer, encoded as
tested primitives (stdlib only) so it can be trained against offline.

Covers:
- Password strength estimation: entropy-based scoring with
  composition rules
- Hash policy: salted hashes, iteration counts, hash-algorithm
  strength
- Offline-cracking resistance: time-to-crack estimation from hash
  policy and strength
- Credential stuffing: detection of reused passwords across
  breach corpora and failed-login patterns
- Credential policy: enforcement of strength, rotation, and
  breach checks
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field

__all__ = [
    "CredentialSecurityError",
    "StrengthAssessment",
    "estimate_strength",
    "HashPolicy",
    "HashStrength",
    "evaluate_hash_policy",
    "CrackTimeEstimate",
    "estimate_crack_time",
    "CredentialStuffingVerdict",
    "detect_credential_stuffing",
    "CredentialPolicy",
    "CredentialVerdict",
    "enforce_credential_policy",
]


class CredentialSecurityError(Exception):
    """Raised on invalid credential-security inputs."""


_LOWER = re.compile(r"[a-z]")
_UPPER = re.compile(r"[A-Z]")
_DIGIT = re.compile(r"[0-9]")
_SYMBOL = re.compile(r"[^A-Za-z0-9]")


@dataclass
class StrengthAssessment:
    """A password-strength assessment."""

    score: float
    level: str
    entropy_bits: float
    factors: list[str] = field(default_factory=list)


def estimate_strength(password: str) -> StrengthAssessment:
    """Estimate a password's strength from composition and entropy."""
    if not password:
        return StrengthAssessment(0.0, "critical", 0.0, ["empty"])
    pool = 0
    if _LOWER.search(password):
        pool += 26
    if _UPPER.search(password):
        pool += 26
    if _DIGIT.search(password):
        pool += 10
    if _SYMBOL.search(password):
        pool += 32
    pool = max(pool, 1)
    entropy = len(password) * math.log2(pool)
    score = min(entropy / 1.3, 100.0)
    factors: list[str] = []
    if len(password) < 8:
        score -= 25.0
        factors.append("too-short")
    if entropy < 28:
        score -= 20.0
        factors.append("low-entropy")
    if not (_LOWER.search(password) and _UPPER.search(password)
            and _DIGIT.search(password)):
        score -= 10.0
        factors.append("weak-composition")
    score = max(0.0, min(score, 100.0))
    if score >= 80:
        level = "strong"
    elif score >= 50:
        level = "reasonable"
    elif score >= 25:
        level = "weak"
    else:
        level = "critical"
    return StrengthAssessment(score, level, entropy, factors)


@dataclass
class HashPolicy:
    """A password-hash policy."""

    algorithm: str = "argon2"      # argon2, bcrypt, scrypt, pbkdf2
    salt_length: int = 16
    iterations: int = 100_000

    def __post_init__(self) -> None:
        if self.algorithm not in ("argon2", "bcrypt", "scrypt", "pbkdf2"):
            raise CredentialSecurityError(
                f"unknown algorithm: {self.algorithm}")
        if self.iterations < 1_000:
            raise CredentialSecurityError("iterations too low")


@dataclass
class HashStrength:
    """An evaluation of a hash policy's strength."""

    score: float
    level: str
    notes: list[str] = field(default_factory=list)


def evaluate_hash_policy(policy: HashPolicy) -> HashStrength:
    """Evaluate a hash policy's strength."""
    notes: list[str] = []
    score = 30.0
    if policy.algorithm == "argon2":
        score += 40.0
    elif policy.algorithm == "scrypt":
        score += 30.0
    elif policy.algorithm == "bcrypt":
        score += 25.0
    else:
        score += 15.0
        notes.append("pbkdf2-weaker-than-memory-hard")
    if policy.salt_length >= 16:
        score += 20.0
    else:
        notes.append("short-salt")
    if policy.iterations >= 100_000:
        score += 10.0
    else:
        notes.append("low-iteration-count")
    score = min(score, 100.0)
    if score >= 80:
        level = "strong"
    elif score >= 50:
        level = "reasonable"
    else:
        level = "weak"
    return HashStrength(score, level, notes)


@dataclass
class CrackTimeEstimate:
    """An offline-crack time estimate."""

    seconds: float
    policy_score: float

    def __str__(self) -> str:
        if self.seconds >= 315360000:
            return f"{self.seconds / 315360000:.1f} years"
        if self.seconds >= 86400:
            return f"{self.seconds / 86400:.1f} days"
        return f"{self.seconds:.0f} seconds"


def estimate_crack_time(password: str, policy: HashPolicy
                        ) -> CrackTimeEstimate:
    """Estimate offline-crack time from strength and hash policy."""
    strength = estimate_strength(password)
    hash_strength = evaluate_hash_policy(policy)
    # Base guesses per second scaled by policy iterations.
    base_guesses = 1_000_000.0 * (policy.iterations / 100_000.0)
    if policy.algorithm in ("argon2", "scrypt"):
        base_guesses *= 0.01        # memory-hard slows GPUs
    space = 2.0 ** strength.entropy_bits if strength.entropy_bits > 0 \
        else 1.0
    seconds = space / base_guesses / 2.0
    seconds = max(seconds, 0.0)
    return CrackTimeEstimate(seconds, hash_strength.score)


@dataclass
class CredentialStuffingVerdict:
    """Result of credential-stuffing detection."""

    stuffing_detected: bool
    reason: str


def detect_credential_stuffing(password: str,
                               breach_corpus: frozenset[str],
                               failed_attempts: int = 0) -> CredentialStuffingVerdict:
    """Detect credential-stuffing indicators: breached passwords and
    burst failed attempts."""
    if password in breach_corpus:
        return CredentialStuffingVerdict(
            True, "password-in-breach-corpus")
    if failed_attempts >= 10:
        return CredentialStuffingVerdict(
            True, "burst-failed-attempts")
    return CredentialStuffingVerdict(False, "no-stuffing-indicators")


@dataclass
class CredentialPolicy:
    """A credential policy."""

    min_strength: float = 50.0
    min_length: int = 8
    require_hash_policy: bool = True
    block_breached: bool = True
    rotation_days: int = 0


@dataclass
class CredentialVerdict:
    """Result of credential-policy enforcement."""

    accepted: bool
    reasons: list[str] = field(default_factory=list)


def enforce_credential_policy(password: str, policy: CredentialPolicy,
                              hash_policy: HashPolicy | None = None,
                              breach_corpus: frozenset[str] = frozenset()
                              ) -> CredentialVerdict:
    """Enforce a credential policy against a password."""
    reasons: list[str] = []
    strength = estimate_strength(password)
    if len(password) < policy.min_length:
        reasons.append("below-min-length")
    if strength.score < policy.min_strength:
        reasons.append("below-min-strength")
    if policy.require_hash_policy and hash_policy is not None:
        hash_strength = evaluate_hash_policy(hash_policy)
        if hash_strength.score < 50.0:
            reasons.append("weak-hash-policy")
    if policy.block_breached and password in breach_corpus:
        reasons.append("password-in-breach")
    return CredentialVerdict(not reasons, reasons)
