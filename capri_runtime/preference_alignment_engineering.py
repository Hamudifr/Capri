"""
S242 — Preference-alignment engineering.

Preference-alignment engineering trains a model to match human or
AI feedback: reward modeling, preference data, alignment algorithms
(RLHF, DPO), and the safety of the alignment loop. This module models
the engineering posture of an alignment config and an alignment run,
and a composite alignment risk score.

Dependency-free, stdlib-only; deterministic and side-effect free.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


class PreferenceAlignmentError(Exception):
    """Raised for invalid preference-alignment-engineering inputs."""


@dataclass(frozen=True)
class AlignmentConfig:
    """An alignment configuration with its data and algorithm posture."""
    config_id: str
    feedback_sourced: bool
    preference_data_verified: bool
    alignment_algorithm_set: bool
    safety_guardrails_set: bool


    def __post_init__(self) -> None:
        if not self.config_id or not self.config_id.strip():
            raise PreferenceAlignmentError("AlignmentConfig requires a config_id")


@dataclass(frozen=True)
class AlignmentRun:
    """An alignment run with its measurement and oversight posture."""
    run_id: str
    config: AlignmentConfig
    reward_model_verified: bool
    preference_consistency_checked: bool
    oversight_active: bool


    def __post_init__(self) -> None:
        if not self.run_id or not self.run_id.strip():
            raise PreferenceAlignmentError("AlignmentRun requires a run_id")


@dataclass(frozen=True)
class AlignmentOperation:
    """An alignment operation combining a config and a run."""
    operation_id: str
    run: AlignmentRun
    distribution_covered: bool
    regressive_checked: bool


    def __post_init__(self) -> None:
        if not self.operation_id or not self.operation_id.strip():
            raise PreferenceAlignmentError("AlignmentOperation requires an operation_id")


@dataclass(frozen=True)
class AlignmentConfigVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class AlignmentRunVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class AlignmentRisk:
    score: float
    level: str
    factors: List[str] = field(default_factory=list)


def check_config(config: AlignmentConfig) -> AlignmentConfigVerdict:
    reasons: List[str] = []
    if not config.feedback_sourced:
        reasons.append("feedback-unsourced")
    if not config.preference_data_verified:
        reasons.append("preference-data-unverified")
    if not config.alignment_algorithm_set:
        reasons.append("alignment-algorithm-unset")
    if not config.safety_guardrails_set:
        reasons.append("safety-guardrails-unset")
    return AlignmentConfigVerdict(not reasons, reasons)


def check_run(run: AlignmentRun) -> AlignmentRunVerdict:
    reasons: List[str] = []
    if not run.reward_model_verified:
        reasons.append("reward-model-unverified")
    if not run.preference_consistency_checked:
        reasons.append("preference-consistency-unchecked")
    if not run.oversight_active:
        reasons.append("oversight-inactive")
    return AlignmentRunVerdict(not reasons, reasons)


def score_alignment_risk(
    operation: AlignmentOperation, config_verdict: AlignmentConfigVerdict,
    run_verdict: AlignmentRunVerdict, misalignment: bool = False,
) -> AlignmentRisk:
    """Score a preference-alignment operation's engineering risk (0-100)."""
    score = 0.0
    factors: List[str] = []
    if misalignment:
        score += 30.0
        factors.append("alignment-misalignment")
    for reason in config_verdict.reasons:
        score += 20.0
        factors.append(reason)
    for reason in run_verdict.reasons:
        score += 20.0
        factors.append(reason)
    if not operation.distribution_covered:
        score += 15.0
        factors.append("distribution-uncovered")
    if not operation.regressive_checked:
        score += 10.0
        factors.append("regression-unchecked")
    score = min(score, 100.0)
    if score >= 70.0:
        level = "critical"
    elif score >= 40.0:
        level = "high"
    elif score >= 20.0:
        level = "medium"
    else:
        level = "low"
    return AlignmentRisk(score, level, factors)


__all__ = [
    "AlignmentConfig",
    "AlignmentRun",
    "AlignmentOperation",
    "PreferenceAlignmentError",
    "AlignmentConfigVerdict",
    "AlignmentRunVerdict",
    "AlignmentRisk",
    "check_config",
    "check_run",
    "score_alignment_risk",
]
