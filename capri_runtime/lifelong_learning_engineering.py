"""
S231 — Lifelong (continual) learning engineering.

Lifelong learning trains a single model across a stream of tasks
without forgetting prior knowledge: task identity, data replay,
regularization, and cross-task transfer. This module models the
engineering posture of a continual-learning task and a learning
program, and a composite lifelong-learning risk score.

Dependency-free, stdlib-only; deterministic and side-effect free.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


class LifelongError(Exception):
    """Raised for invalid lifelong-learning-engineering inputs."""


@dataclass(frozen=True)
class ContinualTask:
    """A continual-learning task with its identity and data posture."""
    task_id: str
    task_identified: bool
    distribution_represented: bool
    data_available: bool
    memory_budget_set: bool


    def __post_init__(self) -> None:
        if not self.task_id or not self.task_id.strip():
            raise LifelongError("ContinualTask requires a task_id")


@dataclass(frozen=True)
class LearningProgram:
    """A learning program combining a task and its anti-forgetting posture."""
    program_id: str
    task: ContinualTask
    forgetting_guarded: bool
    transfer_enabled: bool
    replay_configured: bool


    def __post_init__(self) -> None:
        if not self.program_id or not self.program_id.strip():
            raise LifelongError("LearningProgram requires a program_id")


@dataclass(frozen=True)
class TaskVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class ProgramVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class LifelongRisk:
    score: float
    level: str
    factors: List[str] = field(default_factory=list)


def check_task(task: ContinualTask) -> TaskVerdict:
    reasons: List[str] = []
    if not task.task_identified:
        reasons.append("task-unidentified")
    if not task.distribution_represented:
        reasons.append("distribution-unrepresented")
    if not task.data_available:
        reasons.append("data-unavailable")
    if not task.memory_budget_set:
        reasons.append("memory-budget-unset")
    return TaskVerdict(not reasons, reasons)


def check_program(program: LearningProgram) -> ProgramVerdict:
    reasons: List[str] = []
    if not program.forgetting_guarded:
        reasons.append("forgetting-unguarded")
    if not program.transfer_enabled:
        reasons.append("transfer-disabled")
    if not program.replay_configured:
        reasons.append("replay-unconfigured")
    return ProgramVerdict(not reasons, reasons)


def score_lifelong_risk(
    program: LearningProgram, task_verdict: TaskVerdict,
    program_verdict: ProgramVerdict, catastrophic_forgetting: bool = False,
) -> LifelongRisk:
    """Score a lifelong-learning program's engineering risk (0-100)."""
    score = 0.0
    factors: List[str] = []
    if catastrophic_forgetting:
        score += 30.0
        factors.append("catastrophic-forgetting")
    for reason in task_verdict.reasons:
        score += 20.0
        factors.append(reason)
    for reason in program_verdict.reasons:
        score += 20.0
        factors.append(reason)
    if not program.forgetting_guarded:
        score += 15.0
        factors.append("forgetting-guard-missing")
    if not program.replay_configured:
        score += 10.0
        factors.append("replay-missing")
    score = min(score, 100.0)
    if score >= 70.0:
        level = "critical"
    elif score >= 40.0:
        level = "high"
    elif score >= 20.0:
        level = "medium"
    else:
        level = "low"
    return LifelongRisk(score, level, factors)


__all__ = [
    "ContinualTask",
    "LearningProgram",
    "LifelongError",
    "TaskVerdict",
    "ProgramVerdict",
    "LifelongRisk",
    "check_task",
    "check_program",
    "score_lifelong_risk",
]
