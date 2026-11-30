"""
S248 — Ensemble-method engineering.

Ensemble-method engineering combines multiple models to improve
robustness and accuracy: member selection, combination strategy,
diversity measurement, and ensemble evaluation. This module models the
engineering posture of an ensemble config and an ensemble run, and a
composite ensemble risk score.

Dependency-free, stdlib-only; deterministic and side-effect free.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


class EnsembleEngineeringError(Exception):
    """Raised for invalid ensemble-engineering inputs."""


@dataclass(frozen=True)
class EnsembleConfig:
    """An ensemble configuration with its member and combination posture."""
    config_id: str
    member_models_selected: bool
    combination_strategy_set: bool
    diversity_configured: bool
    member_budget_set: bool


    def __post_init__(self) -> None:
        if not self.config_id or not self.config_id.strip():
            raise EnsembleEngineeringError("EnsembleConfig requires a config_id")


@dataclass(frozen=True)
class EnsembleRun:
    """An ensemble run with its combination and evaluation posture."""
    run_id: str
    config: EnsembleConfig
    members_trained: bool
    combination_verified: bool
    diversity_measured: bool


    def __post_init__(self) -> None:
        if not self.run_id or not self.run_id.strip():
            raise EnsembleEngineeringError("EnsembleRun requires a run_id")


@dataclass(frozen=True)
class EnsembleOperation:
    """An ensemble operation combining a config and a run."""
    operation_id: str
    run: EnsembleRun
    improvement_verified: bool
    failure_isolated: bool


    def __post_init__(self) -> None:
        if not self.operation_id or not self.operation_id.strip():
            raise EnsembleEngineeringError("EnsembleOperation requires an operation_id")


@dataclass(frozen=True)
class EnsembleConfigVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class EnsembleRunVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class EnsembleRisk:
    score: float
    level: str
    factors: List[str] = field(default_factory=list)


def check_config(config: EnsembleConfig) -> EnsembleConfigVerdict:
    reasons: List[str] = []
    if not config.member_models_selected:
        reasons.append("members-unselected")
    if not config.combination_strategy_set:
        reasons.append("combination-unset")
    if not config.diversity_configured:
        reasons.append("diversity-unconfigured")
    if not config.member_budget_set:
        reasons.append("member-budget-unset")
    return EnsembleConfigVerdict(not reasons, reasons)


def check_run(run: EnsembleRun) -> EnsembleRunVerdict:
    reasons: List[str] = []
    if not run.members_trained:
        reasons.append("members-untrained")
    if not run.combination_verified:
        reasons.append("combination-unverified")
    if not run.diversity_measured:
        reasons.append("diversity-unmeasured")
    return EnsembleRunVerdict(not reasons, reasons)


def score_ensemble_risk(
    operation: EnsembleOperation, config_verdict: EnsembleConfigVerdict,
    run_verdict: EnsembleRunVerdict, degeneracy: bool = False,
) -> EnsembleRisk:
    """Score an ensemble operation's engineering risk (0-100)."""
    score = 0.0
    factors: List[str] = []
    if degeneracy:
        score += 30.0
        factors.append("ensemble-degeneracy")
    for reason in config_verdict.reasons:
        score += 20.0
        factors.append(reason)
    for reason in run_verdict.reasons:
        score += 20.0
        factors.append(reason)
    if not operation.improvement_verified:
        score += 15.0
        factors.append("improvement-unverified")
    if not operation.failure_isolated:
        score += 10.0
        factors.append("failure-unisolated")
    score = min(score, 100.0)
    if score >= 70.0:
        level = "critical"
    elif score >= 40.0:
        level = "high"
    elif score >= 20.0:
        level = "medium"
    else:
        level = "low"
    return EnsembleRisk(score, level, factors)


__all__ = [
    "EnsembleConfig",
    "EnsembleRun",
    "EnsembleOperation",
    "EnsembleEngineeringError",
    "EnsembleConfigVerdict",
    "EnsembleRunVerdict",
    "EnsembleRisk",
    "check_config",
    "check_run",
    "score_ensemble_risk",
]
