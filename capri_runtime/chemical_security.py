"""
S202 — Chemical manufacturing and industrial-laboratory security.

Chemical production, industrial laboratories, and hazardous-material
handling carry safety, environmental, and proliferation risks whose
integrity depends on process control, inventory accountability, and
secure handling. This module models the security posture of a chemical
operation, the verification surfaces of production, laboratory, and
hazardous-material handling, and a composite chemical-security risk
score.

Dependency-free, stdlib-only; deterministic and side-effect free.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


class ChemicalError(Exception):
    """Raised for invalid chemical-security inputs."""


@dataclass(frozen=True)
class ProductionFacility:
    """A chemical production facility with its process posture."""
    facility_id: str
    access_controlled: bool
    process_control_secured: bool
    safety_systems_verified: bool
    environmental_controls_verified: bool


    def __post_init__(self) -> None:
        if not self.facility_id or not self.facility_id.strip():
            raise ChemicalError("ProductionFacility requires a facility_id")


@dataclass(frozen=True)
class HazardousMaterial:
    """A hazardous-material stockpile with its accountability posture."""
    material_id: str
    inventory_accounted: bool
    storage_secured: bool
    handling_procedures_verified: bool
    transfer_documented: bool


    def __post_init__(self) -> None:
        if not self.material_id or not self.material_id.strip():
            raise ChemicalError("HazardousMaterial requires a material_id")


@dataclass(frozen=True)
class ChemicalOperation:
    """A chemical workflow combining a facility and hazardous material."""
    operation_id: str
    facility: ProductionFacility
    material: HazardousMaterial
    laboratory_access_controlled: bool
    compliance_audited: bool


    def __post_init__(self) -> None:
        if not self.operation_id or not self.operation_id.strip():
            raise ChemicalError("ChemicalOperation requires an operation_id")


@dataclass(frozen=True)
class FacilityVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class MaterialVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class ChemicalRisk:
    score: float
    level: str
    factors: List[str] = field(default_factory=list)


def check_facility(facility: ProductionFacility) -> FacilityVerdict:
    reasons: List[str] = []
    if not facility.access_controlled:
        reasons.append("facility-access-uncontrolled")
    if not facility.process_control_secured:
        reasons.append("process-control-unsecured")
    if not facility.safety_systems_verified:
        reasons.append("safety-systems-unverified")
    if not facility.environmental_controls_verified:
        reasons.append("environmental-controls-unverified")
    return FacilityVerdict(not reasons, reasons)


def check_material(material: HazardousMaterial) -> MaterialVerdict:
    reasons: List[str] = []
    if not material.inventory_accounted:
        reasons.append("material-inventory-unaccounted")
    if not material.storage_secured:
        reasons.append("material-storage-unsecured")
    if not material.handling_procedures_verified:
        reasons.append("handling-procedures-unverified")
    if not material.transfer_documented:
        reasons.append("material-transfer-undocumented")
    return MaterialVerdict(not reasons, reasons)


def score_chemical_risk(
    operation: ChemicalOperation, facility_verdict: FacilityVerdict,
    material_verdict: MaterialVerdict, diversion: bool = False,
) -> ChemicalRisk:
    """Score a chemical operation's security risk (0-100)."""
    score = 0.0
    factors: List[str] = []
    if diversion:
        score += 30.0
        factors.append("material-diversion")
    for reason in facility_verdict.reasons:
        score += 20.0
        factors.append(reason)
    for reason in material_verdict.reasons:
        score += 20.0
        factors.append(reason)
    if not operation.laboratory_access_controlled:
        score += 15.0
        factors.append("laboratory-access-uncontrolled")
    if not operation.compliance_audited:
        score += 10.0
        factors.append("compliance-unaudited")
    score = min(score, 100.0)
    if score >= 70.0:
        level = "critical"
    elif score >= 40.0:
        level = "high"
    elif score >= 20.0:
        level = "medium"
    else:
        level = "low"
    return ChemicalRisk(score, level, factors)


__all__ = [
    "ProductionFacility",
    "HazardousMaterial",
    "ChemicalOperation",
    "ChemicalError",
    "FacilityVerdict",
    "MaterialVerdict",
    "ChemicalRisk",
    "check_facility",
    "check_material",
    "score_chemical_risk",
]
