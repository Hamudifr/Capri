"""
S255 — Time-series engineering.

Time-series engineering governs forecasting pipelines: seasonality
detection, feature engineering, model selection, validation, and drift
monitoring. This module models the engineering posture of a time-series
config and a forecast run, and a composite time-series risk score.

Dependency-free, stdlib-only; deterministic and side-effect free.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


class TimeSeriesEngineeringError(Exception):
    """Raised for invalid time-series-engineering inputs."""


@dataclass(frozen=True)
class TimeSeriesConfig:
    """A time-series configuration with its forecasting posture."""
    config_id: str
    seasonality_detected: bool
    feature_engineering_configured: bool
    model_selected: bool
    validation_configured: bool


    def __post_init__(self) -> None:
        if not self.config_id or not self.config_id.strip():
            raise TimeSeriesEngineeringError("TimeSeriesConfig requires a config_id")


@dataclass(frozen=True)
class TimeSeriesRun:
    """A time-series run with its forecast and verification posture."""
    run_id: str
    config: TimeSeriesConfig
    forecast_verified: bool
    backtest_performed: bool
    drift_checked: bool


    def __post_init__(self) -> None:
        if not self.run_id or not self.run_id.strip():
            raise TimeSeriesEngineeringError("TimeSeriesRun requires a run_id")


@dataclass(frozen=True)
class TimeSeriesOperation:
    """A time-series operation combining a config and a forecast run."""
    operation_id: str
    run: TimeSeriesRun
    horizon_validated: bool
    uncertainty_evaluated: bool


    def __post_init__(self) -> None:
        if not self.operation_id or not self.operation_id.strip():
            raise TimeSeriesEngineeringError("TimeSeriesOperation requires an operation_id")


@dataclass(frozen=True)
class TimeSeriesConfigVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class TimeSeriesRunVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class TimeSeriesRisk:
    score: float
    level: str
    factors: List[str] = field(default_factory=list)


def check_config(config: TimeSeriesConfig) -> TimeSeriesConfigVerdict:
    reasons: List[str] = []
    if not config.seasonality_detected:
        reasons.append("seasonality-undetected")
    if not config.feature_engineering_configured:
        reasons.append("features-unconfigured")
    if not config.model_selected:
        reasons.append("model-unselected")
    if not config.validation_configured:
        reasons.append("validation-unconfigured")
    return TimeSeriesConfigVerdict(not reasons, reasons)


def check_run(run: TimeSeriesRun) -> TimeSeriesRunVerdict:
    reasons: List[str] = []
    if not run.forecast_verified:
        reasons.append("forecast-unverified")
    if not run.backtest_performed:
        reasons.append("backtest-not-performed")
    if not run.drift_checked:
        reasons.append("drift-unchecked")
    return TimeSeriesRunVerdict(not reasons, reasons)


def score_time_series_risk(
    operation: TimeSeriesOperation, config_verdict: TimeSeriesConfigVerdict,
    run_verdict: TimeSeriesRunVerdict, forecast_failure: bool = False,
) -> TimeSeriesRisk:
    """Score a time-series operation's engineering risk (0-100)."""
    score = 0.0
    factors: List[str] = []
    if forecast_failure:
        score += 30.0
        factors.append("forecast-failure")
    for reason in config_verdict.reasons:
        score += 20.0
        factors.append(reason)
    for reason in run_verdict.reasons:
        score += 20.0
        factors.append(reason)
    if not operation.horizon_validated:
        score += 15.0
        factors.append("horizon-unvalidated")
    if not operation.uncertainty_evaluated:
        score += 10.0
        factors.append("uncertainty-unevaluated")
    score = min(score, 100.0)
    if score >= 70.0:
        level = "critical"
    elif score >= 40.0:
        level = "high"
    elif score >= 20.0:
        level = "medium"
    else:
        level = "low"
    return TimeSeriesRisk(score, level, factors)


__all__ = [
    "TimeSeriesConfig",
    "TimeSeriesRun",
    "TimeSeriesOperation",
    "TimeSeriesEngineeringError",
    "TimeSeriesConfigVerdict",
    "TimeSeriesRunVerdict",
    "TimeSeriesRisk",
    "check_config",
    "check_run",
    "score_time_series_risk",
]
