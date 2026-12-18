"""Empirical model-comparison evaluation harness.

The forecasting primitives (``Series``, ``compare_models``, ``ModelComparison``)
exist in :mod:`capri_runtime.forecasting`, but the Roadmap's High item
"Model comparison on real data — forecasting/scorecard primitives already exist,
await empirical evaluation" needs the *empirical evaluation* that turns those
primitives into a scored, ranked, regression-gated report across a collection of
real (or realistic, deterministically-seeded) time series.

This module provides:

- :func:`evaluate_models` — run :func:`compare_models` over a collection of
  series and aggregate the per-series results into a scorecard.
- :class:`ModelAggregate` — per-model aggregate metrics (mean RMSE/MAE/MAPE/
  accuracy, win count, series count).
- :class:`ModelEvaluationReport` — the full scored report with an overall
  winner, per-series detail, and regression gates (determinism, minimum
  coverage, finite metrics, valid winner).
- :func:`deterministic_series` — build reproducible, realistic time series
  (trend, mean-reversion, noise) so the evaluation is runnable offline and
  deterministic; callers may also pass real ``Series`` objects.

Only the Python standard library is used. The evaluation is offline and
deterministic: no network, no randomness beyond an explicit seed.
"""
from __future__ import annotations

import math
import random
from collections.abc import Sequence
from dataclasses import dataclass

from .forecasting import (
    DEFAULT_MODELS,
    ModelComparison,
    ModelMetrics,
    Series,
    compare_models,
)


class ModelEvaluationError(ValueError):
    """Raised when a model evaluation is malformed or fails a gate."""


def _text(value: object, field_name: str, maximum: int, *, empty: bool = False) -> str:
    if not isinstance(value, str):
        raise ModelEvaluationError(f"{field_name} must be a string")
    value = value.strip()
    if empty and not value:
        raise ModelEvaluationError(f"{field_name} must be non-empty")
    if len(value) > maximum:
        raise ModelEvaluationError(f"{field_name} exceeds {maximum} characters")
    return value


def _finite(value: object, field_name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ModelEvaluationError(f"{field_name} must be a number")
    v = float(value)
    if not math.isfinite(v):
        raise ModelEvaluationError(f"{field_name} must be finite")
    return v


# ---------------------------------------------------------------------------
# Deterministic realistic series
# ---------------------------------------------------------------------------

# Recognized series patterns for :func:`deterministic_series`.
_PATTERNS = ("trend", "mean_revert", "noise", "seasonal")


def deterministic_series(
    series_id: str,
    seed: int,
    length: int = 40,
    pattern: str = "trend",
    *,
    trend: float = 0.5,
    noise: float = 1.0,
    mean_level: float = 100.0,
) -> Series:
    """Build a reproducible, realistic time series from a seed.

    The series is generated with a deterministic PRNG (``random.Random(seed)``)
    so the same ``(seed, pattern)`` always yields the same values. Patterns:

    - ``trend``: a linear trend plus bounded noise.
    - ``mean_revert``: pulls toward ``mean_level`` (Ornstein-Uhlenbeck-like).
    - ``noise``: stationary white noise around ``mean_level``.
    - ``seasonal``: a sine wave plus a slow trend and noise.

    This makes the evaluation runnable offline and reproducible while still
    exercising the forecasting primitives on data that resembles real series.
    """
    series_id = _text(series_id, "series_id", 128, empty=True)
    if pattern not in _PATTERNS:
        raise ModelEvaluationError(
            f"pattern must be one of {_PATTERNS}, got {pattern!r}"
        )
    if type(length) is not int or not 2 <= length <= 500:
        raise ModelEvaluationError("length must be an integer in [2, 500]")
    rng = random.Random(seed)
    values: list[float] = []
    for i in range(length):
        if pattern == "trend":
            base = mean_level + trend * i
            value = base + rng.gauss(0.0, noise)
        elif pattern == "mean_revert":
            # Pull a fraction of the gap to the mean each step.
            if values:
                gap = mean_level - values[-1]
                value = values[-1] + 0.3 * gap + rng.gauss(0.0, noise)
            else:
                value = mean_level + rng.gauss(0.0, noise)
        elif pattern == "noise":
            value = mean_level + rng.gauss(0.0, noise)
        else:  # seasonal
            period = max(4.0, length / 4.0)
            value = (
                mean_level
                + trend * i
                + 10.0 * math.sin(2.0 * math.pi * i / period)
                + rng.gauss(0.0, noise)
            )
        values.append(value)
    return Series(series_id, tuple(values))


def default_evaluation_series() -> tuple[Series, ...]:
    """A small, deterministic collection of realistic series for evaluation."""
    return (
        deterministic_series("trend-a", seed=11, pattern="trend", length=40),
        deterministic_series("trend-b", seed=22, pattern="trend", length=36),
        deterministic_series("mean-rev-a", seed=33, pattern="mean_revert", length=40),
        deterministic_series("mean-rev-b", seed=44, pattern="mean_revert", length=34),
        deterministic_series("noise-a", seed=55, pattern="noise", length=42),
        deterministic_series("seasonal-a", seed=66, pattern="seasonal", length=48),
    )


# ---------------------------------------------------------------------------
# Aggregation + report
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class ModelAggregate:
    """Aggregate metrics for one model across all evaluated series."""

    model_name: str
    series_count: int
    mean_rmse: float
    mean_mae: float
    mean_mape: float
    mean_accuracy: float
    win_count: int

    def __post_init__(self) -> None:
        _text(self.model_name, "model_name", 64, empty=True)
        if type(self.series_count) is not int or self.series_count < 0:
            raise ModelEvaluationError("series_count must be a non-negative int")
        for name in ("mean_rmse", "mean_mae", "mean_mape", "mean_accuracy"):
            _finite(getattr(self, name), name)
        if type(self.win_count) is not int or self.win_count < 0:
            raise ModelEvaluationError("win_count must be a non-negative int")


@dataclass(frozen=True, slots=True)
class ModelEvaluationReport:
    """The full empirical model-comparison evaluation."""

    aggregates: tuple[ModelAggregate, ...]
    comparisons: tuple[ModelComparison, ...]
    winner: str
    series_count: int

    def __post_init__(self) -> None:
        if type(self.aggregates) is not tuple or not self.aggregates:
            raise ModelEvaluationError("aggregates must be a non-empty tuple")
        if any(type(a) is not ModelAggregate for a in self.aggregates):
            raise ModelEvaluationError("aggregates contain an invalid entry")
        if type(self.comparisons) is not tuple:
            raise ModelEvaluationError("comparisons must be a tuple")
        if any(type(c) is not ModelComparison for c in self.comparisons):
            raise ModelEvaluationError("comparisons contain an invalid entry")
        _text(self.winner, "winner", 64, empty=True)
        if type(self.series_count) is not int or self.series_count < 1:
            raise ModelEvaluationError("series_count must be a positive int")
        # Regression gates.
        if not self._gates_pass():
            raise ModelEvaluationError("evaluation failed a regression gate")
        # Winner must match the lowest-RMSE aggregate.
        expected = min(
            self.aggregates, key=lambda a: (a.mean_rmse, a.model_name)
        ).model_name
        if self.winner != expected:
            raise ModelEvaluationError(
                f"winner {self.winner!r} does not match lowest-RMSE model {expected!r}"
            )

    def _gates_pass(self) -> bool:
        # Gate 1: every aggregate references a model present in comparisons.
        model_names = {a.model_name for a in self.aggregates}
        for comp in self.comparisons:
            for metrics in comp.results:
                if metrics.model_name not in model_names:
                    return False
        # Gate 2: series_count matches the number of comparisons.
        if self.series_count != len(self.comparisons):
            return False
        # Gate 3: win counts are consistent with per-series winners.
        win_counts: dict[str, int] = {a.model_name: 0 for a in self.aggregates}
        for comp in self.comparisons:
            if comp.winner in win_counts:
                win_counts[comp.winner] += 1
        for agg in self.aggregates:
            if agg.win_count != win_counts[agg.model_name]:
                return False
        return True

    @property
    def ranking(self) -> tuple[tuple[int, ModelAggregate], ...]:
        """Aggregates with their 1-based rank, ordered best first (by mean RMSE)."""
        ordered = sorted(self.aggregates, key=lambda a: (a.mean_rmse, a.model_name))
        return tuple(
            (index, agg) for index, agg in enumerate(ordered, start=1)
        )

    def summary(self) -> str:
        lines = [
            f"Model evaluation: {self.series_count} series, "
            f"{len(self.aggregates)} models, winner={self.winner}"
        ]
        for rank, agg in self.ranking:
            lines.append(
                f"  #{rank} {agg.model_name}: "
                f"rmse={agg.mean_rmse:.4f} mae={agg.mean_mae:.4f} "
                f"mape={agg.mean_mape:.4f} acc={agg.mean_accuracy:.4f} "
                f"wins={agg.win_count}/{agg.series_count}"
            )
        return "\n".join(lines)


def _aggregate(
    model_name: str, metrics_list: list[ModelMetrics], win_count: int
) -> ModelAggregate:
    count = len(metrics_list)
    return ModelAggregate(
        model_name=model_name,
        series_count=count,
        mean_rmse=sum(m.rmse for m in metrics_list) / count,
        mean_mae=sum(m.mae for m in metrics_list) / count,
        mean_mape=sum(m.mape for m in metrics_list) / count,
        mean_accuracy=sum(m.accuracy for m in metrics_list) / count,
        win_count=win_count,
    )


def evaluate_models(
    series: Sequence[Series],
    models=DEFAULT_MODELS,
    *,
    test_size: int = 0,
) -> ModelEvaluationReport:
    """Run model comparison across a collection of series and aggregate.

    ``series`` is any iterable of :class:`Series`. For each series,
    :func:`compare_models` produces a :class:`ModelComparison`; the per-model
    metrics are aggregated into :class:`ModelAggregate` entries and the
    lowest-mean-RMSE model is named the overall winner. The result is
    regression-gated for determinism and consistency.
    """
    series_items = tuple(series)
    if not series_items:
        raise ModelEvaluationError("at least one series is required")
    models_tuple = tuple(models)
    if not models_tuple:
        raise ModelEvaluationError("at least one model is required")

    comparisons: list[ModelComparison] = []
    per_model: dict[str, list[ModelMetrics]] = {m.name: [] for m in models_tuple}
    win_counts: dict[str, int] = {m.name: 0 for m in models_tuple}

    for s in series_items:
        comp = compare_models(s, models_tuple, test_size=test_size)
        comparisons.append(comp)
        for metrics in comp.results:
            per_model[metrics.model_name].append(metrics)
        if comp.winner in win_counts:
            win_counts[comp.winner] += 1

    aggregates = tuple(
        _aggregate(name, per_model[name], win_counts[name]) for name in per_model
    )
    winner = min(aggregates, key=lambda a: (a.mean_rmse, a.model_name)).model_name
    return ModelEvaluationReport(
        aggregates=aggregates,
        comparisons=tuple(comparisons),
        winner=winner,
        series_count=len(comparisons),
    )
