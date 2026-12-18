"""Cryptographic protocols (S43): TLS, key exchange, PKI, digital signatures.

A dependency-free reference model of the protocol layer, encoded as tested
primitives (stdlib only) so it can be trained against offline. Pure
computation — no sockets, no external crypto libraries.

Covers:
- TLS handshake state model (RFC 8446 phases)
- Diffie-Hellman key exchange (real modular exponentiation)
- Certificate chains (self-signed roots, expiry, issuer matching)
- Digital signature verification (HMAC-based model + RSA concept)
- Cipher-suite selection and negotiation
"""

from __future__ import annotations

import hashlib
import hmac
import secrets
from dataclasses import dataclass, field


class ProtocolError(ValueError):
    """Raised for invalid protocol configurations or inputs."""


# ---------------------------------------------------------------------------
# TLS handshake state model
# ---------------------------------------------------------------------------

TLS_HANDSHAKE_PHASES: tuple[str, ...] = (
    "CLIENT_HELLO",
    "SERVER_HELLO",
    "CERTIFICATE",
    "SERVER_KEY_EXCHANGE",
    "CLIENT_KEY_EXCHANGE",
    "CHANGE_CIPHER_SPEC",
    "FINISHED",
)

# Legal transitions between handshake phases (simplified RFC 8446 flow).
_TLS_TRANSITIONS: dict[str, frozenset[str]] = {
    "CLIENT_HELLO": frozenset({"SERVER_HELLO"}),
    "SERVER_HELLO": frozenset({"CERTIFICATE", "SERVER_KEY_EXCHANGE", "FINISHED"}),
    "CERTIFICATE": frozenset({"SERVER_KEY_EXCHANGE", "FINISHED"}),
    "SERVER_KEY_EXCHANGE": frozenset({"CLIENT_KEY_EXCHANGE"}),
    "CLIENT_KEY_EXCHANGE": frozenset({"CHANGE_CIPHER_SPEC"}),
    "CHANGE_CIPHER_SPEC": frozenset({"FINISHED"}),
    "FINISHED": frozenset(),
}


def tls_phase_transition(current: str, next_phase: str) -> bool:
    """True if ``current -> next_phase`` is a legal TLS handshake transition."""
    if current not in TLS_HANDSHAKE_PHASES:
        raise ProtocolError(f"unknown TLS phase: {current!r}")
    if next_phase not in TLS_HANDSHAKE_PHASES:
        raise ProtocolError(f"unknown TLS phase: {next_phase!r}")
    return next_phase in _TLS_TRANSITIONS[current]


def handshake_complete(phases: list[str]) -> bool:
    """True if the recorded phase sequence is a valid complete handshake."""
    if not phases or phases[-1] != "FINISHED":
        return False
    for i in range(len(phases) - 1):
        if not tls_phase_transition(phases[i], phases[i + 1]):
            return False
    return True


# ---------------------------------------------------------------------------
# Diffie-Hellman key exchange
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class DiffieHellman:
    """A Diffie-Hellman key-exchange participant over a prime modulus.

    Both parties publish ``public``; each computes the shared secret with
    the other's public value. An eavesdropper seeing both publics cannot
    derive the secret (the discrete-log problem).
    """

    modulus: int
    generator: int
    private_key: int

    @property
    def public(self) -> int:
        return pow(self.generator, self.private_key, self.modulus)

    def shared_secret(self, other_public: int) -> int:
        """The shared secret computed from the peer's public value."""
        return pow(other_public, self.private_key, self.modulus)


def make_diffie_hellman(modulus: int, generator: int) -> DiffieHellman:
    """Create a DH participant with a fresh random private key."""
    if modulus < 2:
        raise ProtocolError("modulus must be >= 2")
    if not 1 <= generator < modulus:
        raise ProtocolError("generator out of range")
    private = secrets.randbelow(modulus - 1) + 1  # never 0
    return DiffieHellman(modulus, generator, private)


def dh_shared_secret(a: DiffieHellman, b: DiffieHellman) -> int:
    """The shared secret both DH participants derive independently."""
    return a.shared_secret(b.public)


# ---------------------------------------------------------------------------
# Certificates and PKI
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Certificate:
    """A digital certificate: subject, issuer, validity window, public key.

    ``key_digest`` is the hash of the certificate's public key (identity of
    the key); ``signature`` is the issuer's HMAC tag over the certificate
    fields (a model of a real signature — real PKI uses RSA/ECDSA).
    """

    subject: str
    issuer: str
    not_before: float
    not_after: float
    public_key_digest: str
    signature: str = ""

    @property
    def is_self_signed(self) -> bool:
        return self.subject == self.issuer

    def is_valid_at(self, timestamp: float) -> bool:
        return self.not_before <= timestamp <= self.not_after


def sign_certificate(cert: Certificate, issuer_key: bytes) -> Certificate:
    """Sign a certificate with the issuer's key (HMAC model)."""
    message = f"{cert.subject}|{cert.issuer}|{cert.public_key_digest}".encode()
    signature = hmac.new(issuer_key, message, hashlib.sha256).hexdigest()
    return Certificate(
        subject=cert.subject,
        issuer=cert.issuer,
        not_before=cert.not_before,
        not_after=cert.not_after,
        public_key_digest=cert.public_key_digest,
        signature=signature,
    )


def verify_certificate(cert: Certificate, issuer_key: bytes) -> bool:
    """Verify a certificate's signature against the issuer's key."""
    message = f"{cert.subject}|{cert.issuer}|{cert.public_key_digest}".encode()
    expected = hmac.new(issuer_key, message, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, cert.signature)


@dataclass
class CertificateChain:
    """A certificate chain rooted in a trusted self-signed root.

    The chain is validated end-to-end: every certificate's signature must
    match its issuer's key, the chain must reach the trusted root, and all
    certificates must be within their validity windows.
    """

    root_key: bytes
    _chains: dict[str, list[Certificate]] = field(default_factory=dict)

    def add_chain(self, leaf_subject: str, chain: list[Certificate]) -> None:
        """Add a leaf-to-root certificate chain for a subject."""
        if not chain:
            raise ProtocolError("certificate chain must not be empty")
        self._chains[leaf_subject] = list(chain)

    def validate(self, leaf_subject: str, now: float) -> bool:
        """Validate a subject's chain: signatures, issuer links, validity, root trust."""
        chain = self._chains.get(leaf_subject)
        if chain is None:
            return False
        # Walk leaf -> root, verifying each link
        for index, cert in enumerate(chain):
            if not cert.is_valid_at(now):
                return False
            if index == len(chain) - 1:
                # root: must be self-signed and trusted
                if not cert.is_self_signed:
                    return False
                if not verify_certificate(cert, self.root_key):
                    return False
            else:
                issuer_cert = chain[index + 1]
                if issuer_cert.subject != cert.issuer:
                    return False
                # The issuer signs with its own key — model: issuer's public
                # key digest identifies the signing key; verify via HMAC with
                # the issuer's key (derived from the root key for the model).
                issuer_key = hashlib.sha256(
                    f"{issuer_cert.subject}:{self.root_key.hex()}".encode()
                ).digest()
                if not verify_certificate(cert, issuer_key):
                    return False
        return True


# ---------------------------------------------------------------------------
# Digital signatures (model)
# ---------------------------------------------------------------------------

def sign_message(message: bytes, key: bytes, algorithm: str = "sha256") -> str:
    """Sign a message with a key (HMAC model of a digital signature)."""
    return hmac.new(key, message, algorithm).hexdigest()


def verify_signature(message: bytes, signature_hex: str, key: bytes,
                     algorithm: str = "sha256") -> bool:
    """Constant-time verification of a message signature."""
    return hmac.compare_digest(sign_message(message, key, algorithm), signature_hex)


# ---------------------------------------------------------------------------
# Cipher suites
# ---------------------------------------------------------------------------

# TLS cipher-suite registry: name -> security classification.
CIPHER_SUITES: dict[str, str] = {
    "TLS_AES_256_GCM_SHA384": "secure",        # TLS 1.3
    "TLS_AES_128_GCM_SHA256": "secure",        # TLS 1.3
    "TLS_CHACHA20_POLY1305_SHA256": "secure",  # TLS 1.3
    "ECDHE-RSA-AES256-GCM-SHA384": "secure",  # TLS 1.2, PFS
    "ECDHE-ECDSA-AES128-GCM-SHA256": "secure",  # TLS 1.2, PFS
    "ECDHE-RSA-AES128-SHA": "legacy",         # TLS 1.2, CBC
    "RSA-AES256-SHA": "insecure",             # no PFS, CBC
    "RC4-SHA": "insecure",                   # broken cipher
    "NULL-SHA256": "insecure",                # no encryption
}


def cipher_suite_security(suite: str) -> str:
    """The security classification of a cipher suite."""
    try:
        return CIPHER_SUITES[suite]
    except KeyError:
        raise ProtocolError(f"unknown cipher suite: {suite!r}") from None


def negotiate_cipher_suite(client_suites: list[str], server_suites: list[str]) -> str:
    """Negotiate the strongest suite both sides offer (server preference).

    Secure suites win over legacy; legacy wins over insecure; unknown
    suites are skipped. Returns "" if nothing common is offered.
    """
    preference = {"secure": 0, "legacy": 1, "insecure": 2}
    server_by_security: dict[str, list[str]] = {}
    for suite in server_suites:
        security = CIPHER_SUITES.get(suite)
        if security is None:
            continue
        server_by_security.setdefault(security, []).append(suite)
    client_set = set(client_suites)
    best: str = ""
    best_rank = 99
    for security in ("secure", "legacy", "insecure"):
        for suite in server_by_security.get(security, []):
            if suite in client_set and preference[security] < best_rank:
                best, best_rank = suite, preference[security]
    return best
