"""
S262 — Curriculum engineering.

Curriculum engineering governs staged training: task sequencing,
difficulty staging, prerequisite ordering, and evaluation checkpoints.
This module models the engineering posture of a curriculum config and
a curriculum run, and a composite curriculum risk score.

Dependency-free, stdlib-only; deterministic and side-effect free.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


class CurriculumEngineeringError(Exception):
    """Raised for invalid curriculum-engineering inputs."""


@dataclass(frozen=True)
class CurriculumConfig:
    """A curriculum configuration with its staged-training posture."""
    config_id: str
    task_sequencing_defined: bool
    difficulty_staged: bool
    prerequisites_ordered: bool
    evaluation_checkpoints_set: bool


    def __post_init__(self) -> None:
        if not self.config_id or not self.config_id.strip():
            raise CurriculumEngineeringError("CurriculumConfig requires a config_id")


@dataclass(frozen=True)
class CurriculumRun:
    """A curriculum run with its stage and progress posture."""
    run_id: str
    config: CurriculumConfig
    stage_completed: bool
    progress_verified: bool
    advancement_checked: bool


    def __post_init__(self) -> None:
        if not self.run_id or not self.run_id.strip():
            raise CurriculumEngineeringError("CurriculumRun requires a run_id")


@dataclass(frozen=True)
class CurriculumOperation:
    """A curriculum operation combining a config and a curriculum run."""
    operation_id: str
    run: CurriculumRun
    sequencing_verified: bool
    stagnation_checked: bool


    def __post_init__(self) -> None:
        if not self.operation_id or not self.operation_id.strip():
            raise CurriculumEngineeringError("CurriculumOperation requires an operation_id")


@dataclass(frozen=True)
class CurriculumConfigVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class CurriculumRunVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class CurriculumRisk:
    score: float
    level: str
    factors: List[str] = field(default_factory=list)


def check_config(config: CurriculumConfig) -> CurriculumConfigVerdict:
    reasons: List[str] = []
    if not config.task_sequencing_defined:
        reasons.append("sequencing-undefined")
    if not config.difficulty_staged:
        reasons.append("difficulty-unstaged")
    if not config.prerequisites_ordered:
        reasons.append("prerequisites-unordered")
    if not config.evaluation_checkpoints_set:
        reasons.append("checkpoints-unset")
    return CurriculumConfigVerdict(not reasons, reasons)


def check_run(run: CurriculumRun) -> CurriculumRunVerdict:
    reasons: List[str] = []
    if not run.stage_completed:
        reasons.append("stage-incomplete")
    if not run.progress_verified:
        reasons.append("progress-unverified")
    if not run.advancement_checked:
        reasons.append("advancement-unchecked")
    return CurriculumRunVerdict(not reasons, reasons)


def score_curriculum_risk(
    operation: CurriculumOperation, config_verdict: CurriculumConfigVerdict,
    run_verdict: CurriculumRunVerdict, curriculum_failure: bool = False,
) -> CurriculumRisk:
    """Score a curriculum operation's engineering risk (0-100)."""
    score = 0.0
    factors: List[str] = []
    if curriculum_failure:
        score += 30.0
        factors.append("curriculum-failure")
    for reason in config_verdict.reasons:
        score += 20.0
        factors.append(reason)
    for reason in run_verdict.reasons:
        score += 20.0
        factors.append(reason)
    if not operation.sequencing_verified:
        score += 15.0
        factors.append("sequencing-unverified")
    if not operation.stagnation_checked:
        score += 10.0
        factors.append("stagnation-unchecked")
    score = min(score, 100.0)
    if score >= 70.0:
        level = "critical"
    elif score >= 40.0:
        level = "high"
    elif score >= 20.0:
        level = "medium"
    else:
        level = "low"
    return CurriculumRisk(score, level, factors)


__all__ = [
    "CurriculumConfig",
    "CurriculumRun",
    "CurriculumOperation",
    "CurriculumEngineeringError",
    "CurriculumConfigVerdict",
    "CurriculumRunVerdict",
    "CurriculumRisk",
    "check_config",
    "check_run",
    "score_curriculum_risk",
]
