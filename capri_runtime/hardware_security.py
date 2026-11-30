"""Hardware & firmware security (S74): secure boot, TPM, firmware
verification.

A dependency-free reference model of the hardware-security layer,
encoded as tested primitives (stdlib only) so it can be trained against
offline.

Covers:
- Secure boot chain: signed stages, each verifying the next
- TPM-style platform state: PCRs (Platform Configuration Registers),
  measured boot, and attestation quotes
- Firmware verification: image signatures, version rollback protection
- Trusted path: hardware-backed key storage model
"""

from __future__ import annotations

import hashlib
import hmac
from dataclasses import dataclass, field


class HardwareSecurityError(ValueError):
    """Raised for invalid hardware-security inputs."""


# ---------------------------------------------------------------------------
# Secure boot
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class BootStage:
    """One stage of the boot chain with its image digest."""

    name: str
    digest: str
    signature: str  # HMAC signature of (name, digest)


@dataclass
class SecureBootChain:
    """The verified boot chain. Each stage must be signed by the key of
    the previous stage (root of trust at stage 0)."""

    stages: list[BootStage] = field(default_factory=list)

    def add_stage(self, name: str, digest: str, signature: str) -> None:
        self.stages.append(BootStage(name, digest, signature))

    def verify(self, keys: dict[str, str]) -> list[str]:
        """Verify the chain: each stage's signature must match the key
        of the previous stage (root key for the first stage).

        Returns the list of failed stage names (empty = chain verified).
        """
        failed: list[str] = []
        previous_key = keys.get("root")
        for stage in self.stages:
            if previous_key is None:
                failed.append(stage.name)
                break
            expected = hmac.new(
                previous_key.encode(),
                f"{stage.name}:{stage.digest}".encode(),
                hashlib.sha256,
            ).hexdigest()
            if not hmac.compare_digest(expected, stage.signature):
                failed.append(stage.name)
                break
            # The next stage is signed by this stage's key.
            previous_key = keys.get(stage.name)
        return failed

    @property
    def verified(self) -> bool:
        """Verify with no keys: only meaningful with a real key set;
        this reports whether the chain is structurally complete."""
        return len(self.stages) > 0 and all(s.digest and s.signature for s in self.stages)


# ---------------------------------------------------------------------------
# TPM: PCRs, measurement, attestation
# ---------------------------------------------------------------------------

@dataclass
class TPMState:
    """A TPM-like platform with PCR banks and a key store."""

    pcr: dict[str, str] = field(default_factory=dict)  # PCR index -> digest
    keys: dict[str, bytes] = field(default_factory=dict)

    def extend_pcr(self, index: str, data: bytes) -> str:
        """Extend a PCR: PCR[i] = hash(PCR[i] || data).

        The PCR starts empty, so the first extension hashes the data
        alone.
        """
        current = self.pcr.get(index, "")
        self.pcr[index] = hashlib.sha256(
            (bytes.fromhex(current) if current else b"") + data
        ).hexdigest()
        return self.pcr[index]

    def add_key(self, name: str, material: bytes) -> None:
        """Store a hardware-protected key."""
        self.keys[name] = material

    def sign_with_key(self, key_name: str, payload: bytes) -> str:
        """Sign a payload with a stored key."""
        if key_name not in self.keys:
            raise HardwareSecurityError(f"unknown key: {key_name!r}")
        return hmac.new(self.keys[key_name], payload, hashlib.sha256).hexdigest()


@dataclass(frozen=True)
class AttestationQuote:
    """An attestation quote: the measured PCRs + a signature."""

    pcr_snapshot: dict[str, str]
    nonce: str
    signature: str


def make_quote(tpm: TPMState, nonce: str) -> AttestationQuote:
    """Create an attestation quote over the current PCR values."""
    payload = f"{nonce}:{sorted(tpm.pcr.items())}".encode()
    signature = tpm.sign_with_key("attestation_key", payload)
    return AttestationQuote(dict(tpm.pcr), nonce, signature)


def verify_quote(tpm: TPMState, quote: AttestationQuote,
                 expected_nonce: str) -> bool:
    """Verify an attestation quote: signature valid, PCR snapshot
    matches current state, and the nonce matches."""
    payload = f"{expected_nonce}:{sorted(quote.pcr_snapshot.items())}".encode()
    expected = tpm.sign_with_key("attestation_key", payload)
    if not hmac.compare_digest(expected, quote.signature):
        return False
    return quote.pcr_snapshot == tpm.pcr


# ---------------------------------------------------------------------------
# Firmware verification
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class FirmwareImage:
    """A firmware image with version, content digest, and signature."""

    name: str
    version: str
    digest: str       # content digest (SHA-256 of the image)
    signature: str    # HMAC signature over (name, version, digest)


@dataclass
class FirmwareStore:
    """A firmware store with version rollback protection."""

    minimum_version: str = "0.0.0"
    _versions: list[str] = field(default_factory=list)

    def add_image(self, image: FirmwareImage, secret: str) -> bool:
        """Register a firmware image: signature-checked and rollback-
        protected (version must not be older than the minimum)."""
        if _version_lt(image.version, self.minimum_version):
            return False  # rollback attempt
        expected = hmac.new(
            secret.encode(),
            f"{image.name}:{image.version}:{image.digest}".encode(),
            hashlib.sha256,
        ).hexdigest()
        if not hmac.compare_digest(expected, image.signature):
            return False
        self._versions.append(image.version)
        self.minimum_version = image.version
        return True

    def accepts_update(self, version: str) -> bool:
        """True if a version update is accepted (not a rollback)."""
        return not _version_lt(version, self.minimum_version)


def _version_lt(a: str, b: str) -> bool:
    """Compare dotted versions."""
    try:
        pa = [int(x) for x in a.split(".")]
        pb = [int(x) for x in b.split(".")]
    except ValueError:
        return False
    for i in range(max(len(pa), len(pb))):
        va = pa[i] if i < len(pa) else 0
        vb = pb[i] if i < len(pb) else 0
        if va != vb:
            return va < vb
    return False
