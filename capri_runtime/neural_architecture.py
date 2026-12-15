"""
S228 — Neural-architecture engineering.

Neural-architecture engineering governs the structure of a model: layer
configuration, attention configuration, initialization, regularization,
and the overall architecture specification. This module models the
engineering posture of an architecture operation, the verification
surfaces of a layer config and an attention config, and a composite
neural-architecture risk score.

Dependency-free, stdlib-only; deterministic and side-effect free.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


class NeuralArchitectureError(Exception):
    """Raised for invalid neural-architecture-engineering inputs."""


@dataclass(frozen=True)
class LayerConfig:
    """A layer configuration with its structural posture."""
    layer_id: str
    dimensions_valid: bool
    activation_set: bool
    initialization_verified: bool
    regularization_set: bool


    def __post_init__(self) -> None:
        if not self.layer_id or not self.layer_id.strip():
            raise NeuralArchitectureError("LayerConfig requires a layer_id")


@dataclass(frozen=True)
class AttentionConfig:
    """An attention configuration with its structural posture."""
    config_id: str
    heads_valid: bool
    head_dim_valid: bool
    masking_configured: bool
    dropout_set: bool


    def __post_init__(self) -> None:
        if not self.config_id or not self.config_id.strip():
            raise NeuralArchitectureError("AttentionConfig requires a config_id")


@dataclass(frozen=True)
class ArchitectureSpec:
    """An architecture specification combining a layer and attention config."""
    spec_id: str
    layer: LayerConfig
    attention: AttentionConfig
    depth_bounded: bool
    param_budget_respected: bool


    def __post_init__(self) -> None:
        if not self.spec_id or not self.spec_id.strip():
            raise NeuralArchitectureError("ArchitectureSpec requires a spec_id")


@dataclass(frozen=True)
class LayerVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class AttentionVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class ArchitectureRisk:
    score: float
    level: str
    factors: List[str] = field(default_factory=list)


def check_layer(layer: LayerConfig) -> LayerVerdict:
    reasons: List[str] = []
    if not layer.dimensions_valid:
        reasons.append("dimensions-invalid")
    if not layer.activation_set:
        reasons.append("activation-unset")
    if not layer.initialization_verified:
        reasons.append("initialization-unverified")
    if not layer.regularization_set:
        reasons.append("regularization-unset")
    return LayerVerdict(not reasons, reasons)


def check_attention(attention: AttentionConfig) -> AttentionVerdict:
    reasons: List[str] = []
    if not attention.heads_valid:
        reasons.append("heads-invalid")
    if not attention.head_dim_valid:
        reasons.append("head-dim-invalid")
    if not attention.masking_configured:
        reasons.append("masking-unconfigured")
    if not attention.dropout_set:
        reasons.append("dropout-unset")
    return AttentionVerdict(not reasons, reasons)


def score_architecture_risk(
    spec: ArchitectureSpec, layer_verdict: LayerVerdict,
    attention_verdict: AttentionVerdict, instability: bool = False,
) -> ArchitectureRisk:
    """Score an architecture specification's engineering risk (0-100)."""
    score = 0.0
    factors: List[str] = []
    if instability:
        score += 30.0
        factors.append("training-instability")
    for reason in layer_verdict.reasons:
        score += 20.0
        factors.append(reason)
    for reason in attention_verdict.reasons:
        score += 20.0
        factors.append(reason)
    if not spec.depth_bounded:
        score += 15.0
        factors.append("depth-unbounded")
    if not spec.param_budget_respected:
        score += 10.0
        factors.append("param-budget-exceeded")
    score = min(score, 100.0)
    if score >= 70.0:
        level = "critical"
    elif score >= 40.0:
        level = "high"
    elif score >= 20.0:
        level = "medium"
    else:
        level = "low"
    return ArchitectureRisk(score, level, factors)


__all__ = [
    "LayerConfig",
    "AttentionConfig",
    "ArchitectureSpec",
    "NeuralArchitectureError",
    "LayerVerdict",
    "AttentionVerdict",
    "ArchitectureRisk",
    "check_layer",
    "check_attention",
    "score_architecture_risk",
]
