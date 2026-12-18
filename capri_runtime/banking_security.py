"""
S195 — Banking and financial-institution security.

Banks and financial institutions manage deposits, ledgers, clearing,
and customer accounts whose integrity affects monetary trust,
regulatory compliance, and financial stability. This module models the
security posture of a banking operation, the verification surfaces of
account, ledger, and clearing handling, and a composite banking-
security risk score.

Dependency-free, stdlib-only; deterministic and side-effect free.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


class BankingError(Exception):
    """Raised for invalid banking-security inputs."""


@dataclass(frozen=True)
class CustomerAccount:
    """A customer deposit/account with its protection posture."""
    account_id: str
    encryption_at_rest: bool
    access_restricted: bool
    transaction_authenticated: bool
    audit_logged: bool


    def __post_init__(self) -> None:
        if not self.account_id or not self.account_id.strip():
            raise BankingError("CustomerAccount requires an account_id")


@dataclass(frozen=True)
class LedgerEntry:
    """A ledger/clearing entry with its integrity posture."""
    entry_id: str
    entry_integrity_verified: bool
    dual_authorized: bool
    reconciliation_performed: bool
    tamper_evident: bool


    def __post_init__(self) -> None:
        if not self.entry_id or not self.entry_id.strip():
            raise BankingError("LedgerEntry requires an entry_id")


@dataclass(frozen=True)
class BankingOperation:
    """A banking workflow combining an account and a ledger entry."""
    operation_id: str
    account: CustomerAccount
    ledger: LedgerEntry
    fraud_detection_active: bool
    compliance_audited: bool


    def __post_init__(self) -> None:
        if not self.operation_id or not self.operation_id.strip():
            raise BankingError("BankingOperation requires an operation_id")


@dataclass(frozen=True)
class AccountVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class LedgerVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class BankingRisk:
    score: float
    level: str
    factors: List[str] = field(default_factory=list)


def check_account(account: CustomerAccount) -> AccountVerdict:
    reasons: List[str] = []
    if not account.encryption_at_rest:
        reasons.append("account-unencrypted")
    if not account.access_restricted:
        reasons.append("account-access-unrestricted")
    if not account.transaction_authenticated:
        reasons.append("transaction-unauthenticated")
    if not account.audit_logged:
        reasons.append("account-not-audited")
    return AccountVerdict(not reasons, reasons)


def check_ledger(ledger: LedgerEntry) -> LedgerVerdict:
    reasons: List[str] = []
    if not ledger.entry_integrity_verified:
        reasons.append("ledger-integrity-unverified")
    if not ledger.dual_authorized:
        reasons.append("ledger-not-dual-authorized")
    if not ledger.reconciliation_performed:
        reasons.append("ledger-not-reconciled")
    if not ledger.tamper_evident:
        reasons.append("ledger-not-tamper-evident")
    return LedgerVerdict(not reasons, reasons)


def score_banking_risk(
    operation: BankingOperation, account_verdict: AccountVerdict,
    ledger_verdict: LedgerVerdict, fraud: bool = False,
) -> BankingRisk:
    """Score a banking operation's security risk (0-100)."""
    score = 0.0
    factors: List[str] = []
    if fraud:
        score += 30.0
        factors.append("banking-fraud")
    for reason in account_verdict.reasons:
        score += 20.0
        factors.append(reason)
    for reason in ledger_verdict.reasons:
        score += 20.0
        factors.append(reason)
    if not operation.fraud_detection_active:
        score += 15.0
        factors.append("fraud-detection-inactive")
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
    return BankingRisk(score, level, factors)


__all__ = [
    "CustomerAccount",
    "LedgerEntry",
    "BankingOperation",
    "BankingError",
    "AccountVerdict",
    "LedgerVerdict",
    "BankingRisk",
    "check_account",
    "check_ledger",
    "score_banking_risk",
]
