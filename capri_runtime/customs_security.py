"""
S179 — Customs, border, and trade-compliance security.

Border and customs systems control the flow of goods and people, and
their integrity affects national security, revenue, and trade
compliance. This module models the security posture of a border/
customs operation, the verification surfaces of declaration, inspection,
and cargo-clearance handling, and a composite border-security risk
score.

Dependency-free, stdlib-only; deterministic and side-effect free.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


class CustomsError(Exception):
    """Raised for invalid customs-security inputs."""


@dataclass(frozen=True)
class BorderCrossing:
    """A border crossing with its inspection and staffing posture."""
    crossing_id: str
    declared_cargo_verified: bool
    traveler_documents_verified: bool
    inspection_capacity_adequate: bool
    scanner_equipment_verified: bool


    def __post_init__(self) -> None:
        if not self.crossing_id or not self.crossing_id.strip():
            raise CustomsError("BorderCrossing requires a crossing_id")


@dataclass(frozen=True)
class CargoDeclaration:
    """A cargo declaration submitted for customs clearance."""
    declaration_id: str
    contents_matched: bool
    customs_officer_reviewed: bool
    risk_screened: bool
    duties_assessed: bool


    def __post_init__(self) -> None:
        if not self.declaration_id or not self.declaration_id.strip():
            raise CustomsError("CargoDeclaration requires a declaration_id")


@dataclass(frozen=True)
class CustomsOperation:
    """A customs workflow combining a crossing and a declaration."""
    operation_id: str
    crossing: BorderCrossing
    declaration: CargoDeclaration
    supply_chain_documented: bool
    reconciliation_performed: bool


    def __post_init__(self) -> None:
        if not self.operation_id or not self.operation_id.strip():
            raise CustomsError("CustomsOperation requires an operation_id")


@dataclass(frozen=True)
class CrossingVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class DeclarationVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class CustomsRisk:
    score: float
    level: str
    factors: List[str] = field(default_factory=list)


def check_crossing(crossing: BorderCrossing) -> CrossingVerdict:
    reasons: List[str] = []
    if not crossing.declared_cargo_verified:
        reasons.append("cargo-unverified")
    if not crossing.traveler_documents_verified:
        reasons.append("traveler-documents-unverified")
    if not crossing.inspection_capacity_adequate:
        reasons.append("inspection-capacity-inadequate")
    if not crossing.scanner_equipment_verified:
        reasons.append("scanner-equipment-unverified")
    return CrossingVerdict(not reasons, reasons)


def check_declaration(declaration: CargoDeclaration) -> DeclarationVerdict:
    reasons: List[str] = []
    if not declaration.contents_matched:
        reasons.append("declaration-contents-mismatched")
    if not declaration.customs_officer_reviewed:
        reasons.append("declaration-unreviewed")
    if not declaration.risk_screened:
        reasons.append("declaration-not-risk-screened")
    if not declaration.duties_assessed:
        reasons.append("declaration-duties-unassessed")
    return DeclarationVerdict(not reasons, reasons)


def score_customs_risk(
    operation: CustomsOperation, crossing_verdict: CrossingVerdict,
    declaration_verdict: DeclarationVerdict, breach: bool = False,
) -> CustomsRisk:
    """Score a customs workflow's security risk (0-100)."""
    score = 0.0
    factors: List[str] = []
    if breach:
        score += 30.0
        factors.append("border-breach")
    for reason in crossing_verdict.reasons:
        score += 20.0
        factors.append(reason)
    for reason in declaration_verdict.reasons:
        score += 20.0
        factors.append(reason)
    if not operation.supply_chain_documented:
        score += 15.0
        factors.append("supply-chain-undocumented")
    if not operation.reconciliation_performed:
        score += 10.0
        factors.append("reconciliation-not-performed")
    score = min(score, 100.0)
    if score >= 70.0:
        level = "critical"
    elif score >= 40.0:
        level = "high"
    elif score >= 20.0:
        level = "medium"
    else:
        level = "low"
    return CustomsRisk(score, level, factors)


__all__ = [
    "BorderCrossing",
    "CargoDeclaration",
    "CustomsOperation",
    "CustomsError",
    "CrossingVerdict",
    "DeclarationVerdict",
    "CustomsRisk",
    "check_crossing",
    "check_declaration",
    "score_customs_risk",
]
