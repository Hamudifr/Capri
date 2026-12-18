"""
S217 — Wildlife and natural-resource crime security.

Wildlife trafficking, illegal logging, and fisheries crime are
transnational environmental crimes that exploit weak controls over
protected species, forests, and fisheries. This module models the
security posture of a wildlife-protection operation, the verification
surfaces of patrol, inventory, and trade-transit controls, and a
composite wildlife-security risk score.

Dependency-free, stdlib-only; deterministic and side-effect free.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


class WildlifeError(Exception):
    """Raised for invalid wildlife-security inputs."""


@dataclass(frozen=True)
class PatrolAssignment:
    """A protection-area patrol assignment with its coverage posture."""
    assignment_id: str
    patrol_active: bool
    area_coverage_verified: bool
    detection_active: bool
    reporting_secured: bool


    def __post_init__(self) -> None:
        if not self.assignment_id or not self.assignment_id.strip():
            raise WildlifeError("PatrolAssignment requires an assignment_id")


@dataclass(frozen=True)
class ResourceInventory:
    """A protected-resource inventory with its accounting posture."""
    inventory_id: str
    stock_accounted: bool
    harvest_reported: bool
    trade_transit_controlled: bool
    audit_logged: bool


    def __post_init__(self) -> None:
        if not self.inventory_id or not self.inventory_id.strip():
            raise WildlifeError("ResourceInventory requires an inventory_id")


@dataclass(frozen=True)
class WildlifeOperation:
    """A wildlife-protection workflow combining a patrol and inventory."""
    operation_id: str
    patrol: PatrolAssignment
    inventory: ResourceInventory
    enforcement_active: bool
    community_engagement_active: bool


    def __post_init__(self) -> None:
        if not self.operation_id or not self.operation_id.strip():
            raise WildlifeError("WildlifeOperation requires an operation_id")


@dataclass(frozen=True)
class PatrolVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class InventoryVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class WildlifeRisk:
    score: float
    level: str
    factors: List[str] = field(default_factory=list)


def check_patrol(patrol: PatrolAssignment) -> PatrolVerdict:
    reasons: List[str] = []
    if not patrol.patrol_active:
        reasons.append("patrol-inactive")
    if not patrol.area_coverage_verified:
        reasons.append("area-coverage-unverified")
    if not patrol.detection_active:
        reasons.append("detection-inactive")
    if not patrol.reporting_secured:
        reasons.append("reporting-unsecured")
    return PatrolVerdict(not reasons, reasons)


def check_inventory(inventory: ResourceInventory) -> InventoryVerdict:
    reasons: List[str] = []
    if not inventory.stock_accounted:
        reasons.append("stock-unaccounted")
    if not inventory.harvest_reported:
        reasons.append("harvest-unreported")
    if not inventory.trade_transit_controlled:
        reasons.append("trade-transit-uncontrolled")
    if not inventory.audit_logged:
        reasons.append("inventory-not-audited")
    return InventoryVerdict(not reasons, reasons)


def score_wildlife_risk(
    operation: WildlifeOperation, patrol_verdict: PatrolVerdict,
    inventory_verdict: InventoryVerdict, trafficking: bool = False,
) -> WildlifeRisk:
    """Score a wildlife-protection operation's security risk (0-100)."""
    score = 0.0
    factors: List[str] = []
    if trafficking:
        score += 30.0
        factors.append("illegal-trafficking")
    for reason in patrol_verdict.reasons:
        score += 20.0
        factors.append(reason)
    for reason in inventory_verdict.reasons:
        score += 20.0
        factors.append(reason)
    if not operation.enforcement_active:
        score += 15.0
        factors.append("enforcement-inactive")
    if not operation.community_engagement_active:
        score += 10.0
        factors.append("community-engagement-inactive")
    score = min(score, 100.0)
    if score >= 70.0:
        level = "critical"
    elif score >= 40.0:
        level = "high"
    elif score >= 20.0:
        level = "medium"
    else:
        level = "low"
    return WildlifeRisk(score, level, factors)


__all__ = [
    "PatrolAssignment",
    "ResourceInventory",
    "WildlifeOperation",
    "WildlifeError",
    "PatrolVerdict",
    "InventoryVerdict",
    "WildlifeRisk",
    "check_patrol",
    "check_inventory",
    "score_wildlife_risk",
]
