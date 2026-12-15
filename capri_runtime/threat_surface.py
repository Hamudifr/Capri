"""Threat surface management (S102): exposed-asset discovery, asset
inventory, exposure scoring, and attack-surface reduction.

A dependency-free reference model of the TSM layer, encoded as
tested primitives (stdlib only) so it can be trained against offline.

Covers:
- Assets: discovered internet-facing assets (hosts, services,
  ports, endpoints)
- Asset inventory: deduplicated, annotated asset records
- Exposure scoring: per-asset risk from services, ports, and
  vulnerabilities
- Surface reduction: prioritized remediation actions that shrink
  the exposed surface
- Surface delta: before/after measurement of the attack surface
"""

from __future__ import annotations

from dataclasses import dataclass, field

__all__ = [
    "TSMError",
    "Asset",
    "AssetInventory",
    "ExposureFactor",
    "AssetExposure",
    "ExposureAssessor",
    "RemediationAction",
    "SurfaceReduction",
    "ThreatSurfaceManager",
]


class TSMError(Exception):
    """Raised on invalid threat-surface inputs."""


@dataclass
class Asset:
    """A discovered exposed asset."""

    asset_id: str
    kind: str = "host"        # host, service, endpoint, container
    hostname: str = ""
    port: int = 0
    service: str = ""
    vulnerabilities: int = 0
    critical: bool = False

    def __post_init__(self) -> None:
        if self.kind not in ("host", "service", "endpoint", "container"):
            raise TSMError(f"unknown asset kind: {self.kind}")


@dataclass
class AssetInventory:
    """A deduplicated asset inventory."""

    assets: dict[str, Asset] = field(default_factory=dict)

    def add(self, asset: Asset) -> None:
        self.assets[asset.asset_id] = asset

    def merge(self, other: "AssetInventory") -> int:
        """Merge another inventory; returns new assets added."""
        added = 0
        for asset in other.assets.values():
            if asset.asset_id not in self.assets:
                self.assets[asset.asset_id] = asset
                added += 1
        return added

    def by_kind(self, kind: str) -> list[Asset]:
        return [a for a in self.assets.values() if a.kind == kind]

    def size(self) -> int:
        return len(self.assets)


@dataclass
class ExposureFactor:
    """A factor contributing to an asset's exposure."""

    name: str           # public-port, unauthenticated, vulnerability,
                        # legacy-protocol
    weight: float
    present: bool


@dataclass
class AssetExposure:
    """An asset's exposure score."""

    asset: Asset
    score: float
    factors: list[ExposureFactor] = field(default_factory=list)

    @property
    def level(self) -> str:
        if self.score >= 70:
            return "critical"
        if self.score >= 40:
            return "high"
        if self.score >= 15:
            return "medium"
        return "low"


class ExposureAssessor:
    """Scores asset exposure from factors."""

    factors: tuple[ExposureFactor, ...] = (
        ExposureFactor("public-port", 25.0, False),
        ExposureFactor("unauthenticated", 25.0, False),
        ExposureFactor("vulnerability", 30.0, False),
        ExposureFactor("legacy-protocol", 20.0, False),
    )

    def assess(self, asset: Asset, unauthenticated: bool = False,
               legacy: bool = False) -> AssetExposure:
        """Assess an asset's exposure."""
        evaluated = [
            ExposureFactor(f.name, f.weight,
                           present=(f.present
                                    or (f.name == "public-port" and asset.port > 0)
                                    or (f.name == "vulnerability"
                                        and asset.vulnerabilities > 0)
                                    or (f.name == "unauthenticated"
                                        and unauthenticated)
                                    or (f.name == "legacy-protocol"
                                        and legacy)))
            for f in self.factors
        ]
        score = sum(f.weight for f in evaluated if f.present)
        if asset.critical:
            score += 10.0
        score = min(score, 100.0)
        return AssetExposure(asset, score, evaluated)


@dataclass
class RemediationAction:
    """A remediation action that reduces surface."""

    asset_id: str
    action: str        # close-port, enable-auth, patch, retire
    description: str = ""
    reduction: float = 0.0   # expected exposure reduction


@dataclass
class SurfaceReduction:
    """A measured reduction of the attack surface."""

    before_score: float
    after_score: float
    actions: list[RemediationAction] = field(default_factory=list)

    @property
    def reduction(self) -> float:
        return self.before_score - self.after_score

    @property
    def percent(self) -> float:
        if self.before_score == 0:
            return 0.0
        return 100.0 * self.reduction / self.before_score


@dataclass
class ThreatSurfaceManager:
    """A threat-surface manager over an inventory."""

    inventory: AssetInventory = field(default_factory=AssetInventory)
    assessor: ExposureAssessor = field(default_factory=ExposureAssessor)
    _reductions: list[SurfaceReduction] = field(default_factory=list,
                                                repr=False)

    def discover(self, asset: Asset) -> None:
        self.inventory.add(asset)

    def total_exposure(self) -> float:
        """Sum of all asset exposure scores."""
        total = 0.0
        for asset in self.inventory.assets.values():
            total += self.assessor.assess(asset).score
        return total

    def top_exposed(self, limit: int = 5) -> list[AssetExposure]:
        exposures = [self.assessor.assess(a)
                     for a in self.inventory.assets.values()]
        return sorted(exposures, key=lambda e: e.score,
                      reverse=True)[:limit]

    def apply_remediation(self, actions: list[RemediationAction]
                          ) -> SurfaceReduction:
        """Apply remediation actions and record the surface reduction.

        Remediation removes (retires/closes) the targeted assets'
        contribution from the total exposure.
        """
        before = self.total_exposure()
        touched = {a.asset_id for a in actions}
        for asset_id in touched:
            asset = self.inventory.assets.pop(asset_id, None)
            if asset is None:
                continue
        after = self.total_exposure()
        reduction = SurfaceReduction(before, after, actions)
        self._reductions.append(reduction)
        return reduction

    def surface_delta(self) -> float:
        """Total surface reduction achieved across all remediations."""
        return sum(r.reduction for r in self._reductions)
