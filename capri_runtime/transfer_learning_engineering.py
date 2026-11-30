"""
S246 — Transfer-learning engineering.

Transfer-learning engineering adapts a pre-trained model to a new
domain or task: source selection, fine-tuning strategy, domain-gap
handling, and adaptation evaluation. This module models the engineering
posture of a transfer config and a transfer run, and a composite
transfer-learning risk score.

Dependency-free, stdlib-only; deterministic and side-effect free.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


class TransferLearningEngineeringError(Exception):
    """Raised for invalid transfer-learning-engineering inputs."""


@dataclass(frozen=True)
class TransferConfig:
    """A transfer configuration with its source and strategy posture."""
    config_id: str
    source_selected: bool
    target_defined: bool
    finetune_strategy_set: bool
    domain_gap_handled: bool


    def __post_init__(self) -> None:
        if not self.config_id or not self.config_id.strip():
            raise TransferLearningEngineeringError("TransferConfig requires a config_id")


@dataclass(frozen=True)
class TransferRun:
    """A transfer run with its adaptation and evaluation posture."""
    run_id: str
    config: TransferConfig
    adaptation_performed: bool
    target_performance_verified: bool
    negative_transfer_checked: bool


    def __post_init__(self) -> None:
        if not self.run_id or not self.run_id.strip():
            raise TransferLearningEngineeringError("TransferRun requires a run_id")


@dataclass(frozen=True)
class TransferOperation:
    """A transfer operation combining a config and a run."""
    operation_id: str
    run: TransferRun
    source_verified: bool
    adaptation_verified: bool


    def __post_init__(self) -> None:
        if not self.operation_id or not self.operation_id.strip():
            raise TransferLearningEngineeringError("TransferOperation requires an operation_id")


@dataclass(frozen=True)
class TransferConfigVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class TransferRunVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class TransferRisk:
    score: float
    level: str
    factors: List[str] = field(default_factory=list)


def check_config(config: TransferConfig) -> TransferConfigVerdict:
    reasons: List[str] = []
    if not config.source_selected:
        reasons.append("source-unselected")
    if not config.target_defined:
        reasons.append("target-undefined")
    if not config.finetune_strategy_set:
        reasons.append("strategy-unset")
    if not config.domain_gap_handled:
        reasons.append("domain-gap-unhandled")
    return TransferConfigVerdict(not reasons, reasons)


def check_run(run: TransferRun) -> TransferRunVerdict:
    reasons: List[str] = []
    if not run.adaptation_performed:
        reasons.append("adaptation-unperformed")
    if not run.target_performance_verified:
        reasons.append("performance-unverified")
    if not run.negative_transfer_checked:
        reasons.append("negative-transfer-unchecked")
    return TransferRunVerdict(not reasons, reasons)


def score_transfer_risk(
    operation: TransferOperation, config_verdict: TransferConfigVerdict,
    run_verdict: TransferRunVerdict, degradation: bool = False,
) -> TransferRisk:
    """Score a transfer-learning operation's engineering risk (0-100)."""
    score = 0.0
    factors: List[str] = []
    if degradation:
        score += 30.0
        factors.append("performance-degradation")
    for reason in config_verdict.reasons:
        score += 20.0
        factors.append(reason)
    for reason in run_verdict.reasons:
        score += 20.0
        factors.append(reason)
    if not operation.source_verified:
        score += 15.0
        factors.append("source-unverified")
    if not operation.adaptation_verified:
        score += 10.0
        factors.append("adaptation-unverified")
    score = min(score, 100.0)
    if score >= 70.0:
        level = "critical"
    elif score >= 40.0:
        level = "high"
    elif score >= 20.0:
        level = "medium"
    else:
        level = "low"
    return TransferRisk(score, level, factors)


__all__ = [
    "TransferConfig",
    "TransferRun",
    "TransferOperation",
    "TransferLearningEngineeringError",
    "TransferConfigVerdict",
    "TransferRunVerdict",
    "TransferRisk",
    "check_config",
    "check_run",
    "score_transfer_risk",
]
