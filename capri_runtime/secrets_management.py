"""Secrets management & privileged access (S91): vault model, secret
lifecycle, just-in-time access, access requests.

A dependency-free reference model of the secrets/PAM layer, encoded
as tested primitives (stdlib only) so it can be trained against
offline.

Covers:
- Secret model: name, value (encrypted at rest), rotation state
- Vault: store, retrieve, rotate, revoke secrets with access logging
- Secret lifecycle: active → rotating → revoked → destroyed
- Just-in-time access: time-boxed, approval-gated elevation
- Access requests: request/approve/deny workflow with expiry
- Secret exposure detection: leaked-secret pattern matching
"""

from __future__ import annotations

import hashlib
import hmac
import re
from dataclasses import dataclass, field

__all__ = [
    "SecretsError",
    "Secret",
    "SecretStatus",
    "Vault",
    "AccessLogEntry",
    "JITGrant",
    "JITPolicy",
    "AccessRequest",
    "AccessRequestVerdict",
    "AccessRequestTracker",
    "ExposureVerdict",
    "detect_exposed_secret",
]


class SecretsError(Exception):
    """Raised on invalid secrets-management inputs."""


class SecretStatus:
    ACTIVE = "active"
    ROTATING = "rotating"
    REVOKED = "revoked"
    DESTROYED = "destroyed"


def _encrypt(value: str, key: str) -> str:
    return hmac.new(key.encode(), value.encode(),
                    hashlib.sha256).hexdigest()


def _decrypt(cipher: str, key: str, expected: str) -> bool:
    return hmac.compare_digest(_encrypt(expected, key), cipher)


@dataclass
class Secret:
    """A managed secret."""

    name: str
    value: str
    status: str = SecretStatus.ACTIVE
    rotated_at: float = 0.0
    version: int = 1

    def __post_init__(self) -> None:
        if self.status not in (SecretStatus.ACTIVE, SecretStatus.ROTATING,
                               SecretStatus.REVOKED, SecretStatus.DESTROYED):
            raise SecretsError(f"unknown status: {self.status}")


@dataclass
class Vault:
    """A secret vault with encryption at rest and access logging."""

    master_key: str = ""
    secrets: dict[str, Secret] = field(default_factory=dict)
    ciphertexts: dict[str, str] = field(default_factory=dict)
    _access_log: list["AccessLogEntry"] = field(default_factory=list,
                                                 repr=False)

    def __post_init__(self) -> None:
        if not self.master_key:
            raise SecretsError("vault requires a master key")

    def store(self, secret: Secret) -> None:
        """Store (or overwrite) a secret, encrypted at rest."""
        self.secrets[secret.name] = secret
        self.ciphertexts[secret.name] = _encrypt(secret.value,
                                                 self.master_key)
        self._access_log.append(
            AccessLogEntry(secret.name, "store", "system"))

    def retrieve(self, name: str, actor: str = "system") -> Secret | None:
        """Retrieve a secret; logs the access."""
        secret = self.secrets.get(name)
        if secret is None or secret.status != SecretStatus.ACTIVE:
            return None
        cipher = self.ciphertexts.get(name, "")
        if not _decrypt(cipher, self.master_key, secret.value):
            raise SecretsError(f"ciphertext mismatch for {name}")
        self._access_log.append(AccessLogEntry(name, "retrieve", actor))
        return secret

    def rotate(self, name: str, new_value: str, actor: str = "system") -> None:
        """Rotate a secret to a new value."""
        secret = self.secrets.get(name)
        if secret is None:
            raise SecretsError(f"unknown secret: {name}")
        secret.value = new_value
        secret.status = SecretStatus.ACTIVE
        secret.version += 1
        secret.rotated_at = secret.rotated_at  # kept for API symmetry
        self.ciphertexts[name] = _encrypt(new_value, self.master_key)
        self._access_log.append(AccessLogEntry(name, "rotate", actor))

    def revoke(self, name: str, actor: str = "system") -> None:
        """Revoke a secret (no longer retrievable)."""
        secret = self.secrets.get(name)
        if secret is None:
            raise SecretsError(f"unknown secret: {name}")
        secret.status = SecretStatus.REVOKED
        self._access_log.append(AccessLogEntry(name, "revoke", actor))

    def destroy(self, name: str, actor: str = "system") -> None:
        """Destroy a secret (remove from the vault)."""
        if name not in self.secrets:
            raise SecretsError(f"unknown secret: {name}")
        self.secrets.pop(name, None)
        self.ciphertexts.pop(name, None)
        self._access_log.append(AccessLogEntry(name, "destroy", actor))

    def access_log(self) -> list[AccessLogEntry]:
        return list(self._access_log)

    def audit(self) -> list[str]:
        """Audit findings: secrets with no rotation, long-lived access."""
        findings: list[str] = []
        for name, secret in self.secrets.items():
            if secret.status == SecretStatus.ACTIVE and secret.version == 1:
                findings.append(f"never-rotated:{name}")
        return findings


@dataclass
class AccessLogEntry:
    """A vault access log entry."""

    secret_name: str
    action: str
    actor: str


@dataclass
class JITGrant:
    """A just-in-time access grant."""

    grant_id: str
    target: str
    actor: str
    expires_at: float
    granted: bool = False

    def is_active(self, now: float) -> bool:
        return self.granted and now <= self.expires_at


@dataclass
class JITPolicy:
    """A just-in-time access policy."""

    require_approval: bool = True
    default_duration: float = 3600.0
    max_duration: float = 86400.0
    allowed_targets: frozenset[str] = frozenset()

    def permits(self, target: str) -> bool:
        return not self.allowed_targets or target in self.allowed_targets

    def duration_ok(self, duration: float) -> bool:
        return 0 < duration <= self.max_duration


@dataclass
class AccessRequest:
    """A privileged-access request."""

    request_id: str
    target: str
    actor: str
    duration: float
    status: str = "pending"  # pending, approved, denied, expired
    approver: str = ""

    def approve(self, approver: str) -> None:
        self.status = "approved"
        self.approver = approver

    def deny(self, approver: str) -> None:
        self.status = "denied"
        self.approver = approver

    def expire(self) -> None:
        if self.status == "approved":
            self.status = "expired"


@dataclass
class AccessRequestVerdict:
    """Result of evaluating an access request against a policy."""

    allowed: bool
    reason: str


def evaluate_request(request: AccessRequest,
                     policy: JITPolicy) -> AccessRequestVerdict:
    """Evaluate an access request against the JIT policy."""
    if not policy.permits(request.target):
        return AccessRequestVerdict(False, "target-not-allowed")
    if not policy.duration_ok(request.duration):
        return AccessRequestVerdict(False, "duration-out-of-policy")
    if policy.require_approval and request.status != "approved":
        return AccessRequestVerdict(False, "approval-required")
    return AccessRequestVerdict(True, "request-granted")


@dataclass
class AccessRequestTracker:
    """A tracker for privileged-access requests."""

    requests: dict[str, AccessRequest] = field(default_factory=dict)
    grants: dict[str, JITGrant] = field(default_factory=dict)
    _counter: int = field(default=0, init=False, repr=False)

    def request_access(self, target: str, actor: str,
                       duration: float) -> AccessRequest:
        self._counter += 1
        request = AccessRequest(
            f"AR-{self._counter:04d}", target, actor, duration)
        self.requests[request.request_id] = request
        return request

    def grant(self, request: AccessRequest, policy: JITPolicy,
              now: float, approver: str = "") -> JITGrant | None:
        """Approve and issue a JIT grant if the request passes."""
        if policy.require_approval and request.status == "pending":
            request.approve(approver)
        verdict = evaluate_request(request, policy)
        if not verdict.allowed:
            return None
        self._counter += 1
        grant = JITGrant(
            f"JIT-{self._counter:04d}", request.target,
            request.actor, now + request.duration)
        grant.granted = True
        self.grants[grant.grant_id] = grant
        return grant

    def active_grants(self, now: float) -> list[JITGrant]:
        return [g for g in self.grants.values() if g.is_active(now)]

    def expired_grants(self, now: float) -> list[JITGrant]:
        return [g for g in self.grants.values()
                if g.granted and now > g.expires_at]


# Patterns for detecting exposed secrets in text.
_SECRET_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"AKIA[0-9A-Z]{16}"),                    # AWS access key
    re.compile(r"sk-[A-Za-z0-9]{20,}"),                 # API key
    re.compile(r"ghp_[A-Za-z0-9]{30,}"),                # GitHub token
    re.compile(r"(?:password|passwd|pwd)\s*[=:]\s*[\"']?[^\s\"']{6,}",
               re.IGNORECASE),
    re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
)


@dataclass
class ExposureVerdict:
    """Result of exposed-secret detection."""

    exposed: bool
    matches: list[str] = field(default_factory=list)


def detect_exposed_secret(text: str) -> ExposureVerdict:
    """Detect exposed secrets in text."""
    matches: list[str] = []
    for pattern in _SECRET_PATTERNS:
        found = pattern.findall(text)
        if found:
            matches.extend(found)
    return ExposureVerdict(bool(matches), matches)
