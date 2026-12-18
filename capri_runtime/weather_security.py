"""
S180 — Weather and meteorological-data security.

Weather forecasts and observational data drive public safety,
agriculture, and aviation decisions, so their accuracy and integrity
are safety-critical. This module models the security posture of a
meteorological data pipeline, the verification surfaces of observation,
transmission, and forecast handling, and a composite weather-security
risk score.

Dependency-free, stdlib-only; deterministic and side-effect free.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


class WeatherError(Exception):
    """Raised for invalid weather-security inputs."""


@dataclass(frozen=True)
class WeatherObservation:
    """A ground or remote weather observation with provenance posture."""
    observation_id: str
    station_identity_verified: bool
    sensor_calibrated: bool
    reading_encrypted: bool
    reading_authenticated: bool


    def __post_init__(self) -> None:
        if not self.observation_id or not self.observation_id.strip():
            raise WeatherError("WeatherObservation requires an observation_id")


@dataclass(frozen=True)
class ForecastRecord:
    """A published forecast derived from observational data."""
    forecast_id: str
    model_source_verified: bool
    data_input_verified: bool
    integrity_checked: bool
    distribution_authenticated: bool


    def __post_init__(self) -> None:
        if not self.forecast_id or not self.forecast_id.strip():
            raise WeatherError("ForecastRecord requires a forecast_id")


@dataclass(frozen=True)
class WeatherOperation:
    """A weather workflow combining observation and forecast pipelines."""
    operation_id: str
    observation: WeatherObservation
    forecast: ForecastRecord
    time_synchronization_verified: bool
    archive_integrity_checked: bool


    def __post_init__(self) -> None:
        if not self.operation_id or not self.operation_id.strip():
            raise WeatherError("WeatherOperation requires an operation_id")


@dataclass(frozen=True)
class ObservationVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class ForecastVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class WeatherRisk:
    score: float
    level: str
    factors: List[str] = field(default_factory=list)


def check_observation(observation: WeatherObservation) -> ObservationVerdict:
    reasons: List[str] = []
    if not observation.station_identity_verified:
        reasons.append("station-unverified")
    if not observation.sensor_calibrated:
        reasons.append("sensor-uncalibrated")
    if not observation.reading_encrypted:
        reasons.append("reading-unencrypted")
    if not observation.reading_authenticated:
        reasons.append("reading-unauthenticated")
    return ObservationVerdict(not reasons, reasons)


def check_forecast(forecast: ForecastRecord) -> ForecastVerdict:
    reasons: List[str] = []
    if not forecast.model_source_verified:
        reasons.append("forecast-model-unverified")
    if not forecast.data_input_verified:
        reasons.append("forecast-inputs-unverified")
    if not forecast.integrity_checked:
        reasons.append("forecast-integrity-unchecked")
    if not forecast.distribution_authenticated:
        reasons.append("forecast-distribution-unauthenticated")
    return ForecastVerdict(not reasons, reasons)


def score_weather_risk(
    operation: WeatherOperation, observation_verdict: ObservationVerdict,
    forecast_verdict: ForecastVerdict, data_tampering: bool = False,
) -> WeatherRisk:
    """Score a weather workflow's security risk (0-100)."""
    score = 0.0
    factors: List[str] = []
    if data_tampering:
        score += 30.0
        factors.append("data-tampering")
    for reason in observation_verdict.reasons:
        score += 20.0
        factors.append(reason)
    for reason in forecast_verdict.reasons:
        score += 20.0
        factors.append(reason)
    if not operation.time_synchronization_verified:
        score += 15.0
        factors.append("time-synchronization-unverified")
    if not operation.archive_integrity_checked:
        score += 10.0
        factors.append("archive-integrity-unchecked")
    score = min(score, 100.0)
    if score >= 70.0:
        level = "critical"
    elif score >= 40.0:
        level = "high"
    elif score >= 20.0:
        level = "medium"
    else:
        level = "low"
    return WeatherRisk(score, level, factors)


__all__ = [
    "WeatherObservation",
    "ForecastRecord",
    "WeatherOperation",
    "WeatherError",
    "ObservationVerdict",
    "ForecastVerdict",
    "WeatherRisk",
    "check_observation",
    "check_forecast",
    "score_weather_risk",
]
