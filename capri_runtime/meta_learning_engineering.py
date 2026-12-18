"""
S256 — Meta-learning engineering.

Meta-learning engineering governs learning-to-learn systems: task
distribution definition, inner-loop adaptation, outer-loop
optimization, and generalization across tasks. This module models the
engineering posture of a meta-learning config and a meta-learning run,
and a composite meta-learning risk score.

Dependency-free, stdlib-only; deterministic and side-effect free.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


class MetaLearningEngineeringError(Exception):
    """Raised for invalid meta-learning-engineering inputs."""


@dataclass(frozen=True)
class MetaLearningConfig:
    """A meta-learning configuration with its bi-level loop posture."""
    config_id: str
    task_distribution_defined: bool
    inner_loop_configured: bool
    outer_loop_configured: bool
    adaptation_strategy_set: bool


    def __post_init__(self) -> None:
        if not self.config_id or not self.config_id.strip():
            raise MetaLearningEngineeringError("MetaLearningConfig requires a config_id")


@dataclass(frozen=True)
class MetaLearningRun:
    """A meta-learning run with its adaptation and generalization posture."""
    run_id: str
    config: MetaLearningConfig
    adaptation_verified: bool
    generalization_verified: bool
    transfer_verified: bool


    def __post_init__(self) -> None:
        if not self.run_id or not self.run_id.strip():
            raise MetaLearningEngineeringError("MetaLearningRun requires a run_id")


@dataclass(frozen=True)
class MetaLearningOperation:
    """A meta-learning operation combining a config and a meta-learning run."""
    operation_id: str
    run: MetaLearningRun
    meta_validation_performed: bool
    overfitting_checked: bool


    def __post_init__(self) -> None:
        if not self.operation_id or not self.operation_id.strip():
            raise MetaLearningEngineeringError("MetaLearningOperation requires an operation_id")


@dataclass(frozen=True)
class MetaLearningConfigVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class MetaLearningRunVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class MetaLearningRisk:
    score: float
    level: str
    factors: List[str] = field(default_factory=list)


def check_config(config: MetaLearningConfig) -> MetaLearningConfigVerdict:
    reasons: List[str] = []
    if not config.task_distribution_defined:
        reasons.append("task-distribution-undefined")
    if not config.inner_loop_configured:
        reasons.append("inner-loop-unconfigured")
    if not config.outer_loop_configured:
        reasons.append("outer-loop-unconfigured")
    if not config.adaptation_strategy_set:
        reasons.append("adaptation-unset")
    return MetaLearningConfigVerdict(not reasons, reasons)


def check_run(run: MetaLearningRun) -> MetaLearningRunVerdict:
    reasons: List[str] = []
    if not run.adaptation_verified:
        reasons.append("adaptation-unverified")
    if not run.generalization_verified:
        reasons.append("generalization-unverified")
    if not run.transfer_verified:
        reasons.append("transfer-unverified")
    return MetaLearningRunVerdict(not reasons, reasons)


def score_meta_learning_risk(
    operation: MetaLearningOperation, config_verdict: MetaLearningConfigVerdict,
    run_verdict: MetaLearningRunVerdict, adaptation_failure: bool = False,
) -> MetaLearningRisk:
    """Score a meta-learning operation's engineering risk (0-100)."""
    score = 0.0
    factors: List[str] = []
    if adaptation_failure:
        score += 30.0
        factors.append("adaptation-failure")
    for reason in config_verdict.reasons:
        score += 20.0
        factors.append(reason)
    for reason in run_verdict.reasons:
        score += 20.0
        factors.append(reason)
    if not operation.meta_validation_performed:
        score += 15.0
        factors.append("meta-validation-unperformed")
    if not operation.overfitting_checked:
        score += 10.0
        factors.append("overfitting-unchecked")
    score = min(score, 100.0)
    if score >= 70.0:
        level = "critical"
    elif score >= 40.0:
        level = "high"
    elif score >= 20.0:
        level = "medium"
    else:
        level = "low"
    return MetaLearningRisk(score, level, factors)


__all__ = [
    "MetaLearningConfig",
    "MetaLearningRun",
    "MetaLearningOperation",
    "MetaLearningEngineeringError",
    "MetaLearningConfigVerdict",
    "MetaLearningRunVerdict",
    "MetaLearningRisk",
    "check_config",
    "check_run",
    "score_meta_learning_risk",
]
