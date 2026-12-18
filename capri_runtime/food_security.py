"""
S216 — Food-defense and food-safety security.

Food defense protects the food supply against intentional contamination,
tampering, adulteration, and supply-chain disruption, while food safety
governs the integrity of production, storage, and distribution. This
module models the security posture of a food operation, the verification
surfaces of production, storage, and distribution, and a composite
food-security risk score.

Dependency-free, stdlib-only; deterministic and side-effect free.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


class FoodError(Exception):
    """Raised for invalid food-security inputs."""


@dataclass(frozen=True)
class ProductionLine:
    """A food production line with its integrity and control posture."""
    line_id: str
    access_controlled: bool
    contamination_prevented: bool
    sanitation_verified: bool
    audit_logged: bool


    def __post_init__(self) -> None:
        if not self.line_id or not self.line_id.strip():
            raise FoodError("ProductionLine requires a line_id")


@dataclass(frozen=True)
class StorageFacility:
    """A food storage facility with its integrity and control posture."""
    facility_id: str
    access_controlled: bool
    temperature_controlled: bool
    integrity_verified: bool
    tamper_evident: bool


    def __post_init__(self) -> None:
        if not self.facility_id or not self.facility_id.strip():
            raise FoodError("StorageFacility requires a facility_id")


@dataclass(frozen=True)
class FoodOperation:
    """A food workflow combining a production line and storage."""
    operation_id: str
    production: ProductionLine
    storage: StorageFacility
    distribution_secured: bool
    provenance_tracked: bool


    def __post_init__(self) -> None:
        if not self.operation_id or not self.operation_id.strip():
            raise FoodError("FoodOperation requires an operation_id")


@dataclass(frozen=True)
class ProductionVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class StorageVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class FoodRisk:
    score: float
    level: str
    factors: List[str] = field(default_factory=list)


def check_production(production: ProductionLine) -> ProductionVerdict:
    reasons: List[str] = []
    if not production.access_controlled:
        reasons.append("production-access-uncontrolled")
    if not production.contamination_prevented:
        reasons.append("contamination-possible")
    if not production.sanitation_verified:
        reasons.append("sanitation-unverified")
    if not production.audit_logged:
        reasons.append("production-not-audited")
    return ProductionVerdict(not reasons, reasons)


def check_storage(storage: StorageFacility) -> StorageVerdict:
    reasons: List[str] = []
    if not storage.access_controlled:
        reasons.append("storage-access-uncontrolled")
    if not storage.temperature_controlled:
        reasons.append("temperature-uncontrolled")
    if not storage.integrity_verified:
        reasons.append("storage-integrity-unverified")
    if not storage.tamper_evident:
        reasons.append("storage-tamper-not-evident")
    return StorageVerdict(not reasons, reasons)


def score_food_risk(
    operation: FoodOperation, production_verdict: ProductionVerdict,
    storage_verdict: StorageVerdict, adulteration: bool = False,
) -> FoodRisk:
    """Score a food operation's security risk (0-100)."""
    score = 0.0
    factors: List[str] = []
    if adulteration:
        score += 30.0
        factors.append("food-adulteration")
    for reason in production_verdict.reasons:
        score += 20.0
        factors.append(reason)
    for reason in storage_verdict.reasons:
        score += 20.0
        factors.append(reason)
    if not operation.distribution_secured:
        score += 15.0
        factors.append("distribution-unsecured")
    if not operation.provenance_tracked:
        score += 10.0
        factors.append("provenance-untracked")
    score = min(score, 100.0)
    if score >= 70.0:
        level = "critical"
    elif score >= 40.0:
        level = "high"
    elif score >= 20.0:
        level = "medium"
    else:
        level = "low"
    return FoodRisk(score, level, factors)


__all__ = [
    "ProductionLine",
    "StorageFacility",
    "FoodOperation",
    "FoodError",
    "ProductionVerdict",
    "StorageVerdict",
    "FoodRisk",
    "check_production",
    "check_storage",
    "score_food_risk",
]
