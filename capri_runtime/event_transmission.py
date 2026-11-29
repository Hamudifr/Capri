"""Cross-asset event transmission modelling with publication-lag handling.

Satisfies the Roadmap **Medium** item "Event categories and cross-asset
transmission modelling with publication-lag handling" (Module: Event study),
depending on ``event_windows.py`` (market model, abnormal returns, CAR) and
``core.py`` (point-in-time event clocks). Event categorization itself is
provided by ``research/market_intelligence/news_signals.py``
(``classify_event``); this module adds the **transmission** half.

When an event hits a source asset, its abnormal return can transmit to a
related target asset. But the target can only react **after the event is
publicly available** (``available_at``), not at the moment the underlying event
occurred (``event_at``). This module models that transmission while anchoring the
target's reaction window at ``available_at`` so the model never assumes the
target reacted to information that was not yet public.

Key pieces:

- :class:`TransmissionSource` — the source event's clocks and the source
  asset's abnormal returns around the event (from an event study).
- :class:`CrossAssetTransmission` — the transmission result: source CAR, target
  abnormal returns/CAR over the lag-adjusted window, the transmission beta
  (OLS of target abnormal on source abnormal), its R², and the publication
  lag actually applied.
- :func:`transmission_window` — build a target reaction window anchored at the
  event's ``available_at`` (the publication-lag adjustment).
- :func:`model_transmission` — fit the transmission beta and assemble the
  result, failing closed on malformed or degenerate inputs.

Only the Python standard library is used.
"""
from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone


class EventTransmissionError(ValueError):
    """Raised when a transmission model is malformed or degenerate."""


def _text(value: object, field_name: str, maximum: int, *, empty: bool = False) -> str:
    if not isinstance(value, str):
        raise EventTransmissionError(f"{field_name} must be a string")
    value = value.strip()
    if empty and not value:
        raise EventTransmissionError(f"{field_name} must be non-empty")
    if len(value) > maximum:
        raise EventTransmissionError(f"{field_name} exceeds {maximum} characters")
    return value


def _finite(value: object, field_name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise EventTransmissionError(f"{field_name} must be a number")
    v = float(value)
    if not math.isfinite(v):
        raise EventTransmissionError(f"{field_name} must be finite")
    return v


def _utc(value: object, field_name: str) -> datetime:
    if isinstance(value, datetime):
        parsed = value
    elif isinstance(value, str):
        try:
            parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError as exc:
            raise EventTransmissionError(
                f"{field_name} must be an ISO-8601 timestamp"
            ) from exc
    else:
        raise EventTransmissionError(f"{field_name} must be a datetime or ISO string")
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise EventTransmissionError(f"{field_name} must include an explicit timezone")
    return parsed.astimezone(timezone.utc)


@dataclass(frozen=True, slots=True)
class TransmissionSource:
    """A source event and the source asset's abnormal returns around it.

    The clocks are kept separate to prevent temporal leakage: the target asset
    can only transmit from ``available_at`` onward, even though the event
    occurred at ``event_at``.
    """

    event_id: str
    source_instrument: str
    target_instrument: str
    event_at: datetime
    available_at: datetime
    source_abnormal_returns: tuple[float, ...]

    def __post_init__(self) -> None:
        _text(self.event_id, "event_id", 128, empty=True)
        _text(self.source_instrument, "source_instrument", 64, empty=True)
        _text(self.target_instrument, "target_instrument", 64, empty=True)
        object.__setattr__(self, "event_at", _utc(self.event_at, "event_at"))
        object.__setattr__(self, "available_at", _utc(self.available_at, "available_at"))
        if self.available_at < self.event_at:
            raise EventTransmissionError(
                "available_at cannot precede event_at"
            )
        returns = tuple(self.source_abnormal_returns)
        if not returns:
            raise EventTransmissionError("source_abnormal_returns must be non-empty")
        for r in returns:
            _finite(r, "source_abnormal_return")
        object.__setattr__(self, "source_abnormal_returns", returns)

    @property
    def publication_lag(self) -> float:
        """Seconds between the event and public availability."""
        return (self.available_at - self.event_at).total_seconds()


@dataclass(frozen=True, slots=True)
class CrossAssetTransmission:
    """The outcome of modelling cross-asset event transmission."""

    event_id: str
    source_instrument: str
    target_instrument: str
    window_start: datetime
    window_end: datetime
    source_car: float
    target_abnormal_returns: tuple[float, ...]
    target_car: float
    transmission_beta: float
    r_squared: float
    publication_lag: float

    def __post_init__(self) -> None:
        _text(self.event_id, "event_id", 128, empty=True)
        _text(self.source_instrument, "source_instrument", 64, empty=True)
        _text(self.target_instrument, "target_instrument", 64, empty=True)
        object.__setattr__(self, "window_start", _utc(self.window_start, "window_start"))
        object.__setattr__(self, "window_end", _utc(self.window_end, "window_end"))
        if self.window_end <= self.window_start:
            raise EventTransmissionError("transmission window end must be after start")
        _finite(self.source_car, "source_car")
        returns = tuple(self.target_abnormal_returns)
        if not returns:
            raise EventTransmissionError("target_abnormal_returns must be non-empty")
        for r in returns:
            _finite(r, "target_abnormal_return")
        object.__setattr__(self, "target_abnormal_returns", returns)
        _finite(self.target_car, "target_car")
        _finite(self.transmission_beta, "transmission_beta")
        _finite(self.r_squared, "r_squared")
        _finite(self.publication_lag, "publication_lag")


def transmission_window(
    event: TransmissionSource, *, before: timedelta, after: timedelta
) -> tuple[datetime, datetime]:
    """Build the target reaction window anchored at ``available_at``.

    The window is centered on the event's **availability** time, not its
    occurrence time, so the target's reaction is only modelled once the event
    was publicly observable. ``before``/``after`` are relative offsets.
    """
    anchor = event.available_at
    start = anchor - before
    end = anchor + after
    if end <= start:
        raise EventTransmissionError("transmission window must have positive length")
    return (start, end)


def _ols_beta(xs: Sequence[float], ys: Sequence[float]) -> tuple[float, float]:
    """Return (beta, r_squared) of ys ~ beta * xs (no intercept).

    A zero-intercept regression is appropriate here: when the source has no
    abnormal return, the target's expected transmission is zero.
    """
    if len(xs) != len(ys):
        raise EventTransmissionError("source and target return series must match")
    n = len(xs)
    if n < 2:
        raise EventTransmissionError("at least two observations are required")
    sxx = sum(x * x for x in xs)
    if sxx <= 0:
        # Degenerate source: no variation to transmit. Beta is zero.
        return 0.0, 0.0
    sxy = sum(x * y for x, y in zip(xs, ys))
    beta = sxy / sxx
    ss_tot = sum(y * y for y in ys)
    ss_res = sum((y - beta * x) ** 2 for x, y in zip(xs, ys))
    r_squared = 1.0 - ss_res / ss_tot if ss_tot > 0 else 0.0
    return beta, max(0.0, min(1.0, r_squared))


def model_transmission(
    source: TransmissionSource,
    target_abnormal_returns: Sequence[float],
    *,
    before: timedelta,
    after: timedelta,
) -> CrossAssetTransmission:
    """Model the transmission of a source event to a target asset.

    ``target_abnormal_returns`` are the target asset's abnormal returns over the
    transmission window (computed against the target's own market model). The
    transmission beta is the zero-intercept OLS of the target's abnormal returns
    on the source's abnormal returns; the target CAR is their sum.

    The window is anchored at the source event's ``available_at`` (publication
    lag handling) via :func:`transmission_window`.
    """
    start, end = transmission_window(source, before=before, after=after)

    target_returns = tuple(target_abnormal_returns)
    if not target_returns:
        raise EventTransmissionError("target_abnormal_returns must be non-empty")
    for r in target_returns:
        _finite(r, "target_abnormal_return")

    source_returns = source.source_abnormal_returns
    if len(source_returns) != len(target_returns):
        raise EventTransmissionError(
            "source and target abnormal-return series must be equal length"
        )

    source_car = math.fsum(source_returns)
    target_car = math.fsum(target_returns)
    beta, r_squared = _ols_beta(source_returns, target_returns)

    return CrossAssetTransmission(
        event_id=source.event_id,
        source_instrument=source.source_instrument,
        target_instrument=source.target_instrument,
        window_start=start,
        window_end=end,
        source_car=source_car,
        target_abnormal_returns=target_returns,
        target_car=target_car,
        transmission_beta=beta,
        r_squared=r_squared,
        publication_lag=source.publication_lag,
    )
