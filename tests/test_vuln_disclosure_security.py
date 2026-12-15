"""Tests for S166 vulnerability disclosure and bug-bounty security."""

import unittest

from capri_runtime.vuln_disclosure_security import (
    DisclosureError,
    DisclosurePolicy,
    DisclosureTimeline,
    VulnerabilityFinding,
    check_finding,
    check_policy,
    check_timeline,
    score_disclosure_risk,
)


class TestModel(unittest.TestCase):
    def test_finding(self):
        f = VulnerabilityFinding("f1", "high", True, True, True)
        self.assertEqual(f.finding_id, "f1")

    def test_finding_invalid_severity(self):
        with self.assertRaises(DisclosureError):
            VulnerabilityFinding("f1", "severe", True, True, True)

    def test_policy(self):
        p = DisclosurePolicy("p1", True, True, True, 90.0)
        self.assertEqual(p.policy_id, "p1")

    def test_timeline(self):
        t = DisclosureTimeline("t1", "f1", 0.0, 30.0, 60.0)
        self.assertEqual(t.timeline_id, "t1")


class TestFinding(unittest.TestCase):
    def test_safe(self):
        v = check_finding(VulnerabilityFinding("f1", "high", True, True,
                                               True))
        self.assertTrue(v.safe)

    def test_untrusted_reporter(self):
        v = check_finding(VulnerabilityFinding("f1", "high", False, True,
                                               True))
        self.assertIn("reporter-untrusted", v.reasons)

    def test_not_reproducible(self):
        v = check_finding(VulnerabilityFinding("f1", "high", True, False,
                                               True))
        self.assertIn("finding-not-reproducible", v.reasons)

    def test_incomplete_details(self):
        v = check_finding(VulnerabilityFinding("f1", "high", True, True,
                                               False))
        self.assertIn("finding-details-incomplete", v.reasons)


class TestPolicy(unittest.TestCase):
    def test_safe(self):
        v = check_policy(DisclosurePolicy("p1", True, True, True, 90.0))
        self.assertTrue(v.safe)

    def test_no_safe_harbor(self):
        v = check_policy(DisclosurePolicy("p1", False, True, True, 90.0))
        self.assertIn("no-safe-harbor", v.reasons)

    def test_no_coordinated(self):
        v = check_policy(DisclosurePolicy("p1", True, False, True, 90.0))
        self.assertIn("no-coordinated-disclosure", v.reasons)

    def test_no_public_path(self):
        v = check_policy(DisclosurePolicy("p1", True, True, False, 90.0))
        self.assertIn("no-public-disclosure-path", v.reasons)

    def test_short_fix_window(self):
        v = check_policy(DisclosurePolicy("p1", True, True, True, 10.0))
        self.assertIn("fix-window-too-short", v.reasons)


class TestTimeline(unittest.TestCase):
    def test_safe(self):
        t = DisclosureTimeline("t1", "f1", 0.0, 30.0, 60.0)
        v = check_timeline(t, 90.0)
        self.assertTrue(v.safe)

    def test_fix_before_report(self):
        t = DisclosureTimeline("t1", "f1", 30.0, 10.0, 60.0)
        v = check_timeline(t, 90.0)
        self.assertIn("fix-before-report", v.reasons)

    def test_disclosed_before_fixed(self):
        t = DisclosureTimeline("t1", "f1", 0.0, 30.0, 10.0)
        v = check_timeline(t, 90.0)
        self.assertIn("disclosed-before-fixed", v.reasons)

    def test_fix_overdue(self):
        t = DisclosureTimeline("t1", "f1", 0.0, 100.0, 120.0)
        v = check_timeline(t, 90.0)
        self.assertIn("fix-overdue", v.reasons)


class TestRisk(unittest.TestCase):
    def _clean(self):
        f = check_finding(VulnerabilityFinding("f1", "high", True, True,
                                               True))
        p = check_policy(DisclosurePolicy("p1", True, True, True, 90.0))
        t = check_timeline(DisclosureTimeline("t1", "f1", 0.0, 30.0, 60.0),
                           90.0)
        return score_disclosure_risk(f, p, t, False)

    def test_clean(self):
        r = self._clean()
        self.assertLess(r.score, 20.0)
        self.assertEqual(r.level, "low")

    def test_public_before_fix(self):
        f = check_finding(VulnerabilityFinding("f1", "high", True, True,
                                               True))
        p = check_policy(DisclosurePolicy("p1", True, True, True, 90.0))
        t = check_timeline(DisclosureTimeline("t1", "f1", 0.0, 30.0, 60.0),
                           90.0)
        r = score_disclosure_risk(f, p, t, True)
        self.assertIn("public-before-fix", r.factors)

    def test_bad_policy_timeline(self):
        f = check_finding(VulnerabilityFinding("f1", "high", True, True,
                                               True))
        p = check_policy(DisclosurePolicy("p1", False, False, False, 5.0))
        t = check_timeline(DisclosureTimeline("t1", "f1", 0.0, 100.0,
                                              120.0), 90.0)
        r = score_disclosure_risk(f, p, t, False)
        self.assertIn("no-safe-harbor", r.factors)
        self.assertIn("fix-overdue", r.factors)

    def test_critical(self):
        f = check_finding(VulnerabilityFinding("f1", "critical", False,
                                               False, False))
        p = check_policy(DisclosurePolicy("p1", False, False, False, 1.0))
        t = check_timeline(DisclosureTimeline("t1", "f1", 30.0, 10.0,
                                              5.0), 90.0)
        r = score_disclosure_risk(f, p, t, True)
        self.assertGreaterEqual(r.score, 70.0)
        self.assertEqual(r.level, "critical")


if __name__ == "__main__":
    unittest.main()
