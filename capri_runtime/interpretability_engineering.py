"""
S232 — Model interpretability and explainability engineering.

Interpretability engineering produces faithful, stable explanations of
a model's decisions: feature attribution, explanation fidelity,
stability, and coverage. This module models the engineering posture of
an explanation config and an explanation report, and a composite
interpretability risk score.

Dependency-free, stdlib-only; deterministic and side-effect free.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


class InterpretabilityError(Exception):
    """Raised for invalid interpretability-engineering inputs."""


@dataclass(frozen=True)
class ExplanationConfig:
    """An explanation configuration with its method and posture."""
    config_id: str
    method_selected: bool
    coverage_configured: bool
    stability_configured: bool
    fidelity_configured: bool


    def __post_init__(self) -> None:
        if not self.config_id or not self.config_id.strip():
            raise InterpretabilityError("ExplanationConfig requires a config_id")


@dataclass(frozen=True)
class ExplanationReport:
    """An explanation report with its verification posture."""
    report_id: str
    explanation_present: bool
    feature_mapped: bool
    fidelity_verified: bool
    stability_verified: bool


    def __post_init__(self) -> None:
        if not self.report_id or not self.report_id.strip():
            raise InterpretabilityError("ExplanationReport requires a report_id")


@dataclass(frozen=True)
class InterpretabilityOperation:
    """An interpretability operation combining a config and a report."""
    operation_id: str
    config: ExplanationConfig
    report: ExplanationReport
    faithful: bool
    decision_traceable: bool


    def __post_init__(self) -> None:
        if not self.operation_id or not self.operation_id.strip():
            raise InterpretabilityError("InterpretabilityOperation requires an operation_id")


@dataclass(frozen=True)
class ConfigVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class ReportVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class InterpretabilityRisk:
    score: float
    level: str
    factors: List[str] = field(default_factory=list)


def check_config(config: ExplanationConfig) -> ConfigVerdict:
    reasons: List[str] = []
    if not config.method_selected:
        reasons.append("method-unselected")
    if not config.coverage_configured:
        reasons.append("coverage-unconfigured")
    if not config.stability_configured:
        reasons.append("stability-unconfigured")
    if not config.fidelity_configured:
        reasons.append("fidelity-unconfigured")
    return ConfigVerdict(not reasons, reasons)


def check_report(report: ExplanationReport) -> ReportVerdict:
    reasons: List[str] = []
    if not report.explanation_present:
        reasons.append("explanation-missing")
    if not report.feature_mapped:
        reasons.append("feature-unmapped")
    if not report.fidelity_verified:
        reasons.append("fidelity-unverified")
    if not report.stability_verified:
        reasons.append("stability-unverified")
    return ReportVerdict(not reasons, reasons)


def score_interpretability_risk(
    operation: InterpretabilityOperation, config_verdict: ConfigVerdict,
    report_verdict: ReportVerdict, unfaithful: bool = False,
) -> InterpretabilityRisk:
    """Score an interpretability operation's engineering risk (0-100)."""
    score = 0.0
    factors: List[str] = []
    if unfaithful:
        score += 30.0
        factors.append("explanation-unfaithful")
    for reason in config_verdict.reasons:
        score += 20.0
        factors.append(reason)
    for reason in report_verdict.reasons:
        score += 20.0
        factors.append(reason)
    if not operation.faithful:
        score += 15.0
        factors.append("faithfulness-unverified")
    if not operation.decision_traceable:
        score += 10.0
        factors.append("decision-untraceable")
    score = min(score, 100.0)
    if score >= 70.0:
        level = "critical"
    elif score >= 40.0:
        level = "high"
    elif score >= 20.0:
        level = "medium"
    else:
        level = "low"
    return InterpretabilityRisk(score, level, factors)


__all__ = [
    "ExplanationConfig",
    "ExplanationReport",
    "InterpretabilityOperation",
    "InterpretabilityError",
    "ConfigVerdict",
    "ReportVerdict",
    "InterpretabilityRisk",
    "check_config",
    "check_report",
    "score_interpretability_risk",
]
