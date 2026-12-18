"""S158: software supply-chain security.

Encodes the SBOM / dependency / provenance / signature object model
for a software supply chain: components, dependencies, SBOM
completeness, provenance attestation, and artifact signature
validation, plus supply-chain risk scoring.

Dependency-free (stdlib only).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import FrozenSet, List, Tuple

__all__ = [
    "SoftwareComponent",
    "Dependency",
    "SBOMDoc",
    "ProvenanceRecord",
    "SupplyChainError",
    "ComponentVerdict",
    "DependencyVerdict",
    "SBOMVerdict",
    "ProvenanceVerdict",
    "SignatureVerdict",
    "check_component",
    "check_dependency",
    "check_sbom",
    "check_provenance",
    "verify_artifact_signature",
    "score_supply_chain_risk",
]

_KNOWN_REGISTRIES = frozenset(
    {"npm", "pypi", "maven", "cargo", "go", "nuget", "rubygems",
     "crates", "packagist"})


class SupplyChainError(ValueError):
    """Raised on invalid supply-chain model input."""


@dataclass(frozen=True)
class SoftwareComponent:
    component_id: str
    name: str
    version: str
    ecosystem: str = "unknown"

    def __post_init__(self) -> None:
        if not self.component_id or not self.name:
            raise SupplyChainError("component_id and name are required")
        if not self.version:
            raise SupplyChainError("version is required")


@dataclass(frozen=True)
class Dependency:
    name: str
    version: str
    registry: str
    pinned: bool = True
    direct: bool = True

    def __post_init__(self) -> None:
        if not self.name:
            raise SupplyChainError("dependency name is required")


@dataclass(frozen=True)
class SBOMDoc:
    artifact_id: str
    components: Tuple[SoftwareComponent, ...] = ()
    dependencies: Tuple[Dependency, ...] = ()
    complete: bool = True

    def __post_init__(self) -> None:
        if not self.artifact_id:
            raise SupplyChainError("artifact_id is required")


@dataclass(frozen=True)
class ProvenanceRecord:
    artifact_id: str
    signed: bool
    builder: str
    slsa_level: int = 0


@dataclass(frozen=True)
class ComponentVerdict:
    safe: bool
    reasons: Tuple[str, ...] = ()


@dataclass(frozen=True)
class DependencyVerdict:
    safe: bool
    reasons: Tuple[str, ...] = ()


@dataclass(frozen=True)
class SBOMVerdict:
    complete: bool
    reasons: Tuple[str, ...] = ()


@dataclass(frozen=True)
class ProvenanceVerdict:
    verified: bool
    reasons: Tuple[str, ...] = ()


@dataclass(frozen=True)
class SignatureVerdict:
    valid: bool
    reasons: Tuple[str, ...] = ()


@dataclass(frozen=True)
class SupplyChainRisk:
    score: float
    level: str
    factors: Tuple[str, ...] = ()


def check_component(component: SoftwareComponent,
                    vuln_ids: FrozenSet[str]) -> ComponentVerdict:
    """Check a component against known vulnerability identifiers."""
    reasons: List[str] = []
    if component.name in vuln_ids:
        reasons.append("vulnerable-component")
    return ComponentVerdict(safe=not reasons, reasons=tuple(reasons))


def check_dependency(dep: Dependency) -> DependencyVerdict:
    """Check dependency version pinning and registry trust."""
    reasons: List[str] = []
    if not dep.pinned:
        reasons.append("unpinned-version")
    if dep.registry not in _KNOWN_REGISTRIES:
        reasons.append("unknown-registry")
    return DependencyVerdict(safe=not reasons, reasons=tuple(reasons))


def check_sbom(sbom: SBOMDoc) -> SBOMVerdict:
    """Check SBOM completeness: content, duplicates, and coverage."""
    reasons: List[str] = []
    if not sbom.complete:
        reasons.append("sbom-incomplete")
    if not sbom.components:
        reasons.append("no-components")
    ids = [c.component_id for c in sbom.components]
    if len(ids) != len(set(ids)):
        reasons.append("duplicate-component-ids")
    return SBOMVerdict(complete=not reasons, reasons=tuple(reasons))


def check_provenance(prov: ProvenanceRecord) -> ProvenanceVerdict:
    """Check build provenance attestation (signing, builder, SLSA)."""
    reasons: List[str] = []
    if not prov.signed:
        reasons.append("provenance-unsigned")
    if not prov.builder:
        reasons.append("builder-unverified")
    if prov.slsa_level < 2:
        reasons.append("slsa-level-low")
    return ProvenanceVerdict(verified=not reasons, reasons=tuple(reasons))


def verify_artifact_signature(artifact_id: str,
                             signature: str) -> SignatureVerdict:
    """Verify an artifact signature: presence and match."""
    if not signature:
        return SignatureVerdict(False, ("signature-missing",))
    expected = "sig-" + artifact_id
    if signature != expected:
        return SignatureVerdict(False, ("signature-mismatch",))
    return SignatureVerdict(True)


def score_supply_chain_risk(
        sbom: SBOMDoc,
        dep_verdicts: Tuple[DependencyVerdict, ...],
        comp_verdicts: Tuple[ComponentVerdict, ...],
        provenance: ProvenanceVerdict,
        signature: SignatureVerdict) -> SupplyChainRisk:
    """Score software supply-chain risk from SBOM, dependencies,
    components, provenance, and signature posture."""
    score = 0.0
    factors: List[str] = []
    if not signature.valid:
        score += 30.0
        factors.extend(signature.reasons)
    for cv in comp_verdicts:
        if not cv.safe:
            score += 25.0
            factors.extend(cv.reasons)
            break
    if not provenance.verified:
        score += 20.0
        factors.extend(provenance.reasons)
    for dv in dep_verdicts:
        if not dv.safe:
            score += 15.0
            factors.extend(dv.reasons)
            break
    if not sbom.complete:
        score += 10.0
        factors.extend(sbom.reasons if not sbom.reasons else
                       ("sbom-incomplete",))
    score = min(score, 100.0)
    if score >= 70:
        level = "critical"
    elif score >= 40:
        level = "high"
    elif score >= 20:
        level = "medium"
    else:
        level = "low"
    return SupplyChainRisk(score, level, tuple(factors))
