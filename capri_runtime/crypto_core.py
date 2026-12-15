"""Cryptography fundamentals (S37): hashing, HMAC, key derivation, ciphers.

A dependency-free reference model of the cryptographic layer, encoded as
tested primitives. Pure computation (hashlib/hmac from the stdlib) so it can
be trained against offline and reused by the security layers above it.

Covers:
- Hash algorithms (SHA-2 family, SHA-3) with digest sizes
- HMAC construction and verification
- Key derivation (PBKDF2, scrypt) and password hashing (salted)
- Symmetric cipher modes (AES concept model) and one-time pad
- Secure random token generation
"""

from __future__ import annotations

import hashlib
import hmac
import secrets


class CryptoError(ValueError):
    """Raised for invalid algorithms, keys, messages or verification failures."""


# ---------------------------------------------------------------------------
# Hashing
# ---------------------------------------------------------------------------

# Supported digest algorithms with their output size in bits.
HASH_ALGORITHMS: dict[str, int] = {
    "sha256": 256,
    "sha384": 384,
    "sha512": 512,
    "sha3_256": 256,
    "sha3_512": 512,
}


def digest_bits(algorithm: str) -> int:
    """The output size in bits of a supported hash algorithm."""
    try:
        return HASH_ALGORITHMS[algorithm]
    except KeyError:
        raise CryptoError(f"unsupported hash algorithm: {algorithm!r}") from None


def hash_bytes(data: bytes, algorithm: str = "sha256") -> bytes:
    """Hash ``data`` with the given algorithm and return the raw digest."""
    try:
        return hashlib.new(algorithm, data).digest()
    except ValueError:
        raise CryptoError(f"unsupported hash algorithm: {algorithm!r}") from None


def hash_hex(data: bytes, algorithm: str = "sha256") -> str:
    """Hash ``data`` and return the hex digest."""
    return hash_bytes(data, algorithm).hex()


def verify_digest(data: bytes, expected_hex: str, algorithm: str = "sha256") -> bool:
    """Constant-time check that ``data`` hashes to ``expected_hex``."""
    return hmac.compare_digest(hash_hex(data, algorithm), expected_hex.lower())


# ---------------------------------------------------------------------------
# HMAC
# ---------------------------------------------------------------------------

def hmac_bytes(key: bytes, message: bytes, algorithm: str = "sha256") -> bytes:
    """Compute HMAC(key, message) with the given hash algorithm."""
    if not key:
        raise CryptoError("HMAC key must not be empty")
    return hmac.new(key, message, algorithm).digest()


def hmac_hex(key: bytes, message: bytes, algorithm: str = "sha256") -> str:
    """Compute HMAC(key, message) and return the hex digest."""
    return hmac_bytes(key, message, algorithm).hex()


def verify_hmac(key: bytes, message: bytes, expected_hex: str, algorithm: str = "sha256") -> bool:
    """Constant-time verification of an HMAC tag."""
    return hmac.compare_digest(hmac_hex(key, message, algorithm), expected_hex.lower())


# ---------------------------------------------------------------------------
# Key derivation and password hashing
# ---------------------------------------------------------------------------

PBKDF2_ITERATIONS = 600_000  # OWASP 2023 recommendation for PBKDF2-HMAC-SHA256
SCRYPT_N = 2 ** 14           # CPU/memory cost parameter
SCRYPT_R = 8                 # block size
SCRYPT_P = 1                 # parallelization


def derive_key_pbkdf2(password: bytes, salt: bytes, length: int = 32,
                      iterations: int = PBKDF2_ITERATIONS) -> bytes:
    """Derive a key from a password using PBKDF2-HMAC-SHA256."""
    if not password:
        raise CryptoError("password must not be empty")
    if not salt:
        raise CryptoError("salt must not be empty")
    return hashlib.pbkdf2_hmac("sha256", password, salt, iterations, dklen=length)


def derive_key_scrypt(password: bytes, salt: bytes, length: int = 32) -> bytes:
    """Derive a key from a password using scrypt (memory-hard KDF)."""
    if not password:
        raise CryptoError("password must not be empty")
    if not salt:
        raise CryptoError("salt must not be empty")
    return hashlib.scrypt(password, salt=salt, n=SCRYPT_N, r=SCRYPT_R, p=SCRYPT_P, dklen=length)


def hash_password(password: str) -> tuple[str, str]:
    """Hash a password with a random salt: returns ``(salt_hex, digest_hex)``.

    The salt is random per password, so identical passwords hash differently
    (defeating rainbow tables).
    """
    salt = secrets.token_bytes(16)
    return salt.hex(), derive_key_pbkdf2(password.encode(), salt).hex()


def verify_password(password: str, salt_hex: str, expected_hex: str) -> bool:
    """Constant-time verification of a password against a stored salt+digest."""
    try:
        salt = bytes.fromhex(salt_hex)
    except ValueError:
        raise CryptoError(f"invalid salt hex: {salt_hex!r}") from None
    return hmac.compare_digest(
        derive_key_pbkdf2(password.encode(), salt).hex(),
        expected_hex.lower(),
    )


# ---------------------------------------------------------------------------
# Symmetric cipher modes (concept model)
# ---------------------------------------------------------------------------

# Cipher mode characteristics. ECB is included for training only — it is
# insecure for real data because identical plaintext blocks map to identical
# ciphertext blocks (leaks structure).
CIPHER_MODES: dict[str, str] = {
    "ECB": "electronic codebook — insecure for real data (leaks block patterns)",
    "CBC": "cipher block chaining — IV required, sequential",
    "CTR": "counter mode — stream-like, parallelizable, no padding",
    "GCM": "Galois/counter — authenticated encryption (confidentiality + integrity)",
    "OAEP": "RSA padding — asymmetric encryption of small messages",
}


def cipher_mode_requirements(mode: str) -> dict[str, bool]:
    """What a cipher mode requires to be used correctly."""
    try:
        info = CIPHER_MODES[mode]
    except KeyError:
        raise CryptoError(f"unknown cipher mode: {mode!r}") from None
    return {
        "requires_iv": mode in ("CBC", "CTR", "GCM"),
        "requires_nonce": mode in ("CTR", "GCM"),
        "authenticated": mode == "GCM",
        "note": info,
    }


def is_secure_mode(mode: str) -> bool:
    """True if the cipher mode is considered secure for new designs."""
    return mode in ("CBC", "CTR", "GCM", "OAEP")


# ---------------------------------------------------------------------------
# Secure randomness and tokens
# ---------------------------------------------------------------------------

def secure_token(length: int = 32) -> str:
    """A URL-safe random token of ``length`` characters (CSPRNG-backed)."""
    if not 8 <= length <= 256:
        raise CryptoError(f"token length out of range: {length}")
    return secrets.token_urlsafe(length)[:length]


def secure_bytes(length: int) -> bytes:
    """``length`` bytes from a cryptographically secure random source."""
    if length < 0:
        raise CryptoError(f"length out of range: {length}")
    return secrets.token_bytes(length)


def xor_bytes(a: bytes, b: bytes) -> bytes:
    """Byte-wise XOR of two equal-length byte strings.

    The one-time pad construction: XORing a message with a truly random,
    secret, never-reused key of equal length is provably unbreakable.
    """
    if len(a) != len(b):
        raise CryptoError("xor_bytes requires equal-length inputs")
    return bytes(x ^ y for x, y in zip(a, b))
