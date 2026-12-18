"""
S261 — Model-merging engineering.

Model-merging engineering governs combining trained models into a single
model: member selection, merge strategy, compatibility checking, and
post-merge fine-tuning. This module models the engineering posture of a
merge config and a merge run, and a composite merge risk score.

Dependency-free, stdlib-only; deterministic and side-effect free.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


class ModelMergingEngineeringError(Exception):
    """Raised for invalid model-merging-engineering inputs."""


@dataclass(frozen=True)
class MergeConfig:
    """A merge configuration with its member and strategy posture."""
    config_id: str
    members_selected: bool
    merge_strategy_set: bool
    member_compatibility_checked: bool
    post_merge_finetune_configured: bool


    def __post_init__(self) -> None:
        if not self.config_id or not self.config_id.strip():
            raise ModelMergingEngineeringError("MergeConfig requires a config_id")


@dataclass(frozen=True)
class MergeRun:
    """A merge run with its execution and verification posture."""
    run_id: str
    config: MergeConfig
    merge_executed: bool
    merged_model_verified: bool
    member_contribution_checked: bool


    def __post_init__(self) -> None:
        if not self.run_id or not self.run_id.strip():
            raise ModelMergingEngineeringError("MergeRun requires a run_id")


@dataclass(frozen=True)
class MergeOperation:
    """A merge operation combining a config and a merge run."""
    operation_id: str
    run: MergeRun
    performance_verified: bool
    degradation_checked: bool


    def __post_init__(self) -> None:
        if not self.operation_id or not self.operation_id.strip():
            raise ModelMergingEngineeringError("MergeOperation requires an operation_id")


@dataclass(frozen=True)
class MergeConfigVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class MergeRunVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class MergeRisk:
    score: float
    level: str
    factors: List[str] = field(default_factory=list)


def check_config(config: MergeConfig) -> MergeConfigVerdict:
    reasons: List[str] = []
    if not config.members_selected:
        reasons.append("members-unselected")
    if not config.merge_strategy_set:
        reasons.append("strategy-unset")
    if not config.member_compatibility_checked:
        reasons.append("compatibility-unchecked")
    if not config.post_merge_finetune_configured:
        reasons.append("finetune-unconfigured")
    return MergeConfigVerdict(not reasons, reasons)


def check_run(run: MergeRun) -> MergeRunVerdict:
    reasons: List[str] = []
    if not run.merge_executed:
        reasons.append("merge-unexecuted")
    if not run.merged_model_verified:
        reasons.append("merged-unverified")
    if not run.member_contribution_checked:
        reasons.append("contribution-unchecked")
    return MergeRunVerdict(not reasons, reasons)


def score_merge_risk(
    operation: MergeOperation, config_verdict: MergeConfigVerdict,
    run_verdict: MergeRunVerdict, merge_failure: bool = False,
) -> MergeRisk:
    """Score a merge operation's engineering risk (0-100)."""
    score = 0.0
    factors: List[str] = []
    if merge_failure:
        score += 30.0
        factors.append("merge-failure")
    for reason in config_verdict.reasons:
        score += 20.0
        factors.append(reason)
    for reason in run_verdict.reasons:
        score += 20.0
        factors.append(reason)
    if not operation.performance_verified:
        score += 15.0
        factors.append("performance-unverified")
    if not operation.degradation_checked:
        score += 10.0
        factors.append("degradation-unchecked")
    score = min(score, 100.0)
    if score >= 70.0:
        level = "critical"
    elif score >= 40.0:
        level = "high"
    elif score >= 20.0:
        level = "medium"
    else:
        level = "low"
    return MergeRisk(score, level, factors)


__all__ = [
    "MergeConfig",
    "MergeRun",
    "MergeOperation",
    "ModelMergingEngineeringError",
    "MergeConfigVerdict",
    "MergeRunVerdict",
    "MergeRisk",
    "check_config",
    "check_run",
    "score_merge_risk",
]
