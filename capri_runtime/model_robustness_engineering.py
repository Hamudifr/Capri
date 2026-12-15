"""
S238 — Model robustness and uncertainty engineering.

Model robustness engineering governs how well a model holds up under
distribution shift, adversarial perturbation, and out-of-distribution
input, and how reliably it reports uncertainty: calibration,
uncertainty quantification, and stress testing. This module models the
engineering posture of a robustness config and a robustness report,
and a composite robustness risk score.

Dependency-free, stdlib-only; deterministic and side-effect free.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


class RobustnessEngineeringError(Exception):
    """Raised for invalid robustness-engineering inputs."""


@dataclass(frozen=True)
class RobustnessConfig:
    """A robustness configuration with its defense and calibration posture."""
    config_id: str
    adversarial_training_set: bool
    calibration_configured: bool
    uncertainty_quantified: bool
    stress_testing_configured: bool


    def __post_init__(self) -> None:
        if not self.config_id or not self.config_id.strip():
            raise RobustnessEngineeringError("RobustnessConfig requires a config_id")


@dataclass(frozen=True)
class RobustnessReport:
    """A robustness report with its measurement and verification posture."""
    report_id: str
    shift_tested: bool
    adversarial_tested: bool
    calibration_verified: bool
    uncertainty_verified: bool


    def __post_init__(self) -> None:
        if not self.report_id or not self.report_id.strip():
            raise RobustnessEngineeringError("RobustnessReport requires a report_id")


@dataclass(frozen=True)
class RobustnessOperation:
    """A robustness operation combining a config and a report."""
    operation_id: str
    config: RobustnessConfig
    report: RobustnessReport
    confidence_bounded: bool
    failure_modes_documented: bool


    def __post_init__(self) -> None:
        if not self.operation_id or not self.operation_id.strip():
            raise RobustnessEngineeringError("RobustnessOperation requires an operation_id")


@dataclass(frozen=True)
class ConfigVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class ReportVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class RobustnessRisk:
    score: float
    level: str
    factors: List[str] = field(default_factory=list)


def check_config(config: RobustnessConfig) -> ConfigVerdict:
    reasons: List[str] = []
    if not config.adversarial_training_set:
        reasons.append("adversarial-training-unset")
    if not config.calibration_configured:
        reasons.append("calibration-unconfigured")
    if not config.uncertainty_quantified:
        reasons.append("uncertainty-unquantified")
    if not config.stress_testing_configured:
        reasons.append("stress-testing-unconfigured")
    return ConfigVerdict(not reasons, reasons)


def check_report(report: RobustnessReport) -> ReportVerdict:
    reasons: List[str] = []
    if not report.shift_tested:
        reasons.append("shift-untested")
    if not report.adversarial_tested:
        reasons.append("adversarial-untested")
    if not report.calibration_verified:
        reasons.append("calibration-unverified")
    if not report.uncertainty_verified:
        reasons.append("uncertainty-unverified")
    return ReportVerdict(not reasons, reasons)


def score_robustness_risk(
    operation: RobustnessOperation, config_verdict: ConfigVerdict,
    report_verdict: ReportVerdict, miscalibration: bool = False,
) -> RobustnessRisk:
    """Score a robustness operation's engineering risk (0-100)."""
    score = 0.0
    factors: List[str] = []
    if miscalibration:
        score += 30.0
        factors.append("model-miscalibration")
    for reason in config_verdict.reasons:
        score += 20.0
        factors.append(reason)
    for reason in report_verdict.reasons:
        score += 20.0
        factors.append(reason)
    if not operation.confidence_bounded:
        score += 15.0
        factors.append("confidence-unbounded")
    if not operation.failure_modes_documented:
        score += 10.0
        factors.append("failure-modes-undocumented")
    score = min(score, 100.0)
    if score >= 70.0:
        level = "critical"
    elif score >= 40.0:
        level = "high"
    elif score >= 20.0:
        level = "medium"
    else:
        level = "low"
    return RobustnessRisk(score, level, factors)


__all__ = [
    "RobustnessConfig",
    "RobustnessReport",
    "RobustnessOperation",
    "RobustnessEngineeringError",
    "ConfigVerdict",
    "ReportVerdict",
    "RobustnessRisk",
    "check_config",
    "check_report",
    "score_robustness_risk",
]
