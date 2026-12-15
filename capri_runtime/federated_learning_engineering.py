"""
S247 — Federated-learning engineering.

Federated-learning engineering trains a shared model across decentralized
devices without pooling raw data: client selection, aggregation,
privacy protection, and communication management. This module models the
engineering posture of a federated config and a federated round, and a
composite federated-learning risk score.

Dependency-free, stdlib-only; deterministic and side-effect free.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


class FederatedLearningEngineeringError(Exception):
    """Raised for invalid federated-learning-engineering inputs."""


@dataclass(frozen=True)
class FederatedConfig:
    """A federated configuration with its aggregation and privacy posture."""
    config_id: str
    aggregation_configured: bool
    client_selection_set: bool
    privacy_protection_set: bool
    communication_budget_set: bool


    def __post_init__(self) -> None:
        if not self.config_id or not self.config_id.strip():
            raise FederatedLearningEngineeringError("FederatedConfig requires a config_id")


@dataclass(frozen=True)
class FederatedRound:
    """A federated round with its participation and update posture."""
    round_id: str
    config: FederatedConfig
    clients_participated: bool
    updates_aggregated: bool
    privacy_verified: bool


    def __post_init__(self) -> None:
        if not self.round_id or not self.round_id.strip():
            raise FederatedLearningEngineeringError("FederatedRound requires a round_id")


@dataclass(frozen=True)
class FederatedOperation:
    """A federated operation combining a config and a round."""
    operation_id: str
    round: FederatedRound
    convergence_tracked: bool
    participation_balanced: bool


    def __post_init__(self) -> None:
        if not self.operation_id or not self.operation_id.strip():
            raise FederatedLearningEngineeringError("FederatedOperation requires an operation_id")


@dataclass(frozen=True)
class FederatedConfigVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class FederatedRoundVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class FederatedRisk:
    score: float
    level: str
    factors: List[str] = field(default_factory=list)


def check_config(config: FederatedConfig) -> FederatedConfigVerdict:
    reasons: List[str] = []
    if not config.aggregation_configured:
        reasons.append("aggregation-unconfigured")
    if not config.client_selection_set:
        reasons.append("client-selection-unset")
    if not config.privacy_protection_set:
        reasons.append("privacy-protection-unset")
    if not config.communication_budget_set:
        reasons.append("communication-budget-unset")
    return FederatedConfigVerdict(not reasons, reasons)


def check_round(round: FederatedRound) -> FederatedRoundVerdict:
    reasons: List[str] = []
    if not round.clients_participated:
        reasons.append("participation-absent")
    if not round.updates_aggregated:
        reasons.append("updates-unaggregated")
    if not round.privacy_verified:
        reasons.append("privacy-unverified")
    return FederatedRoundVerdict(not reasons, reasons)


def score_federated_risk(
    operation: FederatedOperation, config_verdict: FederatedConfigVerdict,
    round_verdict: FederatedRoundVerdict, divergence: bool = False,
) -> FederatedRisk:
    """Score a federated-learning operation's engineering risk (0-100)."""
    score = 0.0
    factors: List[str] = []
    if divergence:
        score += 30.0
        factors.append("model-divergence")
    for reason in config_verdict.reasons:
        score += 20.0
        factors.append(reason)
    for reason in round_verdict.reasons:
        score += 20.0
        factors.append(reason)
    if not operation.convergence_tracked:
        score += 15.0
        factors.append("convergence-untracked")
    if not operation.participation_balanced:
        score += 10.0
        factors.append("participation-unbalanced")
    score = min(score, 100.0)
    if score >= 70.0:
        level = "critical"
    elif score >= 40.0:
        level = "high"
    elif score >= 20.0:
        level = "medium"
    else:
        level = "low"
    return FederatedRisk(score, level, factors)


__all__ = [
    "FederatedConfig",
    "FederatedRound",
    "FederatedOperation",
    "FederatedLearningEngineeringError",
    "FederatedConfigVerdict",
    "FederatedRoundVerdict",
    "FederatedRisk",
    "check_config",
    "check_round",
    "score_federated_risk",
]
