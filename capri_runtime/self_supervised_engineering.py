"""
S245 — Self-supervised learning engineering.

Self-supervised learning engineering trains models from the structure
of unlabeled data: objective design, representation learning,
contrastive or predictive targets, and representation evaluation. This
module models the engineering posture of a self-supervised config and
a learning run, and a composite self-supervised risk score.

Dependency-free, stdlib-only; deterministic and side-effect free.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


class SelfSupervisedEngineeringError(Exception):
    """Raised for invalid self-supervised-engineering inputs."""


@dataclass(frozen=True)
class SslConfig:
    """A self-supervised configuration with its objective and data posture."""
    config_id: str
    objective_designed: bool
    unlabeled_data_available: bool
    representation_target_set: bool
    augmentation_configured: bool


    def __post_init__(self) -> None:
        if not self.config_id or not self.config_id.strip():
            raise SelfSupervisedEngineeringError("SslConfig requires a config_id")


@dataclass(frozen=True)
class SslRun:
    """A self-supervised run with its measurement and representation posture."""
    run_id: str
    config: SslConfig
    representation_learned: bool
    objective_verified: bool
    downstream_evaluated: bool


    def __post_init__(self) -> None:
        if not self.run_id or not self.run_id.strip():
            raise SelfSupervisedEngineeringError("SslRun requires a run_id")


@dataclass(frozen=True)
class SelfSupervisedOperation:
    """A self-supervised operation combining a config and a run."""
    operation_id: str
    run: SslRun
    representation_verified: bool
    scale_bounded: bool


    def __post_init__(self) -> None:
        if not self.operation_id or not self.operation_id.strip():
            raise SelfSupervisedEngineeringError("SelfSupervisedOperation requires an operation_id")


@dataclass(frozen=True)
class SslConfigVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class SslRunVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class SelfSupervisedRisk:
    score: float
    level: str
    factors: List[str] = field(default_factory=list)


def check_config(config: SslConfig) -> SslConfigVerdict:
    reasons: List[str] = []
    if not config.objective_designed:
        reasons.append("objective-undesigned")
    if not config.unlabeled_data_available:
        reasons.append("data-unavailable")
    if not config.representation_target_set:
        reasons.append("target-unset")
    if not config.augmentation_configured:
        reasons.append("augmentation-unconfigured")
    return SslConfigVerdict(not reasons, reasons)


def check_run(run: SslRun) -> SslRunVerdict:
    reasons: List[str] = []
    if not run.representation_learned:
        reasons.append("representation-unlearned")
    if not run.objective_verified:
        reasons.append("objective-unverified")
    if not run.downstream_evaluated:
        reasons.append("downstream-unevaluated")
    return SslRunVerdict(not reasons, reasons)


def score_self_supervised_risk(
    operation: SelfSupervisedOperation, config_verdict: SslConfigVerdict,
    run_verdict: SslRunVerdict, degenerate: bool = False,
) -> SelfSupervisedRisk:
    """Score a self-supervised operation's engineering risk (0-100)."""
    score = 0.0
    factors: List[str] = []
    if degenerate:
        score += 30.0
        factors.append("representation-degeneracy")
    for reason in config_verdict.reasons:
        score += 20.0
        factors.append(reason)
    for reason in run_verdict.reasons:
        score += 20.0
        factors.append(reason)
    if not operation.representation_verified:
        score += 15.0
        factors.append("representation-unverified")
    if not operation.scale_bounded:
        score += 10.0
        factors.append("scale-unbounded")
    score = min(score, 100.0)
    if score >= 70.0:
        level = "critical"
    elif score >= 40.0:
        level = "high"
    elif score >= 20.0:
        level = "medium"
    else:
        level = "low"
    return SelfSupervisedRisk(score, level, factors)


__all__ = [
    "SslConfig",
    "SslRun",
    "SelfSupervisedOperation",
    "SelfSupervisedEngineeringError",
    "SslConfigVerdict",
    "SslRunVerdict",
    "SelfSupervisedRisk",
    "check_config",
    "check_run",
    "score_self_supervised_risk",
]
