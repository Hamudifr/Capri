"""
S257 — World-model engineering.

World-model engineering governs predictive environment models: dynamics
modeling, simulation configuration, prediction horizon, and prediction
consistency. This module models the engineering posture of a world-model
config and a world-model run, and a composite world-model risk score.

Dependency-free, stdlib-only; deterministic and side-effect free.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


class WorldModelEngineeringError(Exception):
    """Raised for invalid world-model-engineering inputs."""


@dataclass(frozen=True)
class WorldModelConfig:
    """A world-model configuration with its predictive posture."""
    config_id: str
    dynamics_modeled: bool
    simulation_configured: bool
    prediction_horizon_set: bool
    consistency_verified: bool


    def __post_init__(self) -> None:
        if not self.config_id or not self.config_id.strip():
            raise WorldModelEngineeringError("WorldModelConfig requires a config_id")


@dataclass(frozen=True)
class WorldModelRun:
    """A world-model run with its prediction and verification posture."""
    run_id: str
    config: WorldModelConfig
    prediction_verified: bool
    simulation_executed: bool
    consistency_checked: bool


    def __post_init__(self) -> None:
        if not self.run_id or not self.run_id.strip():
            raise WorldModelEngineeringError("WorldModelRun requires a run_id")


@dataclass(frozen=True)
class WorldModelOperation:
    """A world-model operation combining a config and a world-model run."""
    operation_id: str
    run: WorldModelRun
    fidelity_evaluated: bool
    uncertainty_evaluated: bool


    def __post_init__(self) -> None:
        if not self.operation_id or not self.operation_id.strip():
            raise WorldModelEngineeringError("WorldModelOperation requires an operation_id")


@dataclass(frozen=True)
class WorldModelConfigVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class WorldModelRunVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class WorldModelRisk:
    score: float
    level: str
    factors: List[str] = field(default_factory=list)


def check_config(config: WorldModelConfig) -> WorldModelConfigVerdict:
    reasons: List[str] = []
    if not config.dynamics_modeled:
        reasons.append("dynamics-unmodeled")
    if not config.simulation_configured:
        reasons.append("simulation-unconfigured")
    if not config.prediction_horizon_set:
        reasons.append("horizon-unset")
    if not config.consistency_verified:
        reasons.append("consistency-unverified")
    return WorldModelConfigVerdict(not reasons, reasons)


def check_run(run: WorldModelRun) -> WorldModelRunVerdict:
    reasons: List[str] = []
    if not run.prediction_verified:
        reasons.append("prediction-unverified")
    if not run.simulation_executed:
        reasons.append("simulation-unexecuted")
    if not run.consistency_checked:
        reasons.append("consistency-unchecked")
    return WorldModelRunVerdict(not reasons, reasons)


def score_world_model_risk(
    operation: WorldModelOperation, config_verdict: WorldModelConfigVerdict,
    run_verdict: WorldModelRunVerdict, model_failure: bool = False,
) -> WorldModelRisk:
    """Score a world-model operation's engineering risk (0-100)."""
    score = 0.0
    factors: List[str] = []
    if model_failure:
        score += 30.0
        factors.append("model-failure")
    for reason in config_verdict.reasons:
        score += 20.0
        factors.append(reason)
    for reason in run_verdict.reasons:
        score += 20.0
        factors.append(reason)
    if not operation.fidelity_evaluated:
        score += 15.0
        factors.append("fidelity-unevaluated")
    if not operation.uncertainty_evaluated:
        score += 10.0
        factors.append("uncertainty-unevaluated")
    score = min(score, 100.0)
    if score >= 70.0:
        level = "critical"
    elif score >= 40.0:
        level = "high"
    elif score >= 20.0:
        level = "medium"
    else:
        level = "low"
    return WorldModelRisk(score, level, factors)


__all__ = [
    "WorldModelConfig",
    "WorldModelRun",
    "WorldModelOperation",
    "WorldModelEngineeringError",
    "WorldModelConfigVerdict",
    "WorldModelRunVerdict",
    "WorldModelRisk",
    "check_config",
    "check_run",
    "score_world_model_risk",
]
