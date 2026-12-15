"""
S254 — Quantization engineering.

Quantization engineering governs low-precision model compression:
precision selection, calibration, activation quantization, and accuracy
preservation. This module models the engineering posture of a
quantization config and a quantization run, and a composite
quantization risk score.

Dependency-free, stdlib-only; deterministic and side-effect free.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


class QuantizationEngineeringError(Exception):
    """Raised for invalid quantization-engineering inputs."""


@dataclass(frozen=True)
class QuantizationConfig:
    """A quantization configuration with its precision and calibration posture."""
    config_id: str
    precision_selected: bool
    calibration_configured: bool
    activation_quantization_set: bool
    accuracy_target_set: bool


    def __post_init__(self) -> None:
        if not self.config_id or not self.config_id.strip():
            raise QuantizationEngineeringError("QuantizationConfig requires a config_id")


@dataclass(frozen=True)
class QuantizationRun:
    """A quantization run with its application and verification posture."""
    run_id: str
    config: QuantizationConfig
    quantization_applied: bool
    accuracy_verified: bool
    latency_verified: bool


    def __post_init__(self) -> None:
        if not self.run_id or not self.run_id.strip():
            raise QuantizationEngineeringError("QuantizationRun requires a run_id")


@dataclass(frozen=True)
class QuantizationOperation:
    """A quantization operation combining a config and a quantization run."""
    operation_id: str
    run: QuantizationRun
    fallback_checked: bool
    degradation_checked: bool


    def __post_init__(self) -> None:
        if not self.operation_id or not self.operation_id.strip():
            raise QuantizationEngineeringError("QuantizationOperation requires an operation_id")


@dataclass(frozen=True)
class QuantizationConfigVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class QuantizationRunVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class QuantizationRisk:
    score: float
    level: str
    factors: List[str] = field(default_factory=list)


def check_config(config: QuantizationConfig) -> QuantizationConfigVerdict:
    reasons: List[str] = []
    if not config.precision_selected:
        reasons.append("precision-unselected")
    if not config.calibration_configured:
        reasons.append("calibration-unconfigured")
    if not config.activation_quantization_set:
        reasons.append("activation-quantization-unset")
    if not config.accuracy_target_set:
        reasons.append("accuracy-target-unset")
    return QuantizationConfigVerdict(not reasons, reasons)


def check_run(run: QuantizationRun) -> QuantizationRunVerdict:
    reasons: List[str] = []
    if not run.quantization_applied:
        reasons.append("quantization-unapplied")
    if not run.accuracy_verified:
        reasons.append("accuracy-unverified")
    if not run.latency_verified:
        reasons.append("latency-unverified")
    return QuantizationRunVerdict(not reasons, reasons)


def score_quantization_risk(
    operation: QuantizationOperation, config_verdict: QuantizationConfigVerdict,
    run_verdict: QuantizationRunVerdict, accuracy_failure: bool = False,
) -> QuantizationRisk:
    """Score a quantization operation's engineering risk (0-100)."""
    score = 0.0
    factors: List[str] = []
    if accuracy_failure:
        score += 30.0
        factors.append("accuracy-failure")
    for reason in config_verdict.reasons:
        score += 20.0
        factors.append(reason)
    for reason in run_verdict.reasons:
        score += 20.0
        factors.append(reason)
    if not operation.fallback_checked:
        score += 15.0
        factors.append("fallback-unchecked")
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
    return QuantizationRisk(score, level, factors)


__all__ = [
    "QuantizationConfig",
    "QuantizationRun",
    "QuantizationOperation",
    "QuantizationEngineeringError",
    "QuantizationConfigVerdict",
    "QuantizationRunVerdict",
    "QuantizationRisk",
    "check_config",
    "check_run",
    "score_quantization_risk",
]
