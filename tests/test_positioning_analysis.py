"""Tests for positioning and positioning-change analysis."""
from __future__ import annotations

import unittest
from datetime import datetime, timedelta, timezone

from capri_runtime.positioning_analysis import (
    PositioningAnalysis,
    PositioningChange,
    PositioningError,
    PositioningRecord,
    analyze_positioning,
    net_positioning_series,
)

UTC = timezone.utc


def _rec(
    instrument: str,
    report_day: int,
    *,
    long_: float = 0.0,
    short: float = 0.0,
    open_interest: float = 0.0,
    lag_hours: int = 0,
) -> PositioningRecord:
    report_at = datetime(2026, 1, report_day, tzinfo=UTC)
    return PositioningRecord(
        instrument=instrument,
        report_at=report_at,
        published_at=report_at + timedelta(hours=lag_hours),
        available_at=report_at + timedelta(hours=lag_hours),
        long=long_,
        short=short,
        open_interest=open_interest,
    )


class RecordTests(unittest.TestCase):
    def test_net_is_long_minus_short(self) -> None:
        r = _rec("X", 1, long_=100, short=40, open_interest=200)
        self.assertEqual(r.net, 60)

    def test_publication_lag(self) -> None:
        r = _rec("X", 1, long_=10, lag_hours=48)
        self.assertEqual(r.publication_lag, 48 * 3600)

    def test_invalid_instrument(self) -> None:
        with self.assertRaises(PositioningError):
            PositioningRecord(
                "", datetime(2026, 1, 1, tzinfo=UTC),
                datetime(2026, 1, 1, tzinfo=UTC),
                datetime(2026, 1, 1, tzinfo=UTC),
            )
        with self.assertRaises(PositioningError):
            PositioningRecord(
                None, datetime(2026, 1, 1, tzinfo=UTC),  # type: ignore[arg-type]
                datetime(2026, 1, 1, tzinfo=UTC),
                datetime(2026, 1, 1, tzinfo=UTC),
            )

    def test_naive_timestamp_rejected(self) -> None:
        with self.assertRaises(PositioningError):
            PositioningRecord(
                "X", datetime(2026, 1, 1),  # naive
                datetime(2026, 1, 1, tzinfo=UTC),
                datetime(2026, 1, 1, tzinfo=UTC),
            )

    def test_non_finite_level_rejected(self) -> None:
        with self.assertRaises(PositioningError):
            PositioningRecord(
                "X", datetime(2026, 1, 1, tzinfo=UTC),
                datetime(2026, 1, 1, tzinfo=UTC),
                datetime(2026, 1, 1, tzinfo=UTC), long=float("nan"),
            )


class AnalysisTests(unittest.TestCase):
    def setUp(self) -> None:
        self.records = [
            _rec("X", 1, long_=100, short=40, open_interest=200),
            _rec("X", 2, long_=120, short=50, open_interest=210),
            _rec("X", 3, long_=90, short=60, open_interest=190),
        ]
        self.analysis = analyze_positioning(self.records)

    def test_record_and_change_counts(self) -> None:
        self.assertEqual(self.analysis.record_count, 3)
        self.assertEqual(self.analysis.change_count, 2)

    def test_latest_net(self) -> None:
        self.assertEqual(self.analysis.latest_net, 30)  # 90 - 60

    def test_changes_computed(self) -> None:
        first = self.analysis.changes[0]
        self.assertEqual(first.delta_long, 20)
        self.assertEqual(first.delta_short, 10)
        self.assertEqual(first.delta_net, 10)
        self.assertEqual(first.direction, "expanding")
        second = self.analysis.changes[1]
        self.assertEqual(second.delta_net, -40)  # 30 - 70
        self.assertEqual(second.direction, "contracting")

    def test_concentration(self) -> None:
        # latest: long=90, oi=190 -> 0.4737
        self.assertAlmostEqual(self.analysis.concentration, 90 / 190, places=6)

    def test_latest_publication_lag(self) -> None:
        self.assertEqual(self.analysis.latest_publication_lag, 0)

    def test_records_sorted_by_report_at(self) -> None:
        days = [r.report_at.day for r in self.analysis.records]
        self.assertEqual(days, [1, 2, 3])


class PublicationLagTests(unittest.TestCase):
    def test_as_of_filters_unavailable_records(self) -> None:
        records = [
            _rec("X", 1, long_=100, short=40, open_interest=200, lag_hours=0),
            _rec("X", 2, long_=120, short=50, open_interest=210, lag_hours=48),
            _rec("X", 3, long_=90, short=60, open_interest=190, lag_hours=48),
        ]
        # as_of at end of day 2: only day-1 record is available (day-2 has 48h lag).
        as_of = datetime(2026, 1, 2, 23, 59, tzinfo=UTC)
        analysis = analyze_positioning(records, as_of=as_of)
        self.assertEqual(analysis.record_count, 1)
        self.assertEqual(analysis.latest_net, 60)

    def test_as_of_string_accepted(self) -> None:
        records = [_rec("X", 1, long_=10, short=4, open_interest=20)]
        analysis = analyze_positioning(
            records, as_of="2026-01-01T23:59:59+00:00"
        )
        self.assertEqual(analysis.record_count, 1)

    def test_as_of_excludes_all_raises(self) -> None:
        records = [
            _rec("X", 1, long_=10, short=4, open_interest=20, lag_hours=48),
        ]
        as_of = datetime(2026, 1, 1, 1, 0, tzinfo=UTC)  # before availability
        with self.assertRaises(PositioningError):
            analyze_positioning(records, as_of=as_of)

    def test_lag_reflected_in_latest(self) -> None:
        records = [_rec("X", 1, long_=10, short=4, open_interest=20, lag_hours=72)]
        analysis = analyze_positioning(records)
        self.assertEqual(analysis.latest_publication_lag, 72 * 3600)


class ValidationTests(unittest.TestCase):
    def test_empty_records_rejected(self) -> None:
        with self.assertRaises(PositioningError):
            analyze_positioning([])

    def test_mixed_instruments_rejected(self) -> None:
        with self.assertRaises(PositioningError):
            analyze_positioning([_rec("X", 1), _rec("Y", 2)])

    def test_explicit_instrument_mismatch_rejected(self) -> None:
        with self.assertRaises(PositioningError):
            analyze_positioning([_rec("X", 1)], instrument="Z")

    def test_analysis_validation(self) -> None:
        with self.assertRaises(PositioningError):
            PositioningAnalysis("X", (), (), 1.0, 0.0, 0.0)

    def test_change_direction(self) -> None:
        c = PositioningChange("X", datetime(2026, 1, 1, tzinfo=UTC),
                              datetime(2026, 1, 2, tzinfo=UTC),
                              1, 1, 1, 0)
        self.assertEqual(c.direction, "expanding")
        c2 = PositioningChange("X", datetime(2026, 1, 1, tzinfo=UTC),
                               datetime(2026, 1, 2, tzinfo=UTC),
                               1, 1, 1, -1)
        self.assertEqual(c2.direction, "contracting")


class SeriesTests(unittest.TestCase):
    def test_net_positioning_series(self) -> None:
        records = [
            _rec("X", 1, long_=100, short=40, open_interest=200),
            _rec("X", 2, long_=90, short=60, open_interest=190),
        ]
        series = net_positioning_series(records)
        self.assertEqual(len(series), 2)
        self.assertEqual(series[0][1], 60)
        self.assertEqual(series[1][1], 30)


if __name__ == "__main__":
    unittest.main()
