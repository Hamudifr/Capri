"""Tests for S165 SIEM and detection-engineering security."""

import unittest

from capri_runtime.siem_security import (
    Alert,
    DetectionRule,
    LogSource,
    SIEMError,
    check_alert,
    check_rule,
    check_source,
    score_siem_risk,
)


class TestModel(unittest.TestCase):
    def test_source(self):
        s = LogSource("src1", "firewall", True, 90.0, True)
        self.assertEqual(s.source_id, "src1")

    def test_source_invalid_kind(self):
        with self.assertRaises(SIEMError):
            LogSource("src1", "toaster", True, 90.0, True)

    def test_rule(self):
        r = DetectionRule("r1", "brute-force", True, True, 0.9)
        self.assertEqual(r.rule_id, "r1")

    def test_rule_requires_fields(self):
        with self.assertRaises(SIEMError):
            DetectionRule("", "name", True, True)

    def test_rule_tuning_range(self):
        with self.assertRaises(SIEMError):
            DetectionRule("r1", "n", True, True, 1.5)

    def test_alert(self):
        a = Alert("a1", "r1", "high", True)
        self.assertEqual(a.alert_id, "a1")

    def test_alert_invalid_severity(self):
        with self.assertRaises(SIEMError):
            Alert("a1", "r1", "fatal", True)


class TestSource(unittest.TestCase):
    def test_safe(self):
        v = check_source(LogSource("s1", "endpoint", True, 90.0, True))
        self.assertTrue(v.safe)

    def test_unencrypted_forwarding(self):
        v = check_source(LogSource("s1", "endpoint", False, 90.0, True))
        self.assertIn("log-forwarding-unencrypted", v.reasons)

    def test_short_retention(self):
        v = check_source(LogSource("s1", "endpoint", True, 10.0, True))
        self.assertIn("log-retention-short", v.reasons)


class TestRule(unittest.TestCase):
    def test_safe(self):
        v = check_rule(DetectionRule("r1", "n", True, True, 0.9))
        self.assertTrue(v.safe)

    def test_no_mitre(self):
        v = check_rule(DetectionRule("r1", "n", False, True, 0.9))
        self.assertIn("rule-no-mitre-coverage", v.reasons)

    def test_not_tested(self):
        v = check_rule(DetectionRule("r1", "n", True, False, 0.9))
        self.assertIn("rule-not-tested", v.reasons)

    def test_weak_tuning(self):
        v = check_rule(DetectionRule("r1", "n", True, True, 0.5))
        self.assertIn("rule-tuning-weak", v.reasons)


class TestAlert(unittest.TestCase):
    def test_healthy(self):
        v = check_alert(Alert("a1", "r1", "low", True))
        self.assertTrue(v.healthy)

    def test_unacknowledged(self):
        v = check_alert(Alert("a1", "r1", "low", False))
        self.assertIn("alert-unacknowledged", v.reasons)

    def test_stale_high(self):
        v = check_alert(Alert("a1", "r1", "critical", True,
                              age_minutes=90.0))
        self.assertIn("alert-stale", v.reasons)

    def test_stale_low_ok(self):
        v = check_alert(Alert("a1", "r1", "low", True, age_minutes=200.0))
        self.assertNotIn("alert-stale", v.reasons)


class TestRisk(unittest.TestCase):
    def _clean(self):
        src = check_source(LogSource("s1", "firewall", True, 90.0, True))
        rule = check_rule(DetectionRule("r1", "n", True, True, 0.9))
        al = check_alert(Alert("a1", "r1", "low", True))
        return score_siem_risk((src,), (rule,), (al,), True)

    def test_clean(self):
        r = self._clean()
        self.assertLess(r.score, 20.0)
        self.assertEqual(r.level, "low")

    def test_incomplete_coverage(self):
        src = check_source(LogSource("s1", "firewall", True, 90.0, True))
        rule = check_rule(DetectionRule("r1", "n", True, True, 0.9))
        al = check_alert(Alert("a1", "r1", "low", True))
        r = score_siem_risk((src,), (rule,), (al,), False)
        self.assertIn("coverage-incomplete", r.factors)

    def test_bad_source_and_rule(self):
        src = check_source(LogSource("s1", "firewall", False, 10.0, True))
        rule = check_rule(DetectionRule("r1", "n", False, False, 0.4))
        al = check_alert(Alert("a1", "r1", "high", False,
                               age_minutes=120.0))
        r = score_siem_risk((src,), (rule,), (al,), True)
        self.assertIn("log-forwarding-unencrypted", r.factors)
        self.assertIn("rule-tuning-weak", r.factors)
        self.assertIn("alert-unacknowledged", r.factors)

    def test_critical(self):
        src = check_source(LogSource("s1", "firewall", False, 5.0, True))
        rule = check_rule(DetectionRule("r1", "n", False, False, 0.0))
        al = check_alert(Alert("a1", "r1", "critical", False,
                               age_minutes=300.0))
        r = score_siem_risk((src,), (rule,), (al,), False)
        self.assertGreaterEqual(r.score, 70.0)
        self.assertEqual(r.level, "critical")


if __name__ == "__main__":
    unittest.main()
