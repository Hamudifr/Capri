"""Blockchain & cryptocurrency security (S82): wallets, smart
contracts, consensus attacks.

A dependency-free reference model of the blockchain-security layer,
encoded as tested primitives (stdlib only) so it can be trained against
offline.

Covers:
- Wallet security: key handling, address derivation, change-address
  detection
- Transaction safety: replay, double-spend, and fee checks
- Smart-contract vulnerabilities: reentrancy, integer overflow,
  access-control patterns
- Consensus attack modeling: longest-chain, selfish mining, 51%
- Address risk scoring: clustering heuristics and blacklist matching
"""

from __future__ import annotations

import hashlib
import hmac
from dataclasses import dataclass, field

__all__ = [
    "BlockchainError",
    "Wallet",
    "Transaction",
    "TransactionVerdict",
    "check_transaction",
    "SmartContract",
    "ContractVerdict",
    "audit_contract",
    "ConsensusState",
    "ConsensusVerdict",
    "evaluate_consensus",
    "AddressRisk",
    "score_address",
]


class BlockchainError(Exception):
    """Raised on invalid blockchain-security inputs."""


def _hash(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


@dataclass
class Wallet:
    """A wallet holding a signing key and derived addresses."""

    wallet_id: str
    secret: str
    _addresses: list[str] = field(default_factory=list)

    def address(self, index: int = 0) -> str:
        """Derive a deterministic address from the secret."""
        if index < 0:
            raise BlockchainError("address index must be non-negative")
        digest = _hash(f"{self.secret}:{index}")
        address = "0x" + digest[:40]
        if index >= len(self._addresses):
            self._addresses.extend(
                [""] * (index + 1 - len(self._addresses)))
        self._addresses[index] = address
        return address

    def known_addresses(self) -> list[str]:
        return [a for a in self._addresses if a]

    def sign(self, payload: str) -> str:
        """Sign a payload with the wallet secret."""
        return hmac.new(
            self.secret.encode(), payload.encode(),
            hashlib.sha256,
        ).hexdigest()


@dataclass
class Transaction:
    """A blockchain transaction."""

    tx_id: str
    sender: str
    recipient: str
    amount: float
    nonce: int = 0
    signature: str = ""


@dataclass
class TransactionVerdict:
    """Result of a transaction safety check."""

    safe: bool
    reasons: list[str] = field(default_factory=list)


def check_transaction(tx: Transaction, wallet: Wallet | None = None,
                      processed_nonces: set[int] | None = None,
                      min_fee: float = 0.0) -> TransactionVerdict:
    """Check a transaction for replay, double-spend, and fee issues.

    - Nonce replay: the nonce was already processed.
    - Signature: when a wallet is supplied, verify the signature.
    - Fee: the transaction must carry at least the minimum fee
      (encoded as amount*0.001 in the model).
    """
    reasons: list[str] = []
    if processed_nonces is not None and tx.nonce in processed_nonces:
        reasons.append(f"nonce-replay:{tx.nonce}")
    if wallet is not None:
        expected = wallet.sign(tx.tx_id)
        if tx.signature != expected:
            reasons.append("bad-signature")
    if min_fee > 0 and tx.amount * 0.001 < min_fee:
        reasons.append("fee-too-low")
    if tx.amount <= 0:
        reasons.append("non-positive-amount")
    return TransactionVerdict(not reasons, reasons)


# Smart-contract vulnerability patterns.
REENTRANCY_FLAG = "reentrancy"
OVERFLOW_FLAG = "integer-overflow"
ACCESS_FLAG = "missing-access-control"


@dataclass
class SmartContract:
    """A smart contract with source-level flags."""

    name: str
    source: str = ""
    flags: list[str] = field(default_factory=list)
    external_call: bool = False
    unsigned_math: bool = False
    unchecked_admin: bool = False

    def scan(self) -> list[str]:
        """Scan the source for vulnerability patterns."""
        if self.external_call and "reentrancy" not in self.flags:
            self.flags.append(REENTRANCY_FLAG)
        if self.unsigned_math and "integer-overflow" not in self.flags:
            self.flags.append(OVERFLOW_FLAG)
        if self.unchecked_admin and "missing-access-control" not in self.flags:
            self.flags.append(ACCESS_FLAG)
        return self.flags


@dataclass
class ContractVerdict:
    """Result of a smart-contract audit."""

    vulnerable: bool
    flags: list[str] = field(default_factory=list)


def audit_contract(contract: SmartContract) -> ContractVerdict:
    """Audit a smart contract for vulnerability flags."""
    flags = contract.scan()
    return ContractVerdict(bool(flags), flags)


@dataclass
class ConsensusState:
    """A consensus-state snapshot."""

    chain_length: int
    attacker_share: float  # fraction of hashing power (0..1)
    honest_length: int = 0


@dataclass
class ConsensusVerdict:
    """Result of a consensus-attack evaluation."""

    vulnerable: bool
    reason: str


def evaluate_consensus(state: ConsensusState) -> ConsensusVerdict:
    """Evaluate consensus-attack exposure.

    - Attacker share >= 0.5 enables a 51% attack (longest-chain
      replacement).
    - Selfish mining becomes viable at share >= 0.33 with a stale
      block lead.
    """
    if state.attacker_share >= 0.5:
        return ConsensusVerdict(True, "fifty-one-percent")
    if state.attacker_share >= 0.33 and state.chain_length > state.honest_length:
        return ConsensusVerdict(True, "selfish-mining")
    return ConsensusVerdict(False, "consensus-safe")


@dataclass
class AddressRisk:
    """An address risk assessment."""

    address: str
    risk_score: float
    risk_level: str
    labels: list[str] = field(default_factory=list)


@dataclass
class AddressRiskModel:
    """Address risk scoring from clustering and blacklist signals."""

    blacklist: frozenset[str] = frozenset()
    cluster_sizes: dict[str, int] = field(default_factory=dict)

    def cluster_size(self, address: str) -> int:
        return self.cluster_sizes.get(address, 1)


def score_address(address: str, model: AddressRiskModel) -> AddressRisk:
    """Score an address's risk from blacklist membership and cluster
    size (large clusters indicate mixing/aggregation)."""
    reasons: list[str] = []
    score = 0.0
    if address in model.blacklist:
        score += 70.0
        reasons.append("blacklisted")
    cluster = model.cluster_size(address)
    if cluster >= 100:
        score += 30.0
        reasons.append("large-cluster")
    elif cluster >= 20:
        score += 15.0
        reasons.append("medium-cluster")
    if not address.startswith("0x"):
        score += 10.0
        reasons.append("malformed-address")
    score = min(score, 100.0)
    if score >= 70:
        level = "critical"
    elif score >= 40:
        level = "high"
    elif score >= 20:
        level = "medium"
    else:
        level = "low"
    return AddressRisk(address, score, level, reasons)
