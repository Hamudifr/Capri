"""Host-owned, bounded, deterministic metrics collection.

Grounded in the Notion "AI Capability & Repository Radar" signal "host-owned
observability." Capri runs long-lived host processes (worker supervision,
session stores, connector hubs); observing what they do is necessary, but
unbounded telemetry would grow without limit. This module provides a
**host-owned** metrics collector that records counters, gauges and timers with
**bounded** sample retention and a deterministic, inspectable snapshot.

Design:

- The collector is owned by the host (one per host process), not by the
  observed operations, so telemetry cannot be inflated or tampered with by the
  code being observed.
- Three metric kinds:
  - **counter** — monotonic running total; ``tick()`` adds 1, ``record()`` adds
    a value. Keeps a bounded deque of recent increments for activity history.
  - **gauge** — last recorded value; keeps a bounded deque of recent values.
  - **timer** — bounded deque of duration samples; snapshot exposes
    count/min/max/mean/sum over the retained samples.
- Retention is bounded per metric (``max_samples``); eviction is counted and
  reported, so the collector never grows past its budget.
- Deterministic: an injected ``clock`` (defaulting to a monotonic sequence
  counter) orders samples, so snapshots are reproducible in tests. Thread-safe
  via a lock, since hosts may record from multiple worker threads.

Only the Python standard library is used.
"""
from __future__ import annotations

import threading
from collections import deque
from collections.abc import Callable
from dataclasses import dataclass, field
from enum import Enum


class MetricsError(ValueError):
    """Raised when a metrics operation is malformed."""


class MetricKind(str, Enum):
    COUNTER = "counter"
    GAUGE = "gauge"
    TIMER = "timer"


def _text(value: object, field_name: str, maximum: int, *, empty: bool = False) -> str:
    if not isinstance(value, str):
        raise MetricsError(f"{field_name} must be a string")
    value = value.strip()
    if empty and not value:
        raise MetricsError(f"{field_name} must be non-empty")
    if len(value) > maximum:
        raise MetricsError(f"{field_name} exceeds {maximum} characters")
    return value


def _finite(value: object, field_name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise MetricsError(f"{field_name} must be a number")
    v = float(value)
    if v != v or v in (float("inf"), float("-inf")):  # NaN/inf check
        raise MetricsError(f"{field_name} must be finite")
    return v


@dataclass
class _MetricState:
    kind: MetricKind
    samples: deque[float] = field(default_factory=deque)
    evicted: int = 0
    total: float = 0.0  # counter running total / timer sum
    last: float = 0.0  # gauge last value / timer last sample
    count: int = 0  # total records accepted


@dataclass(frozen=True, slots=True)
class MetricSnapshot:
    """A point-in-time view of one metric."""

    name: str
    kind: MetricKind
    count: int
    total: float
    last: float
    min: float
    max: float
    mean: float
    retained: int
    evicted: int

    def __post_init__(self) -> None:
        _text(self.name, "name", 128, empty=True)
        if not isinstance(self.kind, MetricKind):
            raise MetricsError("kind must be a MetricKind")
        if self.count < 0 or self.evicted < 0 or self.retained < 0:
            raise MetricsError("counts must be non-negative")
        _finite(self.total, "total")
        _finite(self.last, "last")
        _finite(self.min, "min")
        _finite(self.max, "max")
        _finite(self.mean, "mean")


@dataclass(frozen=True, slots=True)
class MetricsReport:
    """A snapshot of the whole collector."""

    collector_id: str
    generated_at: float
    total_recorded: int
    total_evicted: int
    metrics: dict[str, MetricSnapshot]

    def __post_init__(self) -> None:
        _text(self.collector_id, "collector_id", 128, empty=True)
        _finite(self.generated_at, "generated_at")
        if self.total_recorded < 0 or self.total_evicted < 0:
            raise MetricsError("totals must be non-negative")
        if not isinstance(self.metrics, dict):
            raise MetricsError("metrics must be a dict")
        for key, snap in self.metrics.items():
            _text(key, "metrics key", 128, empty=True)
            if type(snap) is not MetricSnapshot:
                raise MetricsError("each metric must be a MetricSnapshot")


class MetricsCollector:
    """A host-owned, bounded metrics collector."""

    def __init__(
        self,
        collector_id: str,
        *,
        max_samples: int = 1000,
        clock: Callable[[], float] | None = None,
    ) -> None:
        _text(collector_id, "collector_id", 128, empty=True)
        if type(max_samples) is not int or max_samples < 1:
            raise MetricsError("max_samples must be a positive integer")
        self._collector_id = collector_id
        self._max_samples = max_samples
        self._clock = clock
        self._lock = threading.RLock()
        self._metrics: dict[str, _MetricState] = {}
        self._seq = 0.0  # monotonic sequence for deterministic ordering
        self._total_recorded = 0

    def _now(self) -> float:
        if self._clock is not None:
            return float(self._clock())
        self._seq += 1.0
        return self._seq

    def register(self, name: str, kind: MetricKind) -> None:
        """Register a metric (or re-register an existing one, unchanged)."""
        _text(name, "name", 128, empty=True)
        if not isinstance(kind, MetricKind):
            raise MetricsError("kind must be a MetricKind")
        with self._lock:
            if name not in self._metrics:
                self._metrics[name] = _MetricState(kind=kind)

    def record(self, name: str, value: float) -> None:
        """Record one observation onto a counter, gauge or timer.

        For a counter the value is added to the running total; for a gauge it
        becomes the last value; for a timer it is a duration sample.
        """
        _finite(value, "value")
        with self._lock:
            state = self._metrics.get(name)
            if state is None:
                raise MetricsError(f"unknown metric {name!r}; register it first")
            state.count += 1
            self._total_recorded += 1
            state.samples.append(value)
            if len(state.samples) > self._max_samples:
                state.samples.popleft()
                state.evicted += 1
            if state.kind is MetricKind.COUNTER:
                state.total += value
                state.last = state.total
            elif state.kind is MetricKind.GAUGE:
                state.last = value
            else:  # TIMER
                state.total += value
                state.last = value

    def tick(self, name: str) -> None:
        """Increment a counter by 1."""
        self.record(name, 1.0)

    def _snapshot_one(self, name: str, state: _MetricState) -> MetricSnapshot:
        samples = list(state.samples)
        if samples:
            mn, mx = min(samples), max(samples)
            mean = sum(samples) / len(samples)
        else:
            mn = mx = mean = 0.0
        return MetricSnapshot(
            name=name,
            kind=state.kind,
            count=state.count,
            total=state.total,
            last=state.last,
            min=mn,
            max=mx,
            mean=mean,
            retained=len(samples),
            evicted=state.evicted,
        )

    def snapshot(self) -> MetricsReport:
        """Return a frozen snapshot of all metrics."""
        with self._lock:
            metrics = {
                name: self._snapshot_one(name, state)
                for name, state in sorted(self._metrics.items())
            }
            total_evicted = sum(state.evicted for state in self._metrics.values())
            return MetricsReport(
                collector_id=self._collector_id,
                generated_at=self._now(),
                total_recorded=self._total_recorded,
                total_evicted=total_evicted,
                metrics=metrics,
            )

    def reset(self, name: str | None = None) -> None:
        """Reset one metric, or all metrics when ``name`` is omitted."""
        with self._lock:
            if name is None:
                self._metrics.clear()
                self._total_recorded = 0
                self._seq = 0.0
                return
            _text(name, "name", 128, empty=True)
            if name not in self._metrics:
                raise MetricsError(f"unknown metric {name!r}")
            kind = self._metrics[name].kind
            self._metrics[name] = _MetricState(kind=kind)
