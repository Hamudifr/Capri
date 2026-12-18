"""
S184 — Agriculture and agri-food security.

Agricultural production and the food supply chain depend on seed
integrity, crop and livestock health, and food-safety traceability.
This module models the security posture of an agri-food operation,
the verification surfaces of production, animal-health, and
food-safety handling, and a composite agriculture-security risk score.

Dependency-free, stdlib-only; deterministic and side-effect free.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


class AgricultureError(Exception):
    """Raised for invalid agriculture-security inputs."""


@dataclass(frozen=True)
class CropOperation:
    """A crop/produce production operation with its integrity posture."""
    operation_id: str
    seed_provenance_verified: bool
    pesticide_use_recorded: bool
    harvest_traceable: bool
    storage_temperature_controlled: bool


    def __post_init__(self) -> None:
        if not self.operation_id or not self.operation_id.strip():
            raise AgricultureError("CropOperation requires an operation_id")


@dataclass(frozen=True)
class LivestockOperation:
    """A livestock operation with its animal-health posture."""
    operation_id: str
    animal_identification_verified: bool
    vaccination_recorded: bool
    movement_documented: bool
    feed_provenance_verified: bool


    def __post_init__(self) -> None:
        if not self.operation_id or not self.operation_id.strip():
            raise AgricultureError("LivestockOperation requires an operation_id")


@dataclass(frozen=True)
class AgriFoodOperation:
    """An agri-food workflow combining crop and livestock operations."""
    operation_id: str
    crop: CropOperation
    livestock: LivestockOperation
    food_safety_inspected: bool
    recall_traceability_verified: bool


    def __post_init__(self) -> None:
        if not self.operation_id or not self.operation_id.strip():
            raise AgricultureError("AgriFoodOperation requires an operation_id")


@dataclass(frozen=True)
class CropVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class LivestockVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class AgricultureRisk:
    score: float
    level: str
    factors: List[str] = field(default_factory=list)


def check_crop(crop: CropOperation) -> CropVerdict:
    reasons: List[str] = []
    if not crop.seed_provenance_verified:
        reasons.append("seed-provenance-unverified")
    if not crop.pesticide_use_recorded:
        reasons.append("pesticide-use-unrecorded")
    if not crop.harvest_traceable:
        reasons.append("harvest-untraceable")
    if not crop.storage_temperature_controlled:
        reasons.append("storage-temperature-uncontrolled")
    return CropVerdict(not reasons, reasons)


def check_livestock(livestock: LivestockOperation) -> LivestockVerdict:
    reasons: List[str] = []
    if not livestock.animal_identification_verified:
        reasons.append("animal-identification-unverified")
    if not livestock.vaccination_recorded:
        reasons.append("vaccination-unrecorded")
    if not livestock.movement_documented:
        reasons.append("animal-movement-undocumented")
    if not livestock.feed_provenance_verified:
        reasons.append("feed-provenance-unverified")
    return LivestockVerdict(not reasons, reasons)


def score_agriculture_risk(
    operation: AgriFoodOperation, crop_verdict: CropVerdict,
    livestock_verdict: LivestockVerdict, contamination: bool = False,
) -> AgricultureRisk:
    """Score an agri-food operation's security risk (0-100)."""
    score = 0.0
    factors: List[str] = []
    if contamination:
        score += 30.0
        factors.append("food-contamination")
    for reason in crop_verdict.reasons:
        score += 20.0
        factors.append(reason)
    for reason in livestock_verdict.reasons:
        score += 20.0
        factors.append(reason)
    if not operation.food_safety_inspected:
        score += 15.0
        factors.append("food-safety-uninspected")
    if not operation.recall_traceability_verified:
        score += 10.0
        factors.append("recall-traceability-unverified")
    score = min(score, 100.0)
    if score >= 70.0:
        level = "critical"
    elif score >= 40.0:
        level = "high"
    elif score >= 20.0:
        level = "medium"
    else:
        level = "low"
    return AgricultureRisk(score, level, factors)


__all__ = [
    "CropOperation",
    "LivestockOperation",
    "AgriFoodOperation",
    "AgricultureError",
    "CropVerdict",
    "LivestockVerdict",
    "AgricultureRisk",
    "check_crop",
    "check_livestock",
    "score_agriculture_risk",
]
