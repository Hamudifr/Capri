"""
S253 — Diffusion-model engineering.

Diffusion-model engineering governs iterative denoising generative models:
noise schedule, denoising steps, sampling strategy, and guidance. This
module models the engineering posture of a diffusion config and a
diffusion run, and a composite diffusion risk score.

Dependency-free, stdlib-only; deterministic and side-effect free.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


class DiffusionEngineeringError(Exception):
    """Raised for invalid diffusion-engineering inputs."""


@dataclass(frozen=True)
class DiffusionConfig:
    """A diffusion configuration with its denoising and sampling posture."""
    config_id: str
    noise_schedule_set: bool
    denoising_steps_configured: bool
    sampling_strategy_set: bool
    guidance_configured: bool


    def __post_init__(self) -> None:
        if not self.config_id or not self.config_id.strip():
            raise DiffusionEngineeringError("DiffusionConfig requires a config_id")


@dataclass(frozen=True)
class DiffusionRun:
    """A diffusion run with its execution and verification posture."""
    run_id: str
    config: DiffusionConfig
    denoising_executed: bool
    sampling_verified: bool
    generation_checked: bool


    def __post_init__(self) -> None:
        if not self.run_id or not self.run_id.strip():
            raise DiffusionEngineeringError("DiffusionRun requires a run_id")


@dataclass(frozen=True)
class DiffusionOperation:
    """A diffusion operation combining a config and a diffusion run."""
    operation_id: str
    run: DiffusionRun
    guidance_verified: bool
    quality_evaluated: bool


    def __post_init__(self) -> None:
        if not self.operation_id or not self.operation_id.strip():
            raise DiffusionEngineeringError("DiffusionOperation requires an operation_id")


@dataclass(frozen=True)
class DiffusionConfigVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class DiffusionRunVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class DiffusionRisk:
    score: float
    level: str
    factors: List[str] = field(default_factory=list)


def check_config(config: DiffusionConfig) -> DiffusionConfigVerdict:
    reasons: List[str] = []
    if not config.noise_schedule_set:
        reasons.append("noise-schedule-unset")
    if not config.denoising_steps_configured:
        reasons.append("steps-unconfigured")
    if not config.sampling_strategy_set:
        reasons.append("sampling-unset")
    if not config.guidance_configured:
        reasons.append("guidance-unconfigured")
    return DiffusionConfigVerdict(not reasons, reasons)


def check_run(run: DiffusionRun) -> DiffusionRunVerdict:
    reasons: List[str] = []
    if not run.denoising_executed:
        reasons.append("denoising-unexecuted")
    if not run.sampling_verified:
        reasons.append("sampling-unverified")
    if not run.generation_checked:
        reasons.append("generation-unchecked")
    return DiffusionRunVerdict(not reasons, reasons)


def score_diffusion_risk(
    operation: DiffusionOperation, config_verdict: DiffusionConfigVerdict,
    run_verdict: DiffusionRunVerdict, generation_failure: bool = False,
) -> DiffusionRisk:
    """Score a diffusion operation's engineering risk (0-100)."""
    score = 0.0
    factors: List[str] = []
    if generation_failure:
        score += 30.0
        factors.append("generation-failure")
    for reason in config_verdict.reasons:
        score += 20.0
        factors.append(reason)
    for reason in run_verdict.reasons:
        score += 20.0
        factors.append(reason)
    if not operation.guidance_verified:
        score += 15.0
        factors.append("guidance-unverified")
    if not operation.quality_evaluated:
        score += 10.0
        factors.append("quality-unevaluated")
    score = min(score, 100.0)
    if score >= 70.0:
        level = "critical"
    elif score >= 40.0:
        level = "high"
    elif score >= 20.0:
        level = "medium"
    else:
        level = "low"
    return DiffusionRisk(score, level, factors)


__all__ = [
    "DiffusionConfig",
    "DiffusionRun",
    "DiffusionOperation",
    "DiffusionEngineeringError",
    "DiffusionConfigVerdict",
    "DiffusionRunVerdict",
    "DiffusionRisk",
    "check_config",
    "check_run",
    "score_diffusion_risk",
]
