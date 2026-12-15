"""Latency-critical systems core (S346).

Deterministic, offline, stdlib-only model of ECC's latency-critical-systems
skill: the metrics and checks for optimizing and verifying latency-sensitive
systems - percentile latency, freshness age, queue depth, and SLO budgets.

The buildable core is the arithmetic and the status decisions:

* **percentile** computes a percentile of a latency series with linear
  interpolation, and **latency_stats** returns p50/p95/p99 plus mean/min/max;
* **freshness** compares a datum's age against a freshness budget;
* **queue** classifies queue depth against a high-watermark into an
  ok/warning/critical backpressure status;
* **SLO** checks whether p95 latency meets a budget;
* **latency_report** combines the latency, freshness, queue, and SLO checks into
  a single health view.
"""

from __future__ import annotations

import math
import statistics
from dataclasses import dataclass
from typing import Optional, Sequence

__all__ = [
    "LatencyError",
    "percentile",
    "LatencyStats",
    "latency_stats",
    "freshness_age",
    "check_freshness",
    "QueueStatus",
    "queue_status",
    "SLOResult",
    "slo_check",
    "LatencyReport",
    "latency_report",
]


class LatencyError(Exception):
    """Raised when a latency calculation is invalid or degenerate."""


def percentile(values: Sequence[float], p: float) -> float:
    """Return the p-th percentile (0-100) using linear interpolation.

    Matches the standard "linear" method: the sorted value at rank
    ``p/100 * (n - 1)``, interpolating between neighbors.
    """
    if not 0.0 <= p <= 100.0:
        raise LatencyError(f"percentile p must be in [0, 100], got {p}")
    data = sorted(values)
    n = len(data)
    if n == 0:
        raise LatencyError("cannot compute a percentile of an empty series")
    if n == 1:
        return float(data[0])
    rank = (p / 100.0) * (n - 1)
    lower = math.floor(rank)
    upper = math.ceil(rank)
    if lower == upper:
        return float(data[int(rank)])
    frac = rank - lower
    return float(data[lower] + frac * (data[upper] - data[lower]))


@dataclass(frozen=True)
class LatencyStats:
    """Latency summary for a series."""

    count: int
    minimum: float
    mean: float
    p50: float
    p95: float
    p99: float
    maximum: float


def latency_stats(values: Sequence[float]) -> LatencyStats:
    """Compute the full latency summary (p50/p95/p99 plus mean/min/max)."""
    if not values:
        raise LatencyError("latency series must not be empty")
    if any(v < 0 for v in values):
        raise LatencyError("latency values must be non-negative")
    return LatencyStats(
        count=len(values),
        minimum=float(min(values)),
        mean=statistics.fmean(values),
        p50=percentile(values, 50),
        p95=percentile(values, 95),
        p99=percentile(values, 99),
        maximum=float(max(values)),
    )


def freshness_age(observed: float, now: float) -> float:
    """Age of a datum: ``now - observed`` (non-negative if ``now >= observed``)."""
    return now - observed


def check_freshness(age: float, max_age: float) -> bool:
    """Return True if ``age`` is within the freshness budget ``max_age``."""
    if max_age < 0:
        raise LatencyError("freshness budget must be non-negative")
    return age <= max_age


@dataclass(frozen=True)
class QueueStatus:
    """Backpressure classification for a queue depth."""

    depth: int
    high_watermark: int
    status: str  # "ok", "warning", or "critical"


def queue_status(depth: int, high_watermark: int) -> QueueStatus:
    """Classify queue depth against a high-watermark.

    At or above the high-watermark the queue is ``critical`` (backpressure);
    at or above 70% of it it is ``warning``; otherwise ``ok``.
    """
    if depth < 0:
        raise LatencyError("queue depth must be non-negative")
    if high_watermark <= 0:
        raise LatencyError("high-watermark must be positive")
    if depth >= high_watermark:
        status = "critical"
    elif depth >= 0.7 * high_watermark:
        status = "warning"
    else:
        status = "ok"
    return QueueStatus(depth=depth, high_watermark=high_watermark, status=status)


@dataclass(frozen=True)
class SLOResult:
    """Result of checking p95 latency against an SLO budget."""

    p95: float
    budget: float
    met: bool
    margin: float  # budget - p95 (positive when the SLO is met)


def slo_check(p95: float, budget: float) -> SLOResult:
    """Check whether p95 latency meets the SLO budget."""
    if p95 < 0 or budget < 0:
        raise LatencyError("p95 and budget must be non-negative")
    return SLOResult(
        p95=p95,
        budget=budget,
        met=p95 <= budget,
        margin=budget - p95,
    )


@dataclass(frozen=True)
class LatencyReport:
    """Combined health view over latency, freshness, queue, and SLO."""

    stats: LatencyStats
    freshness_ok: bool
    queue: QueueStatus
    slo: SLOResult
    healthy: bool


def latency_report(
    values: Sequence[float],
    p95_budget: float,
    freshness_age_value: float,
    freshness_budget: float,
    queue_depth: int,
    queue_high_watermark: int,
) -> LatencyReport:
    """Build a combined latency health report.

    The report is ``healthy`` only when the SLO is met, the datum is fresh, and
    the queue is not in a critical backpressure state.
    """
    stats = latency_stats(values)
    slo = slo_check(stats.p95, p95_budget)
    fresh = check_freshness(freshness_age_value, freshness_budget)
    queue = queue_status(queue_depth, queue_high_watermark)
    healthy = slo.met and fresh and queue.status != "critical"
    return LatencyReport(
        stats=stats,
        freshness_ok=fresh,
        queue=queue,
        slo=slo,
        healthy=healthy,
    )
