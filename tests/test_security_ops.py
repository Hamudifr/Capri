"""Tests for S46 — security operations (SIEM correlation, anomalies, metrics)."""

from __future__ import annotations

import unittest

from capri_runtime.security_ops import (
    AlertPipeline,
    BruteForceRule,
    LogEvent,
    IncidentTiming,
    PortScanRule,
    PrivilegeEscalationRule,
    SecurityOpsError,
    build_baseline,
    evaluate_rules,
    mean_time_to_contain,
    mean_time_to_detect,
    mean_time_to_resolve,
    severity_rank,
)


def _event(ts: float, source: str, message: str, **fields: str) -> LogEvent:
    return LogEvent(timestamp=ts, source=source, severity="WARNING", message=message, fields=fields)


class TestSeverity(unittest.TestCase):
    def test_ranking(self) -> None:
        self.assertEqual(severity_rank("INFO"), 0)
        self.assertEqual(severity_rank("CRITICAL"), 3)

    def test_unknown_severity(self) -> None:
        with self.assertRaises(SecurityOpsError):
            severity_rank("CATASTROPHIC")


class TestCorrelationRules(unittest.TestCase):
    def test_brute_force_detected(self) -> None:
        rule = BruteForceRule(threshold=3, window_seconds=300)
        events = [_event(1000.0 + i, "1.2.3.4", "login_failed") for i in range(3)]
        self.assertTrue(rule.matches(events))

    def test_brute_force_not_triggered_below_threshold(self) -> None:
        rule = BruteForceRule(threshold=5)
        events = [_event(1000.0 + i, "1.2.3.4", "login_failed") for i in range(4)]
        self.assertFalse(rule.matches(events))

    def test_brute_force_window(self) -> None:
        rule = BruteForceRule(threshold=3, window_seconds=100)
        events = [_event(1000.0, "1.2.3.4", "login_failed"),
                  _event(2000.0, "1.2.3.4", "login_failed"),
                  _event(2001.0, "1.2.3.4", "login_failed")]
        # two recent, one stale -> no trigger
        self.assertFalse(rule.matches(events))

    def test_port_scan_detected(self) -> None:
        rule = PortScanRule(threshold=3)
        events = [_event(1000.0, "10.0.0.5", "connect_attempt", port=str(p)) for p in range(4)]
        self.assertTrue(rule.matches(events))

    def test_privilege_escalation_detected(self) -> None:
        rule = PrivilegeEscalationRule()
        events = [_event(1000.0, "alice", "privilege_granted", severity="ERROR")]
        self.assertTrue(rule.matches(events))
        events = [_event(1000.0, "alice", "login", severity="INFO")]
        self.assertFalse(rule.matches(events))

    def test_evaluate_rules(self) -> None:
        rules = [BruteForceRule(threshold=2), PortScanRule(threshold=2)]
        events = [_event(1000.0, "h", "login_failed"), _event(1001.0, "h", "login_failed")]
        matched = evaluate_rules(rules, events)
        self.assertEqual([r.name for r in matched], ["brute_force"])


class TestAnomalyDetection(unittest.TestCase):
    def test_baseline_and_anomaly(self) -> None:
        values = [10.0, 10.2, 9.8, 10.1, 9.9, 10.0, 10.3, 9.7, 10.0, 10.1]
        baseline = build_baseline(values)
        self.assertAlmostEqual(baseline.mean, 10.01, places=1)
        self.assertFalse(baseline.is_anomaly(10.5, threshold=3.0))
        self.assertTrue(baseline.is_anomaly(20.0, threshold=3.0))

    def test_zero_stdev(self) -> None:
        baseline = build_baseline([5.0, 5.0, 5.0])
        self.assertEqual(baseline.stdev, 0.0)
        self.assertFalse(baseline.is_anomaly(5.0))

    def test_empty_baseline_rejected(self) -> None:
        with self.assertRaises(SecurityOpsError):
            build_baseline([])


class TestMetrics(unittest.TestCase):
    def test_mttd(self) -> None:
        incidents = [IncidentTiming("i1", detected_at=100.0),
                     IncidentTiming("i2", detected_at=120.0)]
        # (100-60 + 120-60) / 2 = 50
        self.assertAlmostEqual(mean_time_to_detect(incidents, 60.0), 50.0)

    def test_mttc_mttr(self) -> None:
        incidents = [IncidentTiming("i1", detected_at=100.0, contained_at=130.0, resolved_at=200.0),
                     IncidentTiming("i2", detected_at=100.0, contained_at=150.0, resolved_at=260.0)]
        # MTTC: (30 + 50) / 2 = 40
        self.assertEqual(mean_time_to_contain(incidents), 40.0)
        # MTTR: (100 + 160) / 2 = 130
        self.assertEqual(mean_time_to_resolve(incidents), 130.0)

    def test_metrics_handle_missing(self) -> None:
        incidents = [IncidentTiming("i1", detected_at=100.0)]
        self.assertEqual(mean_time_to_contain(incidents), 0.0)
        self.assertEqual(mean_time_to_resolve(incidents), 0.0)
        self.assertEqual(mean_time_to_detect([], 0.0), 0.0)


class TestAlertPipeline(unittest.TestCase):
    def test_alert_raised_and_deduped(self) -> None:
        pipeline = AlertPipeline(rules=[BruteForceRule(threshold=2)])
        for i in range(2):
            pipeline.add_event(_event(1000.0 + i, "1.2.3.4", "login_failed"))
        alerts = pipeline.process(now=1002.0)
        self.assertEqual(len(alerts), 1)
        self.assertEqual(alerts[0].rule_name, "brute_force")
        # same window again -> deduped
        alerts2 = pipeline.process(now=1002.0)
        self.assertEqual(alerts2, [])

    def test_alerts_prioritized(self) -> None:
        pipeline = AlertPipeline(rules=[PortScanRule(threshold=2), BruteForceRule(threshold=2)])
        pipeline.add_event(_event(1000.0, "h", "connect_attempt", port="1"))
        pipeline.add_event(_event(1001.0, "h", "connect_attempt", port="2"))
        pipeline.add_event(_event(1002.0, "h", "connect_attempt", port="3"))
        pipeline.add_event(_event(1003.0, "h", "login_failed"))
        pipeline.add_event(_event(1004.0, "h", "login_failed"))
        alerts = pipeline.process(now=1005.0)
        # brute_force is CRITICAL, port_scan is WARNING -> brute_force first
        self.assertEqual(alerts[0].rule_name, "brute_force")
        self.assertEqual(alerts[0].severity, "CRITICAL")


if __name__ == "__main__":
    unittest.main()
