"""Positioning and positioning-change analysis with publication-lag handling.

Satisfies the Roadmap **Medium** item "Positioning and positioning-change
analysis using publication lags" (Module: Event study), which depends on the
CFTC COT and FINRA short-interest adapters and the point-in-time event clocks
in ``research/market_intelligence/core.py``.

Positioning data (CFTC Commitments-of-Traders longs/shorts/open interest, FINRA
short interest) is reported with a **publication lag**: the positioning existed
at a report date, but the public only learns it at ``available_at``. This module
keeps those clocks separate so an analysis never uses positioning that was not
publicly available at the decision time, and reports the lag between when the
positioning existed and when it became observable.

Key pieces:

- :class:`PositioningRecord` — one point-in-time positioning observation with
  separate ``report_at`` (when the positioning existed), ``published_at`` and
  ``available_at`` (when it became public) clocks.
- :class:`PositioningChange` — the change between two consecutive observations
  for one instrument (delta long/short/open interest, net positioning, pct
  change).
- :class:`PositioningAnalysis` — the aggregated analysis for one instrument:
  current positioning, net positioning, recent changes, concentration, and the
  publication lag of the latest observation, filtered to a decision time.
- :func:`analyze_positioning` — build an analysis from a sequence of records,
  honoring an optional ``as_of`` decision time (point-in-time: only records
  available at or before ``as_of`` are used).

Only the Python standard library is used.
"""
from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime, timezone


class PositioningError(ValueError):
    """Raised when a positioning analysis is malformed."""


def _text(value: object, field_name: str, maximum: int, *, empty: bool = False) -> str:
    if not isinstance(value, str):
        raise PositioningError(f"{field_name} must be a string")
    value = value.strip()
    if empty and not value:
        raise PositioningError(f"{field_name} must be non-empty")
    if len(value) > maximum:
        raise PositioningError(f"{field_name} exceeds {maximum} characters")
    return value


def _finite(value: object, field_name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise PositioningError(f"{field_name} must be a number")
    v = float(value)
    if not math.isfinite(v):
        raise PositioningError(f"{field_name} must be finite")
    return v


def _utc(value: object, field_name: str) -> datetime:
    if isinstance(value, datetime):
        parsed = value
    elif isinstance(value, str):
        try:
            parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError as exc:
            raise PositioningError(
                f"{field_name} must be an ISO-8601 timestamp"
            ) from exc
    else:
        raise PositioningError(f"{field_name} must be a datetime or ISO string")
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise PositioningError(f"{field_name} must include an explicit timezone")
    return parsed.astimezone(timezone.utc)


@dataclass(frozen=True, slots=True)
class PositioningRecord:
    """One point-in-time positioning observation.

    The three clocks are kept separate to prevent temporal leakage:

    - ``report_at``: when the positioning existed (the report/as-of date).
    - ``published_at``: when the source published the figure.
    - ``available_at``: when this observation became publicly available to us.

    ``long``/``short``/``open_interest`` are positioning levels; any may be
    zero for a given instrument (e.g. short interest has no ``long``).
    """

    instrument: str
    report_at: datetime
    published_at: datetime
    available_at: datetime
    long: float = 0.0
    short: float = 0.0
    open_interest: float = 0.0

    def __post_init__(self) -> None:
        _text(self.instrument, "instrument", 64, empty=True)
        object.__setattr__(self, "report_at", _utc(self.report_at, "report_at"))
        object.__setattr__(self, "published_at", _utc(self.published_at, "published_at"))
        object.__setattr__(self, "available_at", _utc(self.available_at, "available_at"))
        object.__setattr__(self, "long", _finite(self.long, "long"))
        object.__setattr__(self, "short", _finite(self.short, "short"))
        object.__setattr__(
            self, "open_interest", _finite(self.open_interest, "open_interest")
        )

    @property
    def net(self) -> float:
        """Net positioning: long minus short."""
        return self.long - self.short

    @property
    def publication_lag(self) -> float:
        """Seconds between the report and public availability (>= 0)."""
        return (self.available_at - self.report_at).total_seconds()


@dataclass(frozen=True, slots=True)
class PositioningChange:
    """The change between two consecutive positioning observations."""

    instrument: str
    from_report_at: datetime
    to_report_at: datetime
    delta_long: float
    delta_short: float
    delta_open_interest: float
    delta_net: float

    def __post_init__(self) -> None:
        _text(self.instrument, "instrument", 64, empty=True)
        object.__setattr__(self, "from_report_at", _utc(self.from_report_at, "from_report_at"))
        object.__setattr__(self, "to_report_at", _utc(self.to_report_at, "to_report_at"))
        for name in (
            "delta_long",
            "delta_short",
            "delta_open_interest",
            "delta_net",
        ):
            object.__setattr__(self, name, _finite(getattr(self, name), name))

    @property
    def direction(self) -> str:
        """``"expanding"`` if net positioning rose, else ``"contracting"``."""
        return "expanding" if self.delta_net >= 0 else "contracting"


@dataclass(frozen=True, slots=True)
class PositioningAnalysis:
    """The aggregated positioning analysis for one instrument."""

    instrument: str
    records: tuple[PositioningRecord, ...]
    changes: tuple[PositioningChange, ...]
    latest_net: float
    latest_publication_lag: float
    concentration: float

    def __post_init__(self) -> None:
        _text(self.instrument, "instrument", 64, empty=True)
        if type(self.records) is not tuple or not self.records:
            raise PositioningError("records must be a non-empty tuple")
        if any(type(r) is not PositioningRecord for r in self.records):
            raise PositioningError("records contain an invalid entry")
        if type(self.changes) is not tuple:
            raise PositioningError("changes must be a tuple")
        if any(type(c) is not PositioningChange for c in self.changes):
            raise PositioningError("changes contain an invalid entry")
        _finite(self.latest_net, "latest_net")
        _finite(self.latest_publication_lag, "latest_publication_lag")
        _finite(self.concentration, "concentration")

    @property
    def record_count(self) -> int:
        return len(self.records)

    @property
    def change_count(self) -> int:
        return len(self.changes)


def _pct_change(old: float, new: float) -> float:
    if old == 0:
        return 0.0
    return (new - old) / abs(old)


def analyze_positioning(
    records: Sequence[PositioningRecord],
    *,
    instrument: str | None = None,
    as_of: datetime | str | None = None,
) -> PositioningAnalysis:
    """Analyze positioning for one instrument, honoring publication lags.

    ``records`` is a sequence of :class:`PositioningRecord` for a single
    instrument (or all records are assumed to share one instrument when
    ``instrument`` is omitted). Records are filtered to those ``available_at``
    at or before ``as_of`` (point-in-time: a decision maker at ``as_of`` could
    not have seen later records). The records are sorted by ``report_at`` and
    consecutive pairs produce :class:`PositioningChange` entries.

    ``latest_publication_lag`` is the lag of the most recent *available*
    record; ``concentration`` is the share of the latest open interest held
    net-long (a 0..1 measure of one-sidedness).
    """
    items = tuple(records)
    if not items:
        raise PositioningError("at least one positioning record is required")

    target = instrument
    if target is None:
        target = items[0].instrument
    target = _text(target, "instrument", 64, empty=True)

    # Point-in-time filter: only records available at/before as_of.
    if as_of is not None:
        cutoff = _utc(as_of, "as_of")
        items = tuple(r for r in items if r.available_at <= cutoff)
        if not items:
            raise PositioningError(
                f"no positioning records available at or before as_of for {target}"
            )

    for r in items:
        if r.instrument != target:
            raise PositioningError(
                f"record instrument {r.instrument!r} does not match {target!r}"
            )

    ordered = tuple(sorted(items, key=lambda r: r.report_at))
    # Deduplicate by report_at, keeping the latest available_at on ties.
    seen: dict[datetime, PositioningRecord] = {}
    for r in ordered:
        if r.report_at in seen:
            existing = seen[r.report_at]
            if r.available_at > existing.available_at:
                seen[r.report_at] = r
        else:
            seen[r.report_at] = r
    unique = tuple(seen.values())
    if len(unique) < 1:
        raise PositioningError("no unique positioning records after dedup")

    changes: list[PositioningChange] = []
    for prev, cur in zip(unique, unique[1:]):
        changes.append(
            PositioningChange(
                instrument=target,
                from_report_at=prev.report_at,
                to_report_at=cur.report_at,
                delta_long=cur.long - prev.long,
                delta_short=cur.short - prev.short,
                delta_open_interest=cur.open_interest - prev.open_interest,
                delta_net=cur.net - prev.net,
            )
        )

    latest = unique[-1]
    oi = latest.open_interest
    concentration = (latest.long / oi) if oi > 0 else 0.0
    concentration = max(0.0, min(1.0, concentration))

    return PositioningAnalysis(
        instrument=target,
        records=unique,
        changes=tuple(changes),
        latest_net=latest.net,
        latest_publication_lag=latest.publication_lag,
        concentration=concentration,
    )


def net_positioning_series(
    records: Sequence[PositioningRecord], *, as_of: datetime | str | None = None
) -> tuple[tuple[datetime, float], ...]:
    """Return the net-positioning series (report_at, net) honoring as_of."""
    analysis = analyze_positioning(records, as_of=as_of)
    return tuple((r.report_at, r.net) for r in analysis.records)
