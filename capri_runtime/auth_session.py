"""Authentication and session security (S42).

A dependency-free reference model of the identity layer, encoded as tested
primitives (stdlib hmac/hashlib/secrets/time only) so it can be trained
against offline and reused by the security layers around it.

Covers:
- Password policy evaluation (length, complexity, breach-word checks)
- Brute-force protection (per-account failure tracking, lockout, backoff)
- Session lifecycle (issue, validate, revoke, TTL expiry, session limits,
  regeneration to prevent session fixation)
- TOTP (time-based one-time passwords, RFC 6238) with verification window
- The full login flow composing password + brute-force + TOTP + session
"""

from __future__ import annotations

import hmac
import hashlib
import secrets
import time
from dataclasses import dataclass, field

from .crypto_core import (
    hash_password,
    verify_password,
)


class AuthSecurityError(ValueError):
    """Raised for invalid authentication/session configurations or inputs."""


# ---------------------------------------------------------------------------
# Password policy
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class PasswordPolicy:
    """A password policy: minimum length and complexity requirements."""

    min_length: int = 12
    require_upper: bool = True
    require_lower: bool = True
    require_digit: bool = True
    require_symbol: bool = True
    breach_words: frozenset[str] = frozenset()


@dataclass
class PasswordReport:
    """Result of evaluating a password against a policy."""

    passed: bool
    failures: list[str] = field(default_factory=list)
    score: int = 0  # 0..100, higher is stronger


def evaluate_password(password: str, policy: PasswordPolicy) -> PasswordReport:
    """Evaluate a password against a policy, listing every failure."""
    failures: list[str] = []
    if len(password) < policy.min_length:
        failures.append(f"length < {policy.min_length}")
    if policy.require_upper and not any(c.isupper() for c in password):
        failures.append("missing uppercase")
    if policy.require_lower and not any(c.islower() for c in password):
        failures.append("missing lowercase")
    if policy.require_digit and not any(c.isdigit() for c in password):
        failures.append("missing digit")
    if policy.require_symbol and not any(not c.isalnum() for c in password):
        failures.append("missing symbol")
    lowered = password.lower()
    for word in policy.breach_words:
        if word and word.lower() in lowered:
            failures.append(f"contains breach word {word!r}")
    # Score: length contribution (up to 50) + variety contribution (up to 50)
    score = min(len(password) * 3, 50)
    variety = sum([
        any(c.isupper() for c in password),
        any(c.islower() for c in password),
        any(c.isdigit() for c in password),
        any(not c.isalnum() for c in password),
    ])
    score += variety * 12
    return PasswordReport(passed=not failures, failures=failures, score=score)


# ---------------------------------------------------------------------------
# Brute-force protection
# ---------------------------------------------------------------------------

@dataclass
class BruteForceGuard:
    """Tracks failed login attempts per account and locks out attackers.

    After ``max_attempts`` failures within ``window_seconds``, the account
    is locked for ``lockout_seconds``. This is the classic defense against
    password guessing (LL-14 principle 2: fail closed).
    """

    max_attempts: int = 5
    window_seconds: float = 300.0
    lockout_seconds: float = 900.0
    _failures: dict[str, list[float]] = field(default_factory=dict)
    _locked_until: dict[str, float] = field(default_factory=dict)

    def is_locked(self, username: str, now: float | None = None) -> bool:
        """True if the account is currently locked out."""
        until = self._locked_until.get(username, 0.0)
        if now is None:
            now = time.time()
        return now < until

    def record_failure(self, username: str, now: float | None = None) -> None:
        """Record a failed attempt and lock the account if the threshold is hit."""
        if now is None:
            now = time.time()
        window_start = now - self.window_seconds
        recent = [t for t in self._failures.get(username, []) if t >= window_start]
        recent.append(now)
        self._failures[username] = recent
        if len(recent) >= self.max_attempts:
            self._locked_until[username] = now + self.lockout_seconds

    def record_success(self, username: str) -> None:
        """Clear failure history on a successful login."""
        self._failures.pop(username, None)
        self._locked_until.pop(username, None)

    def remaining_attempts(self, username: str, now: float | None = None) -> int:
        """Attempts left before lockout (0 when locked)."""
        if now is None:
            now = time.time()
        if self.is_locked(username, now):
            return 0
        window_start = now - self.window_seconds
        recent = [t for t in self._failures.get(username, []) if t >= window_start]
        return max(0, self.max_attempts - len(recent))


# ---------------------------------------------------------------------------
# Sessions
# ---------------------------------------------------------------------------

@dataclass
class SessionToken:
    """An opaque session token with metadata."""

    token: str
    username: str
    created_at: float
    expires_at: float
    scope: str = "default"


@dataclass
class SessionManager:
    """Issues, validates and revokes session tokens.

    - Tokens are CSPRNG-generated (unpredictable).
    - A session is regenerated on every login (defeats session fixation).
    - Sessions expire after ``ttl_seconds``.
    - At most ``max_sessions`` per user (least privilege).
    """

    ttl_seconds: float = 3600.0
    max_sessions: int = 5
    _sessions: dict[str, SessionToken] = field(default_factory=dict)

    def create_session(self, username: str, now: float | None = None) -> SessionToken:
        """Issue a new session, evicting the oldest if over the limit."""
        if now is None:
            now = time.time()
        token = SessionToken(
            token=secrets.token_urlsafe(32),
            username=username,
            created_at=now,
            expires_at=now + self.ttl_seconds,
        )
        # Enforce per-user session limit (evict oldest first)
        user_sessions = [s for s in self._sessions.values() if s.username == username]
        if len(user_sessions) >= self.max_sessions:
            oldest = min(user_sessions, key=lambda s: s.created_at)
            self._sessions.pop(oldest.token, None)
        self._sessions[token.token] = token
        return token

    def regenerate(self, old_token: str, now: float | None = None) -> SessionToken:
        """Issue a fresh token for an existing session (anti-fixation).

        The old token is invalidated; the new one carries the same username.
        """
        session = self._sessions.pop(old_token, None)
        if session is None:
            raise AuthSecurityError("unknown session token")
        return self.create_session(session.username, now=now or session.created_at)

    def validate(self, token: str, now: float | None = None) -> bool:
        """True if the token exists, is not revoked, and has not expired."""
        session = self._sessions.get(token)
        if session is None:
            return False
        if now is None:
            now = time.time()
        return now <= session.expires_at

    def revoke(self, token: str) -> bool:
        """Revoke a session. Returns True if a session was actually revoked."""
        return self._sessions.pop(token, None) is not None

    def active_sessions(self, username: str, now: float | None = None) -> list[SessionToken]:
        """All live sessions for a user (not expired, not revoked)."""
        if now is None:
            now = time.time()
        return [s for s in self._sessions.values() if s.username == username and now <= s.expires_at]


# ---------------------------------------------------------------------------
# TOTP (RFC 6238)
# ---------------------------------------------------------------------------

TOTP_STEP_SECONDS = 30
TOTP_DIGITS = 6


def totp_code(secret: bytes, timestamp: float, step: int = TOTP_STEP_SECONDS,
              digits: int = TOTP_DIGITS) -> str:
    """Generate a TOTP code for a secret at a given timestamp (RFC 6238).

    Uses HMAC-SHA1 over the time counter, then dynamic truncation.
    """
    if not secret:
        raise AuthSecurityError("TOTP secret must not be empty")
    counter = int(timestamp // step)
    message = counter.to_bytes(8, "big")
    digest = hmac.new(secret, message, hashlib.sha1).digest()
    offset = digest[-1] & 0x0F
    binary = (
        (digest[offset] & 0x7F) << 24
        | (digest[offset + 1] & 0xFF) << 16
        | (digest[offset + 2] & 0xFF) << 8
        | (digest[offset + 3] & 0xFF)
    )
    return str(binary % (10 ** digits)).zfill(digits)


def verify_totp(secret: bytes, code: str, timestamp: float | None = None,
                window: int = 1, step: int = TOTP_STEP_SECONDS) -> bool:
    """Verify a TOTP code, allowing ``window`` steps of clock skew."""
    if timestamp is None:
        timestamp = time.time()
    for drift in range(-window, window + 1):
        candidate = totp_code(secret, timestamp + drift * step, step=step)
        if hmac.compare_digest(candidate, code):
            return True
    return False


# ---------------------------------------------------------------------------
# Login flow
# ---------------------------------------------------------------------------

@dataclass
class AuthDecision:
    """Outcome of a login attempt."""

    allowed: bool
    reason: str
    session: SessionToken | None = None


@dataclass
class CredentialStore:
    """A minimal credential store: username -> (salt_hex, digest_hex).

    Passwords are stored as PBKDF2 hashes (S37); plaintext never persists.
    """

    _store: dict[str, tuple[str, str]] = field(default_factory=dict)

    def register(self, username: str, password: str) -> None:
        """Hash and store a password for a user."""
        salt_hex, digest_hex = hash_password(password)
        self._store[username] = (salt_hex, digest_hex)

    def authenticate(self, username: str, password: str) -> bool:
        """Verify a password against the stored hash (constant-time)."""
        entry = self._store.get(username)
        if entry is None:
            return False
        salt_hex, digest_hex = entry
        return verify_password(password, salt_hex, digest_hex)


def login(store: CredentialStore, guard: BruteForceGuard, sessions: SessionManager,
          username: str, password: str, totp_secret: bytes | None = None,
          submitted_totp: str | None = None,
          now: float | None = None) -> AuthDecision:
    """The full login flow: lockout check -> password -> TOTP -> session.

    Order matters: the lockout check comes first (fail closed before doing
    any expensive work), then the password, then the second factor, then the
    session is issued. The submitted TOTP code is compared with the code
    derived from the current time (constant-time).
    """
    if now is None:
        now = time.time()
    if guard.is_locked(username, now):
        return AuthDecision(False, "account locked out")
    if not store.authenticate(username, password):
        guard.record_failure(username, now)
        return AuthDecision(False, "invalid credentials")
    if totp_secret is not None:
        if not submitted_totp or not verify_totp(totp_secret, submitted_totp, now):
            guard.record_failure(username, now)
            return AuthDecision(False, "invalid TOTP")
    guard.record_success(username)
    session = sessions.create_session(username, now)
    return AuthDecision(True, "authenticated", session=session)
