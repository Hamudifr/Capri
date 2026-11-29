"""API security (S58): authentication, authorization, signing, limits.

A dependency-free reference model of the API-security layer, encoded as
tested primitives (stdlib only) so it can be trained against offline.

Covers:
- API key authentication with rotation and scope checks
- OAuth2-style client-credentials token issuance with scopes and expiry
- Request signing: HMAC signature over a canonical request (integrity +
  replay prevention via timestamp/nonce window)
- Rate limiting: token-bucket style admission control
- Mass-assignment defense: field allow-listing for request bodies
"""

from __future__ import annotations

import hashlib
import hmac
from dataclasses import dataclass, field

from .crypto_core import secure_token


class APISecurityError(ValueError):
    """Raised for invalid API-security inputs."""


# ---------------------------------------------------------------------------
# API keys
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class APIKey:
    """An API key with owner, scopes, and rotation metadata."""

    key_id: str
    owner: str
    scopes: frozenset[str]
    active: bool = True


@dataclass
class APIKeyStore:
    """A registry of API keys with revocation."""

    keys: dict[str, APIKey] = field(default_factory=dict)

    def register(self, key: APIKey) -> None:
        self.keys[key.key_id] = key

    def authenticate(self, key_id: str, scope: str) -> str:
        """Authenticate a key and check scope: returns the owner, or
        raises for invalid/inactive keys and missing scopes."""
        key = self.keys.get(key_id)
        if key is None:
            raise APISecurityError("unknown API key")
        if not key.active:
            raise APISecurityError("API key revoked")
        if scope not in key.scopes:
            raise APISecurityError(f"key lacks scope: {scope}")
        return key.owner

    def revoke(self, key_id: str) -> None:
        key = self.keys.get(key_id)
        if key is None:
            raise APISecurityError("unknown API key")
        self.keys[key_id] = APIKey(
            key.key_id, key.owner, key.scopes, active=False,
        )


# ---------------------------------------------------------------------------
# OAuth2-style client-credentials tokens
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Token:
    """A scoped bearer token with an expiry."""

    token: str
    scopes: frozenset[str]
    issued_at: float
    expires_in: float

    def is_expired(self, now: float) -> bool:
        return now >= self.issued_at + self.expires_in


@dataclass
class TokenAuthority:
    """Issues and validates scoped tokens."""

    clients: dict[str, frozenset[str]] = field(default_factory=dict)
    tokens: dict[str, Token] = field(default_factory=dict)

    def register_client(self, client_id: str, scopes: frozenset[str]) -> None:
        self.clients[client_id] = scopes

    def issue(self, client_id: str, now: float, expires_in: float = 3600.0) -> Token:
        """Issue a token for a client (client-credentials flow)."""
        if client_id not in self.clients:
            raise APISecurityError("unknown client")
        token = Token(secure_token(32), self.clients[client_id], now, expires_in)
        self.tokens[token.token] = token
        return token

    def validate(self, token_value: str, now: float, scope: str) -> bool:
        """Validate a token: present, unexpired, and scoped for the
        requested scope."""
        token = self.tokens.get(token_value)
        if token is None:
            return False
        if token.is_expired(now):
            return False
        return scope in token.scopes


# ---------------------------------------------------------------------------
# Request signing (HMAC over canonical request)
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class SignedRequest:
    """A signed API request: canonical form, timestamp, nonce, signature."""

    method: str
    path: str
    body: str
    timestamp: float
    nonce: str
    signature: str


def canonical_request(method: str, path: str, body: str) -> str:
    """Build the canonical string that is signed (method + path + hash
    of body)."""
    body_hash = hashlib.sha256(body.encode()).hexdigest()
    return f"{method.upper()}\n{path}\n{body_hash}"


def sign_request(method: str, path: str, body: str, secret: str,
                 now: float, nonce: str) -> SignedRequest:
    """Sign a request with HMAC-SHA256 over the canonical form."""
    canon = canonical_request(method, path, body)
    signature = hmac.new(secret.encode(), canon.encode(), hashlib.sha256).hexdigest()
    return SignedRequest(method.upper(), path, body, now, nonce, signature)


@dataclass
class RequestVerifier:
    """Verifies signed requests with a replay-prevention window."""

    secret: str
    window: float = 300.0
    _seen_nonces: set[str] = field(default_factory=set)

    def verify(self, request: SignedRequest, now: float) -> bool:
        """True if the signature is valid, the timestamp is within the
        window, and the nonce is fresh (replay prevention)."""
        if abs(now - request.timestamp) > self.window:
            return False
        if request.nonce in self._seen_nonces:
            return False  # replayed nonce
        canon = canonical_request(request.method, request.path, request.body)
        expected = hmac.new(
            self.secret.encode(), canon.encode(), hashlib.sha256
        ).hexdigest()
        if not hmac.compare_digest(expected, request.signature):
            return False
        self._seen_nonces.add(request.nonce)
        return True


# ---------------------------------------------------------------------------
# Rate limiting
# ---------------------------------------------------------------------------

@dataclass
class RateLimiter:
    """Token-bucket rate limiter for API admission control."""

    capacity: float = 10.0       # burst capacity
    refill_rate: float = 1.0     # tokens per second
    buckets: dict[str, float] = field(default_factory=dict)

    def allow(self, client: str, now: float) -> bool:
        """True if a request from ``client`` is admitted at ``now``."""
        tokens = self.buckets.get(client, self.capacity)
        if tokens < 1.0:
            return False
        self.buckets[client] = tokens - 1.0
        return True

    def refill(self, client: str, now: float, last_refill: float) -> None:
        """Refill the bucket by elapsed time (call before ``allow`` for
        time-based admission)."""
        elapsed = max(0.0, now - last_refill)
        self.buckets[client] = min(
            self.capacity, self.buckets.get(client, self.capacity) + elapsed * self.refill_rate
        )


# ---------------------------------------------------------------------------
# Mass-assignment defense
# ---------------------------------------------------------------------------

def sanitize_body(allowed_fields: frozenset[str],
                  body: dict[str, object]) -> dict[str, object]:
    """Strip any fields not in the allow-list (mass-assignment defense).

    Unknown fields are dropped so attackers cannot set privileged
    properties (``is_admin``, ``role``) via request bodies.
    """
    if not isinstance(body, dict):
        raise APISecurityError("request body must be a dict")
    return {k: v for k, v in body.items() if k in allowed_fields}
