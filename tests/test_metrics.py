"""Tests for the bounded metrics collector."""
from __future__ import annotations

import threading
import unittest

from capri_runtime.metrics import (
    MetricKind,
    MetricsCollector,
    MetricsError,
    MetricsReport,
)


class ValidationTests(unittest.TestCase):
    def test_invalid_collector_id(self) -> None:
        with self.assertRaises(MetricsError):
            MetricsCollector("  ")
        with self.assertRaises(MetricsError):
            MetricsCollector(123)  # type: ignore[arg-type]

    def test_invalid_max_samples(self) -> None:
        with self.assertRaises(MetricsError):
            MetricsCollector("c", max_samples=0)
        with self.assertRaises(MetricsError):
            MetricsCollector("c", max_samples=True)  # type: ignore[arg-type]

    def test_record_unknown_metric(self) -> None:
        c = MetricsCollector("c")
        with self.assertRaises(MetricsError):
            c.record("nope", 1.0)

    def test_register_bad_kind(self) -> None:
        c = MetricsCollector("c")
        with self.assertRaises(MetricsError):
            c.register("m", "bogus")  # type: ignore[arg-type]

    def test_record_non_finite(self) -> None:
        c = MetricsCollector("c")
        c.register("m", MetricKind.GAUGE)
        with self.assertRaises(MetricsError):
            c.record("m", float("nan"))


class CounterTests(unittest.TestCase):
    def test_tick_and_record_accumulate(self) -> None:
        c = MetricsCollector("host")
        c.register("requests", MetricKind.COUNTER)
        c.tick("requests")
        c.tick("requests")
        c.record("requests", 5.0)
        snap = c.snapshot().metrics["requests"]
        self.assertEqual(snap.kind, MetricKind.COUNTER)
        self.assertEqual(snap.count, 3)
        self.assertEqual(snap.total, 7.0)
        self.assertEqual(snap.last, 7.0)

    def test_counter_monotonic(self) -> None:
        c = MetricsCollector("host")
        c.register("n", MetricKind.COUNTER)
        c.record("n", 2.0)
        c.record("n", 3.0)
        self.assertEqual(c.snapshot().metrics["n"].total, 5.0)


class GaugeTests(unittest.TestCase):
    def test_gauge_last_value(self) -> None:
        c = MetricsCollector("host")
        c.register("load", MetricKind.GAUGE)
        c.record("load", 1.5)
        c.record("load", 2.5)
        snap = c.snapshot().metrics["load"]
        self.assertEqual(snap.kind, MetricKind.GAUGE)
        self.assertEqual(snap.last, 2.5)
        self.assertEqual(snap.count, 2)


class TimerTests(unittest.TestCase):
    def test_timer_stats(self) -> None:
        c = MetricsCollector("host")
        c.register("latency", MetricKind.TIMER)
        for v in (10.0, 20.0, 30.0):
            c.record("latency", v)
        snap = c.snapshot().metrics["latency"]
        self.assertEqual(snap.kind, MetricKind.TIMER)
        self.assertEqual(snap.count, 3)
        self.assertEqual(snap.min, 10.0)
        self.assertEqual(snap.max, 30.0)
        self.assertAlmostEqual(snap.mean, 20.0, places=6)
        self.assertEqual(snap.total, 60.0)

    def test_timer_empty_stats(self) -> None:
        c = MetricsCollector("host")
        c.register("latency", MetricKind.TIMER)
        snap = c.snapshot().metrics["latency"]
        self.assertEqual(snap.count, 0)
        self.assertEqual(snap.min, 0.0)
        self.assertEqual(snap.max, 0.0)


class BoundedRetentionTests(unittest.TestCase):
    def test_eviction_when_over_capacity(self) -> None:
        c = MetricsCollector("host", max_samples=3)
        c.register("t", MetricKind.TIMER)
        for v in range(1, 6):  # 5 samples, cap 3
            c.record("t", float(v))
        snap = c.snapshot().metrics["t"]
        self.assertEqual(snap.retained, 3)
        self.assertEqual(snap.evicted, 2)
        self.assertEqual(snap.count, 5)
        # retained samples are the most recent: 3, 4, 5
        self.assertEqual(snap.min, 3.0)
        self.assertEqual(snap.max, 5.0)

    def test_report_total_evicted(self) -> None:
        c = MetricsCollector("host", max_samples=2)
        c.register("a", MetricKind.TIMER)
        c.register("b", MetricKind.TIMER)
        for v in range(5):
            c.record("a", float(v))
        for v in range(4):
            c.record("b", float(v))
        report = c.snapshot()
        self.assertEqual(report.total_evicted, 3 + 2)
        self.assertEqual(report.total_recorded, 9)


class ReportTests(unittest.TestCase):
    def test_report_fields(self) -> None:
        c = MetricsCollector("host")
        c.register("m", MetricKind.GAUGE)
        c.record("m", 1.0)
        report = c.snapshot()
        self.assertEqual(report.collector_id, "host")
        self.assertIsInstance(report, MetricsReport)
        self.assertIn("m", report.metrics)
        self.assertGreaterEqual(report.generated_at, 0.0)

    def test_snapshot_is_frozen_snapshot(self) -> None:
        c = MetricsCollector("host")
        c.register("m", MetricKind.GAUGE)
        c.record("m", 1.0)
        s1 = c.snapshot()
        c.record("m", 99.0)
        s2 = c.snapshot()
        # first snapshot unaffected by later records
        self.assertEqual(s1.metrics["m"].last, 1.0)
        self.assertEqual(s2.metrics["m"].last, 99.0)

    def test_snapshot_validation(self) -> None:
        with self.assertRaises(MetricsError):
            MetricsReport("c", 0.0, -1, 0, {})


class ResetTests(unittest.TestCase):
    def test_reset_one_metric(self) -> None:
        c = MetricsCollector("host")
        c.register("a", MetricKind.COUNTER)
        c.register("b", MetricKind.COUNTER)
        c.tick("a")
        c.tick("b")
        c.reset("a")
        self.assertEqual(c.snapshot().metrics["a"].total, 0.0)
        self.assertEqual(c.snapshot().metrics["b"].total, 1.0)

    def test_reset_all(self) -> None:
        c = MetricsCollector("host")
        c.register("a", MetricKind.COUNTER)
        c.tick("a")
        c.reset()
        self.assertEqual(c.snapshot().metrics, {})
        self.assertEqual(c.snapshot().total_recorded, 0)

    def test_reset_unknown(self) -> None:
        c = MetricsCollector("host")
        with self.assertRaises(MetricsError):
            c.reset("nope")


class DeterminismTests(unittest.TestCase):
    def test_deterministic_with_injected_clock(self) -> None:
        clock_vals = iter([1.0, 2.0, 3.0, 4.0])
        clock = lambda: next(clock_vals)  # noqa: E731
        c1 = MetricsCollector("h", clock=clock)
        c2 = MetricsCollector("h", clock=lambda: 1.0)
        c1.register("m", MetricKind.TIMER)
        c2.register("m", MetricKind.TIMER)
        for c in (c1, c2):
            for v in (5.0, 6.0):
                c.record("m", v)
        # both produce identical metric stats
        self.assertEqual(
            c1.snapshot().metrics["m"], c2.snapshot().metrics["m"]
        )


class ThreadSafetyTests(unittest.TestCase):
    def test_concurrent_records(self) -> None:
        c = MetricsCollector("host", max_samples=1000)
        c.register("n", MetricKind.COUNTER)
        errors: list[Exception] = []

        def worker() -> None:
            try:
                for _ in range(200):
                    c.tick("n")
            except Exception as exc:  # noqa: BLE001
                errors.append(exc)

        threads = [threading.Thread(target=worker) for _ in range(8)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(errors, [])
        self.assertEqual(c.snapshot().metrics["n"].total, 1600.0)


if __name__ == "__main__":
    unittest.main()
