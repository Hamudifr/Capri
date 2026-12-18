"""
S240 — Generative-model engineering.

Generative-model engineering governs how generative models produce
samples and estimate densities: diffusion, autoregressive, latent, and
density configurations, plus sample quality, diversity, and mode
coverage. This module models the engineering posture of a generative
config and a generation operation, and a composite generative risk
score.

Dependency-free, stdlib-only; deterministic and side-effect free.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


class GenerativeEngineeringError(Exception):
    """Raised for invalid generative-engineering inputs."""


@dataclass(frozen=True)
class GenerativeConfig:
    """A generative configuration with its architecture and sampling posture."""
    config_id: str
    architecture_selected: bool
    sampling_configured: bool
    density_estimated: bool
    latent_structure_set: bool


    def __post_init__(self) -> None:
        if not self.config_id or not self.config_id.strip():
            raise GenerativeEngineeringError("GenerativeConfig requires a config_id")


@dataclass(frozen=True)
class GenerationOperation:
    """A generation operation with its quality and coverage posture."""
    operation_id: str
    config: GenerativeConfig
    sample_quality_verified: bool
    diversity_verified: bool
    mode_coverage_checked: bool


    def __post_init__(self) -> None:
        if not self.operation_id or not self.operation_id.strip():
            raise GenerativeEngineeringError("GenerationOperation requires an operation_id")


@dataclass(frozen=True)
class GenerationConfig:
    """A generation-parameter configuration with its inference posture."""
    config_id: str
    steps_configured: bool
    guidance_configured: bool
    seed_controlled: bool
    scheduler_configured: bool


    def __post_init__(self) -> None:
        if not self.config_id or not self.config_id.strip():
            raise GenerativeEngineeringError("GenerationConfig requires a config_id")


@dataclass(frozen=True)
class ConfigVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class OperationVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class GenerativeRisk:
    score: float
    level: str
    factors: List[str] = field(default_factory=list)


def check_config(config: GenerativeConfig) -> ConfigVerdict:
    reasons: List[str] = []
    if not config.architecture_selected:
        reasons.append("architecture-unselected")
    if not config.sampling_configured:
        reasons.append("sampling-unconfigured")
    if not config.density_estimated:
        reasons.append("density-unestimated")
    if not config.latent_structure_set:
        reasons.append("latent-structure-unset")
    return ConfigVerdict(not reasons, reasons)


def check_operation(operation: GenerationOperation) -> OperationVerdict:
    reasons: List[str] = []
    if not operation.sample_quality_verified:
        reasons.append("sample-quality-unverified")
    if not operation.diversity_verified:
        reasons.append("diversity-unverified")
    if not operation.mode_coverage_checked:
        reasons.append("mode-coverage-unchecked")
    return OperationVerdict(not reasons, reasons)


def score_generative_risk(
    operation: GenerationOperation, config_verdict: ConfigVerdict,
    operation_verdict: OperationVerdict, degeneracy: bool = False,
) -> GenerativeRisk:
    """Score a generative operation's engineering risk (0-100)."""
    score = 0.0
    factors: List[str] = []
    if degeneracy:
        score += 30.0
        factors.append("generation-degeneracy")
    for reason in config_verdict.reasons:
        score += 20.0
        factors.append(reason)
    for reason in operation_verdict.reasons:
        score += 20.0
        factors.append(reason)
    if not operation.sample_quality_verified:
        score += 15.0
        factors.append("quality-unverified")
    if not operation.diversity_verified:
        score += 10.0
        factors.append("diversity-unverified")
    score = min(score, 100.0)
    if score >= 70.0:
        level = "critical"
    elif score >= 40.0:
        level = "high"
    elif score >= 20.0:
        level = "medium"
    else:
        level = "low"
    return GenerativeRisk(score, level, factors)


__all__ = [
    "GenerativeConfig",
    "GenerationOperation",
    "GenerationConfig",
    "GenerativeEngineeringError",
    "ConfigVerdict",
    "OperationVerdict",
    "GenerativeRisk",
    "check_config",
    "check_operation",
    "score_generative_risk",
]
