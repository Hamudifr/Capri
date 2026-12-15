"""
S251 — Computer-vision engineering.

Computer-vision engineering governs models that process visual data:
architecture selection, spatial processing, augmentation, and
visual-task verification. This module models the engineering posture of
a vision config and a vision run, and a composite vision-engineering
risk score.

Dependency-free, stdlib-only; deterministic and side-effect free.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


class ComputerVisionEngineeringError(Exception):
    """Raised for invalid computer-vision-engineering inputs."""


@dataclass(frozen=True)
class VisionConfig:
    """A vision configuration with its architecture and processing posture."""
    config_id: str
    architecture_selected: bool
    spatial_processing_configured: bool
    augmentation_configured: bool
    pretrained_weights_loaded: bool


    def __post_init__(self) -> None:
        if not self.config_id or not self.config_id.strip():
            raise ComputerVisionEngineeringError("VisionConfig requires a config_id")


@dataclass(frozen=True)
class VisionRun:
    """A vision run with its task and quality posture."""
    run_id: str
    config: VisionConfig
    task_verified: bool
    spatial_consistency_checked: bool
    generalization_checked: bool


    def __post_init__(self) -> None:
        if not self.run_id or not self.run_id.strip():
            raise ComputerVisionEngineeringError("VisionRun requires a run_id")


@dataclass(frozen=True)
class VisionOperation:
    """A vision operation combining a config and a run."""
    operation_id: str
    run: VisionRun
    inference_verified: bool
    robustness_checked: bool


    def __post_init__(self) -> None:
        if not self.operation_id or not self.operation_id.strip():
            raise ComputerVisionEngineeringError("VisionOperation requires an operation_id")


@dataclass(frozen=True)
class VisionConfigVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class VisionRunVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class VisionRisk:
    score: float
    level: str
    factors: List[str] = field(default_factory=list)


def check_config(config: VisionConfig) -> VisionConfigVerdict:
    reasons: List[str] = []
    if not config.architecture_selected:
        reasons.append("architecture-unselected")
    if not config.spatial_processing_configured:
        reasons.append("spatial-processing-unconfigured")
    if not config.augmentation_configured:
        reasons.append("augmentation-unconfigured")
    if not config.pretrained_weights_loaded:
        reasons.append("weights-unloaded")
    return VisionConfigVerdict(not reasons, reasons)


def check_run(run: VisionRun) -> VisionRunVerdict:
    reasons: List[str] = []
    if not run.task_verified:
        reasons.append("task-unverified")
    if not run.spatial_consistency_checked:
        reasons.append("spatial-consistency-unchecked")
    if not run.generalization_checked:
        reasons.append("generalization-unchecked")
    return VisionRunVerdict(not reasons, reasons)


def score_vision_risk(
    operation: VisionOperation, config_verdict: VisionConfigVerdict,
    run_verdict: VisionRunVerdict, failure: bool = False,
) -> VisionRisk:
    """Score a vision operation's engineering risk (0-100)."""
    score = 0.0
    factors: List[str] = []
    if failure:
        score += 30.0
        factors.append("vision-failure")
    for reason in config_verdict.reasons:
        score += 20.0
        factors.append(reason)
    for reason in run_verdict.reasons:
        score += 20.0
        factors.append(reason)
    if not operation.inference_verified:
        score += 15.0
        factors.append("inference-unverified")
    if not operation.robustness_checked:
        score += 10.0
        factors.append("robustness-unchecked")
    score = min(score, 100.0)
    if score >= 70.0:
        level = "critical"
    elif score >= 40.0:
        level = "high"
    elif score >= 20.0:
        level = "medium"
    else:
        level = "low"
    return VisionRisk(score, level, factors)


__all__ = [
    "VisionConfig",
    "VisionRun",
    "VisionOperation",
    "ComputerVisionEngineeringError",
    "VisionConfigVerdict",
    "VisionRunVerdict",
    "VisionRisk",
    "check_config",
    "check_run",
    "score_vision_risk",
]
