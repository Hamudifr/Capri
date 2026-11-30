"""Payment security (S125): card-data modeling, PCI-DSS posture,
tokenization, and payment-fraud detection.

A dependency-free reference model of the payment-security layer,
encoded as tested primitives (stdlib only) so it can be trained
against offline.

Covers:
- Payment instruments: card-data models with storage rules
- Cardholder data: PAN storage checks (masking, tokenization)
- PCI-DSS posture: control-area compliance scoring
- Payment transactions: authorization flow modeling
- Tokenization: payment-token mapping
- Fraud detection: velocity, amount, and MCC-based risk scoring
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field

__all__ = [
    "PaymentSecurityError",
    "PaymentInstrument",
    "PaymentEnvironment",
    "CardDataCheck",
    "check_card_data",
    "PciControlArea",
    "PciPosture",
    "evaluate_pci_posture",
    "PaymentTransaction",
    "AuthorizationVerdict",
    "authorize_transaction",
    "PaymentToken",
    "PaymentTokenVault",
    "FraudVerdict",
    "detect_fraud",
]


class PaymentSecurityError(Exception):
    """Raised on invalid payment-security inputs."""


def _luhn_valid(pan: str) -> bool:
    digits = "".join(ch for ch in pan if ch.isdigit())
    if len(digits) < 12:
        return False
    total = 0
    parity = len(digits) % 2
    for index, ch in enumerate(digits):
        digit = int(ch)
        if index % 2 == parity:
            digit *= 2
            if digit > 9:
                digit -= 9
        total += digit
    return total % 10 == 0


@dataclass
class PaymentInstrument:
    """A payment instrument (card)."""

    pan: str
    holder: str = ""
    mcc: str = "0000"
    stored_plaintext: bool = False

    def __post_init__(self) -> None:
        if not _luhn_valid(self.pan):
            raise PaymentSecurityError(f"invalid PAN: {self.pan}")


@dataclass
class PaymentEnvironment:
    """A payment processing environment."""

    name: str = "payment-env"
    instruments: list[PaymentInstrument] = field(default_factory=list)

    def add(self, instrument: PaymentInstrument) -> None:
        self.instruments.append(instrument)


@dataclass
class CardDataCheck:
    """Result of a card-data storage check."""

    compliant: bool
    reasons: list[str] = field(default_factory=list)


def check_card_data(environment: PaymentEnvironment) -> CardDataCheck:
    """Check cardholder-data storage compliance."""
    reasons: list[str] = []
    for instrument in environment.instruments:
        if instrument.stored_plaintext:
            reasons.append(f"plaintext-pan:{instrument.pan[-4:]}")
    return CardDataCheck(not reasons, reasons)


@dataclass
class PciControlArea:
    """A PCI-DSS control area."""

    name: str
    compliant: bool = False
    weight: float = 1.0


@dataclass
class PciPosture:
    """A PCI-DSS posture assessment."""

    score: float
    level: str
    compliant_areas: int
    failing_areas: int


def evaluate_pci_posture(areas: list[PciControlArea]) -> PciPosture:
    """Evaluate PCI-DSS posture across control areas."""
    if not areas:
        return PciPosture(100.0, "compliant", 0, 0)
    total_weight = sum(a.weight for a in areas)
    passing_weight = sum(a.weight for a in areas if a.compliant)
    score = passing_weight / total_weight * 100.0
    compliant = sum(1 for a in areas if a.compliant)
    failing = len(areas) - compliant
    if score >= 80:
        level = "compliant"
    elif score >= 60:
        level = "at-risk"
    elif score >= 40:
        level = "poor"
    else:
        level = "non-compliant"
    return PciPosture(score, level, compliant, failing)


@dataclass
class PaymentTransaction:
    """A payment transaction."""

    transaction_id: str
    pan: str
    amount: float
    mcc: str = "0000"
    timestamp: float = 0.0
    prior_transactions: int = 0


@dataclass
class AuthorizationVerdict:
    """Result of a transaction authorization check."""

    approved: bool
    reason: str


def authorize_transaction(transaction: PaymentTransaction,
                          daily_limit: float = 5000.0,
                          max_velocity: int = 5
                          ) -> AuthorizationVerdict:
    """Authorize a transaction against limits and velocity."""
    if not _luhn_valid(transaction.pan):
        return AuthorizationVerdict(False, "invalid-pan")
    if transaction.amount <= 0:
        return AuthorizationVerdict(False, "non-positive-amount")
    if transaction.amount > daily_limit:
        return AuthorizationVerdict(False, "amount-over-limit")
    if transaction.prior_transactions >= max_velocity:
        return AuthorizationVerdict(False, "velocity-exceeded")
    return AuthorizationVerdict(True, "approved")


@dataclass
class PaymentToken:
    """A payment token."""

    token: str
    pan_hash: str


@dataclass
class PaymentTokenVault:
    """A payment-token vault."""

    mappings: dict[str, str] = field(default_factory=dict)

    def issue(self, pan: str) -> PaymentToken:
        token = hashlib.sha256(
            f"pay:{pan}".encode()).hexdigest()[:16]
        pan_hash = hashlib.sha256(pan.encode()).hexdigest()
        self.mappings[token] = pan_hash
        return PaymentToken(token, pan_hash)

    def resolve(self, token: str, pan: str) -> bool:
        pan_hash = self.mappings.get(token)
        return pan_hash is not None \
            and pan_hash == hashlib.sha256(pan.encode()).hexdigest()


@dataclass
class FraudVerdict:
    """Result of fraud detection."""

    fraudulent: bool
    score: float
    reasons: list[str] = field(default_factory=list)


def detect_fraud(transaction: PaymentTransaction,
                 velocity_threshold: int = 5,
                 amount_threshold: float = 2000.0
                 ) -> FraudVerdict:
    """Detect payment-fraud indicators."""
    score = 0.0
    reasons: list[str] = []
    if transaction.prior_transactions >= velocity_threshold:
        score += min(transaction.prior_transactions * 8.0, 60.0)
        reasons.append("velocity-spike")
    if transaction.amount >= amount_threshold:
        score += 30.0
        reasons.append("high-amount")
    risky_mcc = {"7995", "6051"}      # gambling, quasi-cash
    if transaction.mcc in risky_mcc:
        score += 30.0
        reasons.append("risky-mcc")
    score = min(score, 100.0)
    return FraudVerdict(score >= 60.0, score, reasons)
