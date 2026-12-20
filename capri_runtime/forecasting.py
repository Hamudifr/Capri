"""Forecasting models and model comparison on real data.

This is the Roadmap's second High item — "model comparison on real data" —
built on top of the source adapters and fact foundation. It provides a small,
deterministic set of **time-series forecasting models** and a comparison
harness that scores each model against held-out data, so a consumer can pick
the best predictor for a series rather than guessing.

The models are deliberately simple and transparent (stdlib-only, no
external ML dependency):

* :class:`NaiveModel` — the last observed value persists (a strong baseline).
* :class:`MeanModel` — the trailing mean persists.
* :class:`DriftModel` — a constant linear drift (last - first) per step.

Each produces a :class:`Forecast` of point predictions over a horizon.
:func:`compare_models` splits a series into a training window and a test
window, fits each model on the training window, forecasts the test window,
and scores the forecasts with error metrics (MAE, RMSE, MAPE, and a
bounded accuracy). The winner is the model with the lowest RMSE; ties break
on the model's declared name for determinism.

This is model *comparison*, not a trained production forecaster: it measures
which baseline generalizes, with confidence bounded by the measured error.
Deterministic, offline, stdlib-only.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from capri_core.validation import contains_surrogate


class ForecastingError(ValueError):
    """Forecasting input violates the bounded contract."""


_MAX_SERIES = 2000
_MAX_HORIZON = 100


def _text(value: object, field_name: str, maximum: int, *, empty: bool = False) -> str:
    if type(value) is not str or len(value) > maximum or (
        not empty and not value.strip()
    ):
        raise ForecastingError(f"{field_name} is invalid")
    if contains_surrogate(value):
        raise ForecastingError(f"{field_name} contains invalid Unicode")
    return value


def _check_series(series) -> list[float]:
    if type(series) is not tuple or not series:
        raise ForecastingError("series must be a non-empty tuple")
    if len(series) > _MAX_SERIES:
        raise ForecastingError("series exceeds the length limit")
    out: list[float] = []
    for v in series:
        if isinstance(v, bool) or not isinstance(v, (int, float)):
            raise ForecastingError("series values must be numbers")
        out.append(float(v))
    return out


@dataclass(frozen=True, slots=True)
class Series:
    """A labeled time series of numeric observations."""

    series_id: str
    values: tuple[float, ...]

    def __post_init__(self) -> None:
        _text(self.series_id, "series_id", 128)
        # Validate the values in place (values is the tuple field itself).
        _check_series(self.values)

    @property
    def length(self) -> int:
        return len(self.values)


@dataclass(frozen=True, slots=True)
class Forecast:
    """Point predictions produced by a model over a horizon."""

    model_name: str
    predictions: tuple[float, ...]

    def __post_init__(self) -> None:
        _text(self.model_name, "model_name", 64)
        if type(self.predictions) is not tuple:
            raise ForecastingError("predictions must be a tuple")
        if len(self.predictions) > _MAX_HORIZON:
            raise ForecastingError("predictions exceed the horizon limit")
        for p in self.predictions:
            if isinstance(p, bool) or not isinstance(p, (int, float)):
                raise ForecastingError("predictions must be numbers")


@dataclass(frozen=True, slots=True)
class ModelMetrics:
    """Error metrics for a model's forecast against actual values."""

    model_name: str
    mae: float
    rmse: float
    mape: float
    accuracy: float

    def __post_init__(self) -> None:
        _text(self.model_name, "model_name", 64)
        for name in ("mae", "rmse", "mape", "accuracy"):
            v = getattr(self, name)
            if isinstance(v, bool) or not isinstance(v, (int, float)):
                raise ForecastingError(f"{name} must be a number")
            if not math.isfinite(v):
                raise ForecastingError(f"{name} must be finite")


class ForecastModel:
    """Base class for forecasting models."""

    name: str = "base"

    def fit_forecast(self, train: tuple[float, ...], horizon: int) -> Forecast:
        if type(horizon) is not int or not 1 <= horizon <= _MAX_HORIZON:
            raise ForecastingError("horizon must be within bounds")
        return Forecast(self.name, tuple(self._forecast(list(train), horizon)))

    def _forecast(self, train: list[float], horizon: int) -> list[float]:
        raise NotImplementedError


class NaiveModel(ForecastModel):
    """Persist the last observed value."""

    name = "naive"

    def _forecast(self, train: list[float], horizon: int) -> list[float]:
        return [train[-1]] * horizon


class MeanModel(ForecastModel):
    """Persist the trailing mean of the training window."""

    name = "mean"

    def _forecast(self, train: list[float], horizon: int) -> list[float]:
        m = sum(train) / len(train)
        return [m] * horizon


class DriftModel(ForecastModel):
    """Constant linear drift: step = (last - first) / (n - 1)."""

    name = "drift"

    def _forecast(self, train: list[float], horizon: int) -> list[float]:
        n = len(train)
        if n < 2:
            return [train[-1]] * horizon
        step = (train[-1] - train[0]) / (n - 1)
        last = train[-1]
        return [last + step * (i + 1) for i in range(horizon)]


DEFAULT_MODELS: tuple[ForecastModel, ...] = (
    NaiveModel(),
    MeanModel(),
    DriftModel(),
)


def _metrics(model_name: str, actual: list[float], predicted: list[float]) -> ModelMetrics:
    if len(actual) != len(predicted):
        raise ForecastingError("actual and predicted lengths must match")
    n = len(actual)
    if n == 0:
        raise ForecastingError("cannot score an empty window")
    se = 0.0
    ae = 0.0
    ape: list[float] = []
    for a, p in zip(actual, predicted):
        diff = p - a
        se += diff * diff
        ae += abs(diff)
        if a != 0:
            ape.append(abs(diff) / abs(a))
    rmse = math.sqrt(se / n)
    mae = ae / n
    mape = (sum(ape) / len(ape)) if ape else 0.0
    # Bounded accuracy in [0, 1]: 1 when MAE is zero, scaled by series scale.
    scale = max(abs(a) for a in actual) if actual else 0.0
    accuracy = max(0.0, min(1.0, 1.0 - (mae / scale) if scale else (1.0 if mae == 0 else 0.0)))
    return ModelMetrics(model_name, mae, rmse, mape, accuracy)


@dataclass(frozen=True, slots=True)
class ModelComparison:
    """The outcome of comparing models on a series."""

    series_id: str
    test_size: int
    results: tuple[ModelMetrics, ...]
    winner: str

    def __post_init__(self) -> None:
        _text(self.series_id, "series_id", 128)
        if type(self.results) is not tuple or not self.results:
            raise ForecastingError("results must be a non-empty tuple")
        if any(type(r) is not ModelMetrics for r in self.results):
            raise ForecastingError("results contain an invalid entry")
        _text(self.winner, "winner", 64)


def compare_models(
    series: Series,
    models=DEFAULT_MODELS,
    *,
    test_size: int = 0,
) -> ModelComparison:
    """Fit each model on a training window and score it on a held-out window.

    ``test_size`` is the number of trailing observations held out for
    scoring. If 0, the last observation is held out (minimum test window of
    1). The training window must be large enough that at least one model can
    be fit; otherwise the comparison fails closed.
    """
    models = tuple(models)
    if not models or any(not isinstance(m, ForecastModel) for m in models):
        raise ForecastingError("models must be non-empty ForecastModel instances")
    values = list(series.values)
    if len(values) < 2:
        raise ForecastingError("series too short for a train/test split")

    ts = test_size if test_size else 1
    if ts < 1 or ts >= len(values):
        raise ForecastingError("test_size must be between 1 and len(values)-1")
    train = tuple(values[:-ts])
    actual = values[-ts:]

    results: list[ModelMetrics] = []
    for model in models:
        forecast = model.fit_forecast(train, ts)
        results.append(_metrics(model.name, actual, list(forecast.predictions)))

    # Winner: lowest RMSE; ties break on model name for determinism.
    winner = min(results, key=lambda r: (r.rmse, r.model_name)).model_name
    return ModelComparison(series.series_id, ts, tuple(results), winner)


def forecast_all(
    series: Series,
    models=DEFAULT_MODELS,
    *,
    horizon: int = 1,
) -> tuple[Forecast, ...]:
    """Produce a forecast from each model over the full series."""
    models = tuple(models)
    if not models or any(not isinstance(m, ForecastModel) for m in models):
        raise ForecastingError("models must be non-empty ForecastModel instances")
    return tuple(m.fit_forecast(series.values, horizon) for m in models)
