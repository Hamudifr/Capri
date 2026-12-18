"""Supply-chain security (S59): provenance, pinning, build integrity,
vendor risk.

A dependency-free reference model of the supply-chain security layer,
encoded as tested primitives (stdlib only) so it can be trained against
offline.

Covers:
- Artifact provenance: SLSA-style level model (what is known about how an
  artifact was built)
- Dependency pinning: exact-version requirements vs ranges
- Build integrity: signature verification of artifacts and manifests
- SBOM consumption: scanning SBOMs for vulnerable or unpinned deps
- Vendor/sub-processor risk assessment
"""

from __future__ import annotations

import hashlib
import hmac
from dataclasses import dataclass, field


class SupplyChainError(ValueError):
    """Raised for invalid supply-chain inputs."""


# ---------------------------------------------------------------------------
# Provenance (SLSA-style)
# ---------------------------------------------------------------------------

PROVENANCE_LEVELS: dict[str, str] = {
    "0": "unverified — no provenance information",
    "1": "sourced — build provenance recorded but not reproducible",
    "2": "build — build provenance available, signatures present",
    "3": "reproducible — verifiable build with reproducible inputs",
}


@dataclass(frozen=True)
class ArtifactProvenance:
    """Provenance record for a shipped artifact."""

    artifact: str
    level: int  # 0..3
    build_system: str = ""
    signed: bool = False

    def __post_init__(self) -> None:
        if not 0 <= self.level <= 3:
            raise SupplyChainError("provenance level must be 0..3")

    @property
    def level_description(self) -> str:
        return PROVENANCE_LEVELS[str(self.level)]

    @property
    def accepted(self) -> bool:
        """Policy check: artifacts at level >= 2 are accepted."""
        return self.level >= 2


# ---------------------------------------------------------------------------
# Dependency pinning
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class DependencySpec:
    """One dependency requirement: name + version spec."""

    name: str
    spec: str  # exact version ("==1.2.3") or range ("^1.2.0", ">=1.0")


def is_pinned(spec: DependencySpec) -> bool:
    """True if the spec is an exact pin (``==x.y.z``)."""
    return spec.spec.startswith("==")


def validate_pins(specs: list[DependencySpec]) -> list[DependencySpec]:
    """Return the specs that are NOT pinned (unpinned = supply-chain
    risk)."""
    return [s for s in specs if not is_pinned(s)]


# ---------------------------------------------------------------------------
# Build integrity: signatures
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Signature:
    """A HMAC signature over an artifact digest."""

    artifact: str
    digest: str
    signature: str


def sign_artifact(artifact: str, content: bytes, secret: str) -> Signature:
    """Sign an artifact: SHA-256 digest + HMAC-SHA256 signature."""
    digest = hashlib.sha256(content).hexdigest()
    sig = hmac.new(secret.encode(), f"{artifact}:{digest}".encode(),
                   hashlib.sha256).hexdigest()
    return Signature(artifact, digest, sig)


def verify_signature(signature: Signature, content: bytes, secret: str) -> bool:
    """Verify an artifact signature (integrity + authenticity)."""
    digest = hashlib.sha256(content).hexdigest()
    if digest != signature.digest:
        return False
    expected = hmac.new(secret.encode(),
                        f"{signature.artifact}:{signature.digest}".encode(),
                        hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature.signature)


# ---------------------------------------------------------------------------
# SBOM consumption
# ---------------------------------------------------------------------------

@dataclass
class SBOMEntry:
    """One line of an SBOM: package, version, pinned flag."""

    package: str
    version: str
    pinned: bool = True


@dataclass
class SBOMScan:
    """Result of scanning an SBOM for supply-chain risks."""

    entries: list[SBOMEntry] = field(default_factory=list)

    def add(self, entry: SBOMEntry) -> None:
        self.entries.append(entry)

    def unpinned(self) -> list[SBOMEntry]:
        return [e for e in self.entries if not e.pinned]

    def names(self) -> list[str]:
        return [e.package for e in self.entries]

    def is_clean(self) -> bool:
        return not self.unpinned()


def scan_sbom(entries: list[SBOMEntry]) -> SBOMScan:
    """Scan SBOM entries for unpinned dependencies."""
    scan = SBOMScan()
    for entry in entries:
        scan.add(entry)
    return scan


# ---------------------------------------------------------------------------
# Vendor / sub-processor risk
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Vendor:
    """A vendor or sub-processor with an assessed risk profile."""

    name: str
    risk_score: int  # 0..100, higher = riskier
    has_soc2: bool = False
    has_sbom: bool = False
    provenance_level: int = 0

    @property
    def classification(self) -> str:
        """Vendor risk classification from score and evidence."""
        if self.risk_score >= 70:
            return "high_risk"
        if self.risk_score >= 40:
            return "medium_risk"
        return "low_risk"

    @property
    def acceptable(self) -> bool:
        """Acceptable for integration: low/medium risk, with SOC2 evidence
        and provenance level >= 1."""
        return (
            self.classification != "high_risk"
            and self.has_soc2
            and self.provenance_level >= 1
        )


@dataclass
class VendorRegister:
    """A register of assessed vendors."""

    vendors: dict[str, Vendor] = field(default_factory=dict)

    def add(self, vendor: Vendor) -> None:
        self.vendors[vendor.name] = vendor

    def unacceptable(self) -> list[str]:
        """Vendors failing the acceptance policy."""
        return [name for name, vendor in self.vendors.items()
                if not vendor.acceptable]
