"""Tests for cross-asset event transmission modelling."""
from __future__ import annotations

import unittest
from datetime import datetime, timedelta, timezone

from capri_runtime.event_transmission import (
    CrossAssetTransmission,
    EventTransmissionError,
    TransmissionSource,
    model_transmission,
    transmission_window,
)

UTC = timezone.utc


def _source(
    *,
    lag_hours: int = 0,
    source_returns: tuple[float, ...] = (0.01, 0.02, 0.015),
    event_id: str = "evt-1",
) -> TransmissionSource:
    event_at = datetime(2026, 1, 1, tzinfo=UTC)
    available_at = event_at + timedelta(hours=lag_hours)
    return TransmissionSource(
        event_id=event_id,
        source_instrument="SPY",
        target_instrument="QQQ",
        event_at=event_at,
        available_at=available_at,
        source_abnormal_returns=source_returns,
    )


class TransmissionSourceTests(unittest.TestCase):
    def test_publication_lag(self) -> None:
        self.assertEqual(_source(lag_hours=48).publication_lag, 48 * 3600)

    def test_available_before_event_rejected(self) -> None:
        with self.assertRaises(EventTransmissionError):
            TransmissionSource(
                event_id="e", source_instrument="S", target_instrument="T",
                event_at=datetime(2026, 1, 2, tzinfo=UTC),
                available_at=datetime(2026, 1, 1, tzinfo=UTC),
                source_abnormal_returns=(0.01,),
            )

    def test_empty_returns_rejected(self) -> None:
        with self.assertRaises(EventTransmissionError):
            TransmissionSource(
                event_id="e", source_instrument="S", target_instrument="T",
                event_at=datetime(2026, 1, 1, tzinfo=UTC),
                available_at=datetime(2026, 1, 1, tzinfo=UTC),
                source_abnormal_returns=(),
            )

    def test_naive_timestamp_rejected(self) -> None:
        with self.assertRaises(EventTransmissionError):
            TransmissionSource(
                event_id="e", source_instrument="S", target_instrument="T",
                event_at=datetime(2026, 1, 1),  # naive
                available_at=datetime(2026, 1, 1, tzinfo=UTC),
                source_abnormal_returns=(0.01,),
            )


class TransmissionWindowTests(unittest.TestCase):
    def test_window_anchored_at_available_at(self) -> None:
        src = _source(lag_hours=24)
        start, end = transmission_window(src, before=timedelta(hours=1), after=timedelta(hours=3))
        # Anchored at available_at (event_at + 24h), not event_at.
        self.assertEqual(start, datetime(2026, 1, 1, 23, tzinfo=UTC))
        self.assertEqual(end, datetime(2026, 1, 2, 3, tzinfo=UTC))

    def test_zero_length_window_rejected(self) -> None:
        src = _source()
        with self.assertRaises(EventTransmissionError):
            transmission_window(src, before=timedelta(0), after=timedelta(0))


class ModelTransmissionTests(unittest.TestCase):
    def setUp(self) -> None:
        self.src = _source(
            lag_hours=24,
            source_returns=(0.01, 0.02, 0.015),
        )
        # Target abnormal returns perfectly proportional to source (beta ~ 2).
        self.target = (0.02, 0.04, 0.03)
        self.result = model_transmission(
            self.src, self.target,
            before=timedelta(hours=1), after=timedelta(hours=3),
        )

    def test_cars(self) -> None:
        self.assertAlmostEqual(self.result.source_car, 0.045)
        self.assertAlmostEqual(self.result.target_car, 0.09)

    def test_transmission_beta(self) -> None:
        # target = 2 * source exactly -> beta = 2, r_squared = 1.
        self.assertAlmostEqual(self.result.transmission_beta, 2.0)
        self.assertAlmostEqual(self.result.r_squared, 1.0)

    def test_window_uses_available_at(self) -> None:
        self.assertEqual(self.result.window_start, datetime(2026, 1, 1, 23, tzinfo=UTC))
        self.assertEqual(self.result.window_end, datetime(2026, 1, 2, 3, tzinfo=UTC))

    def test_publication_lag_propagated(self) -> None:
        src = _source(lag_hours=48)
        result = model_transmission(
            src, (0.02, 0.04, 0.03),
            before=timedelta(hours=1), after=timedelta(hours=3),
        )
        self.assertEqual(result.publication_lag, 48 * 3600)
        # Window anchored at available_at = event_at + 48h (2026-01-03 00:00),
        # so start = available_at - 1h = 2026-01-02 23:00.
        self.assertEqual(
            result.window_start, datetime(2026, 1, 2, 23, tzinfo=UTC)
        )

    def test_degenerate_source_beta_zero(self) -> None:
        src = _source(source_returns=(0.0, 0.0, 0.0))
        result = model_transmission(
            src, (0.01, 0.02, 0.01),
            before=timedelta(hours=1), after=timedelta(hours=3),
        )
        self.assertEqual(result.transmission_beta, 0.0)

    def test_length_mismatch_rejected(self) -> None:
        with self.assertRaises(EventTransmissionError):
            model_transmission(
                self.src, (0.02, 0.04),  # length 2 vs source length 3
                before=timedelta(hours=1), after=timedelta(hours=3),
            )

    def test_empty_target_rejected(self) -> None:
        with self.assertRaises(EventTransmissionError):
            model_transmission(
                self.src, (),
                before=timedelta(hours=1), after=timedelta(hours=3),
            )

    def test_result_validation(self) -> None:
        with self.assertRaises(EventTransmissionError):
            CrossAssetTransmission(
                event_id="e", source_instrument="S", target_instrument="T",
                window_start=datetime(2026, 1, 2, tzinfo=UTC),
                window_end=datetime(2026, 1, 1, tzinfo=UTC),  # end before start
                source_car=0.1, target_abnormal_returns=(0.01,), target_car=0.01,
                transmission_beta=1.0, r_squared=0.5, publication_lag=0.0,
            )


if __name__ == "__main__":
    unittest.main()
