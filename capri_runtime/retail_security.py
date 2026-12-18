"""
S182 — Retail and point-of-sale security.

Retail systems touch payment data, customer records, and physical
stock, so their security spans transaction integrity, data-at-rest
protection, and physical-payment-terminal assurance. This module models
the security posture of a retail operation, the verification surfaces of
point-of-sale, customer, and stock handling, and a composite retail
security risk score.

Dependency-free, stdlib-only; deterministic and side-effect free.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


class RetailError(Exception):
    """Raised for invalid retail-security inputs."""


@dataclass(frozen=True)
class POSTerminal:
    """A point-of-sale terminal with its transaction-handling posture."""
    terminal_id: str
    encrypted: bool
    payment_data_not_stored: bool
    access_controlled: bool
    patched: bool


    def __post_init__(self) -> None:
        if not self.terminal_id or not self.terminal_id.strip():
            raise RetailError("POSTerminal requires a terminal_id")


@dataclass(frozen=True)
class CustomerRecord:
    """A customer account/loyalty record with its data posture."""
    record_id: str
    encryption_at_rest: bool
    access_restricted: bool
    audit_logged: bool
    pci_scoped: bool


    def __post_init__(self) -> None:
        if not self.record_id or not self.record_id.strip():
            raise RetailError("CustomerRecord requires a record_id")


@dataclass(frozen=True)
class RetailOperation:
    """A retail workflow combining POS, customer, and stock handling."""
    operation_id: str
    terminal: POSTerminal
    customer: CustomerRecord
    stock_inventory_verified: bool
    return_refund_controlled: bool


    def __post_init__(self) -> None:
        if not self.operation_id or not self.operation_id.strip():
            raise RetailError("RetailOperation requires an operation_id")


@dataclass(frozen=True)
class TerminalVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class CustomerVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class RetailRisk:
    score: float
    level: str
    factors: List[str] = field(default_factory=list)


def check_terminal(terminal: POSTerminal) -> TerminalVerdict:
    reasons: List[str] = []
    if not terminal.encrypted:
        reasons.append("terminal-unencrypted")
    if not terminal.payment_data_not_stored:
        reasons.append("payment-data-stored")
    if not terminal.access_controlled:
        reasons.append("terminal-access-uncontrolled")
    if not terminal.patched:
        reasons.append("terminal-unpatched")
    return TerminalVerdict(not reasons, reasons)


def check_customer(customer: CustomerRecord) -> CustomerVerdict:
    reasons: List[str] = []
    if not customer.encryption_at_rest:
        reasons.append("customer-data-unencrypted")
    if not customer.access_restricted:
        reasons.append("customer-access-unrestricted")
    if not customer.audit_logged:
        reasons.append("customer-not-audited")
    if not customer.pci_scoped:
        reasons.append("customer-out-of-pci-scope")
    return CustomerVerdict(not reasons, reasons)


def score_retail_risk(
    operation: RetailOperation, terminal_verdict: TerminalVerdict,
    customer_verdict: CustomerVerdict, card_compromise: bool = False,
) -> RetailRisk:
    """Score a retail operation's security risk (0-100)."""
    score = 0.0
    factors: List[str] = []
    if card_compromise:
        score += 30.0
        factors.append("card-data-compromise")
    for reason in terminal_verdict.reasons:
        score += 20.0
        factors.append(reason)
    for reason in customer_verdict.reasons:
        score += 20.0
        factors.append(reason)
    if not operation.stock_inventory_verified:
        score += 15.0
        factors.append("inventory-unverified")
    if not operation.return_refund_controlled:
        score += 10.0
        factors.append("refund-uncontrolled")
    score = min(score, 100.0)
    if score >= 70.0:
        level = "critical"
    elif score >= 40.0:
        level = "high"
    elif score >= 20.0:
        level = "medium"
    else:
        level = "low"
    return RetailRisk(score, level, factors)


__all__ = [
    "POSTerminal",
    "CustomerRecord",
    "RetailOperation",
    "RetailError",
    "TerminalVerdict",
    "CustomerVerdict",
    "RetailRisk",
    "check_terminal",
    "check_customer",
    "score_retail_risk",
]
