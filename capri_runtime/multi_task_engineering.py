"""
S263 — Multi-task engineering.

Multi-task engineering governs joint training across tasks: task
selection, shared representation, task balancing, and interference
control. This module models the engineering posture of a multi-task
config and a multi-task run, and a composite multi-task risk score.

Dependency-free, stdlib-only; deterministic and side-effect free.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


class MultiTaskEngineeringError(Exception):
    """Raised for invalid multi-task-engineering inputs."""


@dataclass(frozen=True)
class MultiTaskConfig:
    """A multi-task configuration with its joint-training posture."""
    config_id: str
    tasks_selected: bool
    shared_representation_configured: bool
    task_balancing_configured: bool
    interference_control_configured: bool


    def __post_init__(self) -> None:
        if not self.config_id or not self.config_id.strip():
            raise MultiTaskEngineeringError("MultiTaskConfig requires a config_id")


@dataclass(frozen=True)
class MultiTaskRun:
    """A multi-task run with its training and interference posture."""
    run_id: str
    config: MultiTaskConfig
    tasks_trained: bool
    balancing_verified: bool
    interference_checked: bool


    def __post_init__(self) -> None:
        if not self.run_id or not self.run_id.strip():
            raise MultiTaskEngineeringError("MultiTaskRun requires a run_id")


@dataclass(frozen=True)
class MultiTaskOperation:
    """A multi-task operation combining a config and a multi-task run."""
    operation_id: str
    run: MultiTaskRun
    task_performance_verified: bool
    generalization_checked: bool


    def __post_init__(self) -> None:
        if not self.operation_id or not self.operation_id.strip():
            raise MultiTaskEngineeringError("MultiTaskOperation requires an operation_id")


@dataclass(frozen=True)
class MultiTaskConfigVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class MultiTaskRunVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class MultiTaskRisk:
    score: float
    level: str
    factors: List[str] = field(default_factory=list)


def check_config(config: MultiTaskConfig) -> MultiTaskConfigVerdict:
    reasons: List[str] = []
    if not config.tasks_selected:
        reasons.append("tasks-unselected")
    if not config.shared_representation_configured:
        reasons.append("representation-unconfigured")
    if not config.task_balancing_configured:
        reasons.append("balancing-unconfigured")
    if not config.interference_control_configured:
        reasons.append("interference-unconfigured")
    return MultiTaskConfigVerdict(not reasons, reasons)


def check_run(run: MultiTaskRun) -> MultiTaskRunVerdict:
    reasons: List[str] = []
    if not run.tasks_trained:
        reasons.append("tasks-untrained")
    if not run.balancing_verified:
        reasons.append("balancing-unverified")
    if not run.interference_checked:
        reasons.append("interference-unchecked")
    return MultiTaskRunVerdict(not reasons, reasons)


def score_multi_task_risk(
    operation: MultiTaskOperation, config_verdict: MultiTaskConfigVerdict,
    run_verdict: MultiTaskRunVerdict, task_interference: bool = False,
) -> MultiTaskRisk:
    """Score a multi-task operation's engineering risk (0-100)."""
    score = 0.0
    factors: List[str] = []
    if task_interference:
        score += 30.0
        factors.append("task-interference")
    for reason in config_verdict.reasons:
        score += 20.0
        factors.append(reason)
    for reason in run_verdict.reasons:
        score += 20.0
        factors.append(reason)
    if not operation.task_performance_verified:
        score += 15.0
        factors.append("task-performance-unverified")
    if not operation.generalization_checked:
        score += 10.0
        factors.append("generalization-unchecked")
    score = min(score, 100.0)
    if score >= 70.0:
        level = "critical"
    elif score >= 40.0:
        level = "high"
    elif score >= 20.0:
        level = "medium"
    else:
        level = "low"
    return MultiTaskRisk(score, level, factors)


__all__ = [
    "MultiTaskConfig",
    "MultiTaskRun",
    "MultiTaskOperation",
    "MultiTaskEngineeringError",
    "MultiTaskConfigVerdict",
    "MultiTaskRunVerdict",
    "MultiTaskRisk",
    "check_config",
    "check_run",
    "score_multi_task_risk",
]
