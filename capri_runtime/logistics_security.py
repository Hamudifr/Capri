"""
S183 — Logistics, freight, and supply-chain security.

Supply chains move goods through warehouses, carriers, and last-mile
delivery, and their integrity affects both goods-in-transit and the
downstream consumers of those goods. This module models the security
posture of a logistics operation, the verification surfaces of
warehouse, freight, and delivery handling, and a composite
logistics-security risk score.

Dependency-free, stdlib-only; deterministic and side-effect free.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


class LogisticsError(Exception):
    """Raised for invalid logistics-security inputs."""


@dataclass(frozen=True)
class Warehouse:
    """A warehouse with its physical and data-handling posture."""
    warehouse_id: str
    access_controlled: bool
    inventory_system_verified: bool
    cargo_segregated: bool
    audit_logged: bool


    def __post_init__(self) -> None:
        if not self.warehouse_id or not self.warehouse_id.strip():
            raise LogisticsError("Warehouse requires a warehouse_id")


@dataclass(frozen=True)
class FreightShipment:
    """A freight shipment in transit with its tracking posture."""
    shipment_id: str
    chain_of_custody_verified: bool
    tracking_tamper_evident: bool
    transport_secured: bool
    delivery_confirmed: bool


    def __post_init__(self) -> None:
        if not self.shipment_id or not self.shipment_id.strip():
            raise LogisticsError("FreightShipment requires a shipment_id")


@dataclass(frozen=True)
class LogisticsOperation:
    """A logistics workflow combining a warehouse and a shipment."""
    operation_id: str
    warehouse: Warehouse
    shipment: FreightShipment
    supplier_verified: bool
    customs_docs_complete: bool


    def __post_init__(self) -> None:
        if not self.operation_id or not self.operation_id.strip():
            raise LogisticsError("LogisticsOperation requires an operation_id")


@dataclass(frozen=True)
class WarehouseVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class ShipmentVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class LogisticsRisk:
    score: float
    level: str
    factors: List[str] = field(default_factory=list)


def check_warehouse(warehouse: Warehouse) -> WarehouseVerdict:
    reasons: List[str] = []
    if not warehouse.access_controlled:
        reasons.append("warehouse-access-uncontrolled")
    if not warehouse.inventory_system_verified:
        reasons.append("inventory-unverified")
    if not warehouse.cargo_segregated:
        reasons.append("cargo-unsegregated")
    if not warehouse.audit_logged:
        reasons.append("warehouse-not-audited")
    return WarehouseVerdict(not reasons, reasons)


def check_shipment(shipment: FreightShipment) -> ShipmentVerdict:
    reasons: List[str] = []
    if not shipment.chain_of_custody_verified:
        reasons.append("shipment-custody-unverified")
    if not shipment.tracking_tamper_evident:
        reasons.append("shipment-tracking-tamperable")
    if not shipment.transport_secured:
        reasons.append("transport-unsecured")
    if not shipment.delivery_confirmed:
        reasons.append("delivery-unconfirmed")
    return ShipmentVerdict(not reasons, reasons)


def score_logistics_risk(
    operation: LogisticsOperation, warehouse_verdict: WarehouseVerdict,
    shipment_verdict: ShipmentVerdict, cargo_theft: bool = False,
) -> LogisticsRisk:
    """Score a logistics operation's security risk (0-100)."""
    score = 0.0
    factors: List[str] = []
    if cargo_theft:
        score += 30.0
        factors.append("cargo-theft")
    for reason in warehouse_verdict.reasons:
        score += 20.0
        factors.append(reason)
    for reason in shipment_verdict.reasons:
        score += 20.0
        factors.append(reason)
    if not operation.supplier_verified:
        score += 15.0
        factors.append("supplier-unverified")
    if not operation.customs_docs_complete:
        score += 10.0
        factors.append("customs-docs-incomplete")
    score = min(score, 100.0)
    if score >= 70.0:
        level = "critical"
    elif score >= 40.0:
        level = "high"
    elif score >= 20.0:
        level = "medium"
    else:
        level = "low"
    return LogisticsRisk(score, level, factors)


__all__ = [
    "Warehouse",
    "FreightShipment",
    "LogisticsOperation",
    "LogisticsError",
    "WarehouseVerdict",
    "ShipmentVerdict",
    "LogisticsRisk",
    "check_warehouse",
    "check_shipment",
    "score_logistics_risk",
]
