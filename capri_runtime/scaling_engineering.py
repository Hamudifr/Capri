"""
S239 — Neural scaling engineering.

Neural scaling engineering governs the empirical laws and tradeoffs
that drive model capability: parameter scale, data scale, compute
budget, the scaling-law relationship between them, and the
experiment that validates a scaling trajectory. This module models the
engineering posture of a scaling config and a scaling experiment, and
a composite scaling risk score.

Dependency-free, stdlib-only; deterministic and side-effect free.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


class ScalingEngineeringError(Exception):
    """Raised for invalid scaling-engineering inputs."""


@dataclass(frozen=True)
class ScalingConfig:
    """A scaling configuration with its budget and law posture."""
    config_id: str
    parameter_budget_set: bool
    data_budget_set: bool
    compute_budget_set: bool
    scaling_law_fit: bool


    def __post_init__(self) -> None:
        if not self.config_id or not self.config_id.strip():
            raise ScalingEngineeringError("ScalingConfig requires a config_id")


@dataclass(frozen=True)
class ScalingExperiment:
    """A scaling experiment with its measurement and extrapolation posture."""
    experiment_id: str
    baseline_established: bool
    scaling_curve_measured: bool
    extrapolation_validated: bool
    diminishing_returns_checked: bool


    def __post_init__(self) -> None:
        if not self.experiment_id or not self.experiment_id.strip():
            raise ScalingEngineeringError("ScalingExperiment requires an experiment_id")


@dataclass(frozen=True)
class ScalingOperation:
    """A scaling operation combining a config and an experiment."""
    operation_id: str
    config: ScalingConfig
    experiment: ScalingExperiment
    cost_accounted: bool
    trajectory_documented: bool


    def __post_init__(self) -> None:
        if not self.operation_id or not self.operation_id.strip():
            raise ScalingEngineeringError("ScalingOperation requires an operation_id")


@dataclass(frozen=True)
class ConfigVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class ExperimentVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class ScalingRisk:
    score: float
    level: str
    factors: List[str] = field(default_factory=list)


def check_config(config: ScalingConfig) -> ConfigVerdict:
    reasons: List[str] = []
    if not config.parameter_budget_set:
        reasons.append("parameter-budget-unset")
    if not config.data_budget_set:
        reasons.append("data-budget-unset")
    if not config.compute_budget_set:
        reasons.append("compute-budget-unset")
    if not config.scaling_law_fit:
        reasons.append("scaling-law-unfit")
    return ConfigVerdict(not reasons, reasons)


def check_experiment(experiment: ScalingExperiment) -> ExperimentVerdict:
    reasons: List[str] = []
    if not experiment.baseline_established:
        reasons.append("baseline-unestablished")
    if not experiment.scaling_curve_measured:
        reasons.append("curve-unmeasured")
    if not experiment.extrapolation_validated:
        reasons.append("extrapolation-unvalidated")
    if not experiment.diminishing_returns_checked:
        reasons.append("diminishing-returns-unchecked")
    return ExperimentVerdict(not reasons, reasons)


def score_scaling_risk(
    operation: ScalingOperation, config_verdict: ConfigVerdict,
    experiment_verdict: ExperimentVerdict, broken_scaling: bool = False,
) -> ScalingRisk:
    """Score a scaling operation's engineering risk (0-100)."""
    score = 0.0
    factors: List[str] = []
    if broken_scaling:
        score += 30.0
        factors.append("scaling-broken")
    for reason in config_verdict.reasons:
        score += 20.0
        factors.append(reason)
    for reason in experiment_verdict.reasons:
        score += 20.0
        factors.append(reason)
    if not operation.cost_accounted:
        score += 15.0
        factors.append("cost-unaccounted")
    if not operation.trajectory_documented:
        score += 10.0
        factors.append("trajectory-undocumented")
    score = min(score, 100.0)
    if score >= 70.0:
        level = "critical"
    elif score >= 40.0:
        level = "high"
    elif score >= 20.0:
        level = "medium"
    else:
        level = "low"
    return ScalingRisk(score, level, factors)


__all__ = [
    "ScalingConfig",
    "ScalingExperiment",
    "ScalingOperation",
    "ScalingEngineeringError",
    "ConfigVerdict",
    "ExperimentVerdict",
    "ScalingRisk",
    "check_config",
    "check_experiment",
    "score_scaling_risk",
]
