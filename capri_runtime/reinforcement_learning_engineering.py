"""
S241 — Reinforcement-learning engineering.

Reinforcement-learning engineering governs training an agent to
maximize reward through interaction: reward design, environment
modeling, exploration strategy, and policy optimization. This module
models the engineering posture of an RL config and an RL run, and a
composite reinforcement-learning risk score.

Dependency-free, stdlib-only; deterministic and side-effect free.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


class ReinforcementLearningError(Exception):
    """Raised for invalid reinforcement-learning-engineering inputs."""


@dataclass(frozen=True)
class RlConfig:
    """An RL configuration with its reward and exploration posture."""
    config_id: str
    reward_designed: bool
    environment_modeled: bool
    exploration_configured: bool
    policy_optimized: bool


    def __post_init__(self) -> None:
        if not self.config_id or not self.config_id.strip():
            raise ReinforcementLearningError("RlConfig requires a config_id")


@dataclass(frozen=True)
class RlRun:
    """An RL run with its measurement and stability posture."""
    run_id: str
    config: RlConfig
    reward_verified: bool
    stability_verified: bool
    convergence_checked: bool


    def __post_init__(self) -> None:
        if not self.run_id or not self.run_id.strip():
            raise ReinforcementLearningError("RlRun requires a run_id")


@dataclass(frozen=True)
class ReinforcementOperation:
    """A reinforcement-learning operation combining a config and a run."""
    operation_id: str
    run: RlRun
    reward_sparse_guarded: bool
    replay_configured: bool


    def __post_init__(self) -> None:
        if not self.operation_id or not self.operation_id.strip():
            raise ReinforcementLearningError("ReinforcementOperation requires an operation_id")


@dataclass(frozen=True)
class RlConfigVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class RlRunVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class ReinforcementRisk:
    score: float
    level: str
    factors: List[str] = field(default_factory=list)


def check_config(config: RlConfig) -> RlConfigVerdict:
    reasons: List[str] = []
    if not config.reward_designed:
        reasons.append("reward-undesigned")
    if not config.environment_modeled:
        reasons.append("environment-unmodeled")
    if not config.exploration_configured:
        reasons.append("exploration-unconfigured")
    if not config.policy_optimized:
        reasons.append("policy-unoptimized")
    return RlConfigVerdict(not reasons, reasons)


def check_run(run: RlRun) -> RlRunVerdict:
    reasons: List[str] = []
    if not run.reward_verified:
        reasons.append("reward-unverified")
    if not run.stability_verified:
        reasons.append("stability-unverified")
    if not run.convergence_checked:
        reasons.append("convergence-unchecked")
    return RlRunVerdict(not reasons, reasons)


def score_reinforcement_risk(
    operation: ReinforcementOperation, config_verdict: RlConfigVerdict,
    run_verdict: RlRunVerdict, reward_hacking: bool = False,
) -> ReinforcementRisk:
    """Score a reinforcement-learning operation's engineering risk (0-100)."""
    score = 0.0
    factors: List[str] = []
    if reward_hacking:
        score += 30.0
        factors.append("reward-hacking")
    for reason in config_verdict.reasons:
        score += 20.0
        factors.append(reason)
    for reason in run_verdict.reasons:
        score += 20.0
        factors.append(reason)
    if not operation.reward_sparse_guarded:
        score += 15.0
        factors.append("reward-sparse-unguarded")
    if not operation.replay_configured:
        score += 10.0
        factors.append("replay-unconfigured")
    score = min(score, 100.0)
    if score >= 70.0:
        level = "critical"
    elif score >= 40.0:
        level = "high"
    elif score >= 20.0:
        level = "medium"
    else:
        level = "low"
    return ReinforcementRisk(score, level, factors)


__all__ = [
    "RlConfig",
    "RlRun",
    "ReinforcementOperation",
    "ReinforcementLearningError",
    "RlConfigVerdict",
    "RlRunVerdict",
    "ReinforcementRisk",
    "check_config",
    "check_run",
    "score_reinforcement_risk",
]
