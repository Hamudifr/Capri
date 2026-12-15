"""
S260 — Reward-model engineering.

Reward-model engineering governs the reward models behind preference
alignment: preference data preparation, reward-model training, reward
calibration, and reward-hacking defense. This module models the
engineering posture of a reward-model config and a reward-model run,
and a composite reward-model risk score.

Dependency-free, stdlib-only; deterministic and side-effect free.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


class RewardModelEngineeringError(Exception):
    """Raised for invalid reward-model-engineering inputs."""


@dataclass(frozen=True)
class RewardModelConfig:
    """A reward-model configuration with its training and defense posture."""
    config_id: str
    preference_data_prepared: bool
    reward_model_trained: bool
    reward_calibration_configured: bool
    hacking_defense_configured: bool


    def __post_init__(self) -> None:
        if not self.config_id or not self.config_id.strip():
            raise RewardModelEngineeringError("RewardModelConfig requires a config_id")


@dataclass(frozen=True)
class RewardModelRun:
    """A reward-model run with its verification and defense posture."""
    run_id: str
    config: RewardModelConfig
    reward_verified: bool
    hacking_checked: bool
    calibration_verified: bool


    def __post_init__(self) -> None:
        if not self.run_id or not self.run_id.strip():
            raise RewardModelEngineeringError("RewardModelRun requires a run_id")


@dataclass(frozen=True)
class RewardModelOperation:
    """A reward-model operation combining a config and a reward-model run."""
    operation_id: str
    run: RewardModelRun
    generalization_checked: bool
    degeneracy_checked: bool


    def __post_init__(self) -> None:
        if not self.operation_id or not self.operation_id.strip():
            raise RewardModelEngineeringError("RewardModelOperation requires an operation_id")


@dataclass(frozen=True)
class RewardModelConfigVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class RewardModelRunVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class RewardModelRisk:
    score: float
    level: str
    factors: List[str] = field(default_factory=list)


def check_config(config: RewardModelConfig) -> RewardModelConfigVerdict:
    reasons: List[str] = []
    if not config.preference_data_prepared:
        reasons.append("data-unprepared")
    if not config.reward_model_trained:
        reasons.append("model-untrained")
    if not config.reward_calibration_configured:
        reasons.append("calibration-unconfigured")
    if not config.hacking_defense_configured:
        reasons.append("hacking-defense-unconfigured")
    return RewardModelConfigVerdict(not reasons, reasons)


def check_run(run: RewardModelRun) -> RewardModelRunVerdict:
    reasons: List[str] = []
    if not run.reward_verified:
        reasons.append("reward-unverified")
    if not run.hacking_checked:
        reasons.append("hacking-unchecked")
    if not run.calibration_verified:
        reasons.append("calibration-unverified")
    return RewardModelRunVerdict(not reasons, reasons)


def score_reward_model_risk(
    operation: RewardModelOperation, config_verdict: RewardModelConfigVerdict,
    run_verdict: RewardModelRunVerdict, misspecification: bool = False,
) -> RewardModelRisk:
    """Score a reward-model operation's engineering risk (0-100)."""
    score = 0.0
    factors: List[str] = []
    if misspecification:
        score += 30.0
        factors.append("reward-misspecification")
    for reason in config_verdict.reasons:
        score += 20.0
        factors.append(reason)
    for reason in run_verdict.reasons:
        score += 20.0
        factors.append(reason)
    if not operation.generalization_checked:
        score += 15.0
        factors.append("generalization-unchecked")
    if not operation.degeneracy_checked:
        score += 10.0
        factors.append("degeneracy-unchecked")
    score = min(score, 100.0)
    if score >= 70.0:
        level = "critical"
    elif score >= 40.0:
        level = "high"
    elif score >= 20.0:
        level = "medium"
    else:
        level = "low"
    return RewardModelRisk(score, level, factors)


__all__ = [
    "RewardModelConfig",
    "RewardModelRun",
    "RewardModelOperation",
    "RewardModelEngineeringError",
    "RewardModelConfigVerdict",
    "RewardModelRunVerdict",
    "RewardModelRisk",
    "check_config",
    "check_run",
    "score_reward_model_risk",
]
