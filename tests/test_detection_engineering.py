"""Tests for S80 — detection engineering / SIEM."""

from __future__ import annotations

import re
import unittest

from capri_runtime.detection_engineering import (
    AlertTriage,
    CorrelationRule,
    DetectionEngine,
    DetectionError,
    DetectionRule,
    LogEvent,
    LogSource,
    extract_field,
)


def event(ts: float, source: str, etype: str,
          fields: dict[str, str] | None = None) -> LogEvent:
    return LogEvent(ts, source, etype, fields or {})


class TestLogEvents(unittest.TestCase):
    def test_extract_dotted(self) -> None:
        ev = event(1.0, "s1", "auth", {"user": {"id": "u1"}})
        self.assertEqual(extract_field(ev, "user.id"), "u1")
        self.assertIsNone(extract_field(ev, "missing.path"))


class TestRules(unittest.TestCase):
    def test_pattern_rule(self) -> None:
        rule = DetectionRule(
            "R1", "brute-force", "auth", kind="pattern",
            pattern=re.compile(r"fail", re.IGNORECASE), field="reason")
        verdict = rule.evaluate(event(1.0, "s", "auth", {"reason": "login FAIL"}))
        self.assertTrue(verdict.matched)
        verdict2 = rule.evaluate(event(1.0, "s", "auth", {"reason": "ok"}))
        self.assertFalse(verdict2.matched)

    def test_disabled_rule(self) -> None:
        rule = DetectionRule(
            "R1", "x", "auth", kind="pattern",
            pattern=re.compile("x"), enabled=False)
        verdict = rule.evaluate(event(1.0, "s", "auth"))
        self.assertFalse(verdict.matched)
        self.assertEqual(verdict.reason, "disabled")

    def test_invalid_rule(self) -> None:
        with self.assertRaises(DetectionError):
            DetectionRule("R1", "x", "auth", kind="pattern")
        with self.assertRaises(DetectionError):
            DetectionRule("R1", "x", "auth", kind="threshold")

    def test_event_type_mismatch(self) -> None:
        rule = DetectionRule(
            "R1", "x", "auth", kind="pattern", pattern=re.compile("x"))
        verdict = rule.evaluate(event(1.0, "s", "network"))
        self.assertFalse(verdict.matched)
        self.assertEqual(verdict.reason, "event-type-mismatch")


class TestCorrelation(unittest.TestCase):
    def test_sequence_match(self) -> None:
        rule = CorrelationRule("C1", "recon", ["scan", "exploit", "shell"])
        events = [
            event(1.0, "s", "scan"),
            event(2.0, "s", "exploit"),
            event(3.0, "s", "shell"),
        ]
        match = rule.evaluate(events)
        self.assertIsNotNone(match)
        self.assertEqual(match.rule_id, "C1")

    def test_sequence_out_of_window(self) -> None:
        rule = CorrelationRule("C1", "recon", ["scan", "shell"], window=10.0)
        events = [
            event(1.0, "s", "scan"),
            event(100.0, "s", "shell"),
        ]
        self.assertIsNone(rule.evaluate(events))

    def test_disabled(self) -> None:
        rule = CorrelationRule("C1", "x", ["a"], enabled=False)
        self.assertIsNone(rule.evaluate([event(1.0, "s", "a")]))


class TestAlerts(unittest.TestCase):
    def test_raise_and_triage(self) -> None:
        triage = AlertTriage()
        alert = triage.raise_alert("R1", "test", "high", 1.0)
        self.assertEqual(alert.status, "new")
        triage.triage(alert.alert_id, "true-positive")
        self.assertEqual(alert.status, "true-positive")
        self.assertEqual(triage.pending(), [])

    def test_false_positive_rate(self) -> None:
        triage = AlertTriage()
        a1 = triage.raise_alert("R1", "a", "low", 1.0)
        a2 = triage.raise_alert("R1", "b", "low", 2.0)
        triage.triage(a1.alert_id, "false-positive")
        triage.triage(a2.alert_id, "true-positive")
        self.assertAlmostEqual(triage.false_positive_rate(), 0.5)


class TestEngine(unittest.TestCase):
    def _engine(self) -> DetectionEngine:
        engine = DetectionEngine()
        engine.add_source(LogSource("auth", frozenset({"auth"})))
        engine.add_source(LogSource("net", frozenset({"connect"})))
        engine.add_rule(DetectionRule(
            "R1", "failed-login", "auth", kind="pattern",
            pattern=re.compile("fail"), field="reason"))
        engine.add_rule(DetectionRule(
            "R2", "conn-flood", "connect", kind="threshold",
            field="ip", threshold=3, window=60.0))
        engine.add_correlation(CorrelationRule(
            "C1", "recon", ["connect", "auth"], window=60.0))
        return engine

    def test_process_and_threshold(self) -> None:
        engine = self._engine()
        alerts = engine.process(event(1.0, "auth", "auth",
                                     {"reason": "login fail"}))
        self.assertEqual(len(alerts), 1)
        self.assertEqual(alerts[0].rule_id, "R1")

        events = [
            event(float(i), "net", "connect", {"ip": f"1.2.3.{i}"})
            for i in range(4)
        ]
        alerts2 = engine.threshold_check("net", "connect", events)
        self.assertEqual(len(alerts2), 1)

    def test_correlation_alert(self) -> None:
        engine = self._engine()
        events = [
            event(1.0, "net", "connect"),
            event(2.0, "auth", "auth"),
        ]
        alerts = engine.correlation_check(events)
        self.assertEqual(len(alerts), 1)
        self.assertEqual(alerts[0].rule_id, "C1")

    def test_coverage(self) -> None:
        engine = self._engine()
        coverage = engine.coverage()
        self.assertEqual(coverage["auth"], ["auth"])
        self.assertEqual(coverage["net"], ["connect"])


if __name__ == "__main__":
    unittest.main()
