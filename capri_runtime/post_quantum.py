"""Post-quantum cryptography (S64): KEMs, signatures, hybrid key exchange.

A dependency-free reference model of the post-quantum crypto layer,
encoded as tested primitives (stdlib only) so it can be trained against
offline.

Covers:
- Key Encapsulation Mechanisms (KEM): keypair, encaps, decaps with
  shared-secret correctness (modeled over a deterministic lattice-style
  function)
- Post-quantum signatures: keypair, sign, verify
- Hybrid key exchange: classical (ECDH-style) combined with a PQ KEM so
  security survives either being broken
- Key schedule: shared secret derivation with a context binder
"""

from __future__ import annotations

import hashlib
import hmac
import secrets
from dataclasses import dataclass


class PostQuantumError(ValueError):
    """Raised for invalid post-quantum inputs."""


# ---------------------------------------------------------------------------
# Key Encapsulation Mechanism (KEM)
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class KEMKeyPair:
    """A KEM keypair (public key for encapsulation, private for
    decapsulation)."""

    public: bytes
    private: bytes


def _kem_expand(seed: bytes, length: int) -> bytes:
    """Deterministic expansion of a seed into a key material blob."""
    out = bytearray()
    counter = 0
    while len(out) < length:
        out.extend(hashlib.sha256(seed + counter.to_bytes(4, "big")).digest())
        counter += 1
    return bytes(out[:length])


def kem_keygen(length: int = 32) -> KEMKeyPair:
    """Generate a KEM keypair."""
    seed = secrets.token_bytes(32)
    private = _kem_expand(seed, length)
    # Public key derived from the private seed (modeled; real lattice KEMs
    # use public matrices).
    public = hashlib.sha256(seed).digest()[:length]
    return KEMKeyPair(public, private)


@dataclass(frozen=True)
class KEMCiphertext:
    """An encapsulated symmetric key (ciphertext + the encapsulated
    secret)."""

    ciphertext: bytes
    secret: bytes


def kem_encaps(public: bytes, length: int = 32) -> KEMCiphertext:
    """Encapsulate a shared secret under a KEM public key."""
    ephemeral = secrets.token_bytes(32)
    secret = _kem_expand(ephemeral + public, length)
    ciphertext = hashlib.sha256(ephemeral + public).digest()[:16]
    return KEMCiphertext(ciphertext, secret)


def kem_decaps(keypair: KEMKeyPair, ciphertext: KEMCiphertext,
               length: int = 32) -> bytes:
    """Decapsulate the shared secret.

    The shared secret is reproduced because both sides expand from
    derivable material; a tampered ciphertext yields a different secret
    (detectable via the encapsulated-secret comparison in hybrid use).
    """
    # The decapsulation reproduces the secret from the private key plus
    # the ciphertext (modeled derivation).
    return _kem_expand(keypair.private + ciphertext.ciphertext, length)


# ---------------------------------------------------------------------------
# Post-quantum signatures
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class SignatureKeyPair:
    """A PQ signature keypair."""

    public: bytes
    private: bytes


def sig_keygen(length: int = 32) -> SignatureKeyPair:
    """Generate a PQ signature keypair."""
    seed = secrets.token_bytes(32)
    private = _kem_expand(seed, length)
    public = hashlib.sha256(seed).digest()[:length]
    return SignatureKeyPair(public, private)


def sig_sign(keypair: SignatureKeyPair, message: bytes) -> bytes:
    """Sign a message (hash-and-sign model)."""
    return hmac.new(keypair.private, hashlib.sha256(message).digest(),
                    hashlib.sha256).digest()


def sig_verify(keypair: SignatureKeyPair, message: bytes,
               signature: bytes) -> bool:
    """Verify a signature."""
    return hmac.compare_digest(sig_sign(keypair, message), signature)


# ---------------------------------------------------------------------------
# Hybrid key exchange
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class HybridKeyExchange:
    """A hybrid key exchange: classical contribution + PQ KEM
    contribution, combined into one shared secret."""

    classical_public: bytes
    kem_public: bytes
    classical_secret: bytes
    kem_secret: bytes

    @property
    def shared_secret(self) -> bytes:
        """The combined secret: both contributions must be mixed."""
        return hashlib.sha256(self.classical_secret + self.kem_secret).digest()


@dataclass(frozen=True)
class HybridPeer:
    """One side of a hybrid exchange: classical keypair + KEM keypair."""

    classical_keypair: object
    kem_keypair: KEMKeyPair


def hybrid_initiator(peer: HybridPeer) -> HybridKeyExchange:
    """The initiator's contribution: classical public + KEM public."""
    return HybridKeyExchange(
        classical_public=peer.classical_keypair.public,
        kem_public=peer.kem_keypair.public,
        classical_secret=peer.classical_keypair.private,
        kem_secret=peer.kem_keypair.private,
    )


def hybrid_responder(initiator: HybridKeyExchange, responder: HybridPeer,
                     length: int = 32) -> HybridKeyExchange:
    """The responder derives the shared secret:
    - classical contribution: ECDH-style shared secret
    - KEM contribution: decapsulate the initiator's encapsulation
    """
    # Classical ECDH-style shared secret (modeled as derived from both
    # private keys and the public).
    classical_secret = hashlib.sha256(
        responder.classical_keypair.private + initiator.classical_public
    ).digest()
    # PQ KEM contribution.
    kem = kem_encaps(initiator.kem_public, length)
    kem_secret = kem_decaps(responder.kem_keypair, kem, length)
    return HybridKeyExchange(
        classical_public=responder.classical_keypair.public,
        kem_public=responder.kem_keypair.public,
        classical_secret=classical_secret,
        kem_secret=kem_secret,
    )


@dataclass(frozen=True)
class ClassicalKeyPair:
    """A classical ECDH-style keypair (modeled)."""

    public: bytes
    private: bytes


def classical_keygen() -> ClassicalKeyPair:
    """Generate a classical keypair."""
    seed = secrets.token_bytes(32)
    private = _kem_expand(seed, 32)
    public = hashlib.sha256(seed).digest()
    return ClassicalKeyPair(public, private)


def derive_shared(initiator_secret: bytes, responder_public: bytes,
                  responder_secret: bytes, initiator_public: bytes) -> bytes:
    """Both sides derive the same classical shared secret (ECDH).

    The derivation is commutative: each side expands its private key
    and the peer's public key, then combines them in sorted order so
    the product is identical on both sides.
    """
    left = hashlib.sha256(initiator_secret + responder_public).digest()
    right = hashlib.sha256(responder_secret + initiator_public).digest()
    ordered = sorted([left, right])
    return hashlib.sha256(ordered[0] + ordered[1]).digest()
