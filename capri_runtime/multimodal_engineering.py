"""
S249 — Multimodal-model engineering.

Multimodal-model engineering governs models that process and align
multiple modalities (text, image, audio, video): modality encoding,
fusion strategy, cross-modal alignment, and alignment evaluation. This
module models the engineering posture of a multimodal config and a
fusion run, and a composite multimodal risk score.

Dependency-free, stdlib-only; deterministic and side-effect free.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


class MultimodalEngineeringError(Exception):
    """Raised for invalid multimodal-engineering inputs."""


@dataclass(frozen=True)
class MultimodalConfig:
    """A multimodal configuration with its encoding and fusion posture."""
    config_id: str
    modalities_enumerated: bool
    encoders_selected: bool
    fusion_strategy_set: bool
    cross_modal_alignment_set: bool


    def __post_init__(self) -> None:
        if not self.config_id or not self.config_id.strip():
            raise MultimodalEngineeringError("MultimodalConfig requires a config_id")


@dataclass(frozen=True)
class FusionRun:
    """A fusion run with its alignment and evaluation posture."""
    run_id: str
    config: MultimodalConfig
    fusion_verified: bool
    alignment_verified: bool
    modality_dropout_checked: bool


    def __post_init__(self) -> None:
        if not self.run_id or not self.run_id.strip():
            raise MultimodalEngineeringError("FusionRun requires a run_id")


@dataclass(frozen=True)
class MultimodalOperation:
    """A multimodal operation combining a config and a fusion run."""
    operation_id: str
    run: FusionRun
    alignment_evaluated: bool
    modality_coverage_checked: bool


    def __post_init__(self) -> None:
        if not self.operation_id or not self.operation_id.strip():
            raise MultimodalEngineeringError("MultimodalOperation requires an operation_id")


@dataclass(frozen=True)
class MultimodalConfigVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class FusionRunVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class MultimodalRisk:
    score: float
    level: str
    factors: List[str] = field(default_factory=list)


def check_config(config: MultimodalConfig) -> MultimodalConfigVerdict:
    reasons: List[str] = []
    if not config.modalities_enumerated:
        reasons.append("modalities-unenumerated")
    if not config.encoders_selected:
        reasons.append("encoders-unselected")
    if not config.fusion_strategy_set:
        reasons.append("fusion-unset")
    if not config.cross_modal_alignment_set:
        reasons.append("alignment-unset")
    return MultimodalConfigVerdict(not reasons, reasons)


def check_run(run: FusionRun) -> FusionRunVerdict:
    reasons: List[str] = []
    if not run.fusion_verified:
        reasons.append("fusion-unverified")
    if not run.alignment_verified:
        reasons.append("alignment-unverified")
    if not run.modality_dropout_checked:
        reasons.append("modality-dropout-unchecked")
    return FusionRunVerdict(not reasons, reasons)


def score_multimodal_risk(
    operation: MultimodalOperation, config_verdict: MultimodalConfigVerdict,
    run_verdict: FusionRunVerdict, misalignment: bool = False,
) -> MultimodalRisk:
    """Score a multimodal operation's engineering risk (0-100)."""
    score = 0.0
    factors: List[str] = []
    if misalignment:
        score += 30.0
        factors.append("cross-modal-misalignment")
    for reason in config_verdict.reasons:
        score += 20.0
        factors.append(reason)
    for reason in run_verdict.reasons:
        score += 20.0
        factors.append(reason)
    if not operation.alignment_evaluated:
        score += 15.0
        factors.append("alignment-unevaluated")
    if not operation.modality_coverage_checked:
        score += 10.0
        factors.append("coverage-unchecked")
    score = min(score, 100.0)
    if score >= 70.0:
        level = "critical"
    elif score >= 40.0:
        level = "high"
    elif score >= 20.0:
        level = "medium"
    else:
        level = "low"
    return MultimodalRisk(score, level, factors)


__all__ = [
    "MultimodalConfig",
    "FusionRun",
    "MultimodalOperation",
    "MultimodalEngineeringError",
    "MultimodalConfigVerdict",
    "FusionRunVerdict",
    "MultimodalRisk",
    "check_config",
    "check_run",
    "score_multimodal_risk",
]
