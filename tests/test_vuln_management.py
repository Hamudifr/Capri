"""Tests for S85 — vulnerability management."""

from __future__ import annotations

import unittest

from capri_runtime.vuln_management import (
    Asset,
    RemediationVerdict,
    Severity,
    VulnError,
    Vulnerability,
    VulnManager,
    cvss_score,
    parse_cvss,
    severity_for,
)


class TestCVSS(unittest.TestCase):
    def test_known_scores(self) -> None:
        # CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H = 9.6 critical
        vector = parse_cvss("CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H")
        self.assertEqual(cvss_score(vector), 9.6)
        self.assertEqual(severity_for(9.6), Severity.CRITICAL)

    def test_low_score(self) -> None:
        vector = parse_cvss("CVSS:3.1/AV:A/AC:H/PR:H/UI:R/S:U/C:L/I:N/A:N")
        score = cvss_score(vector)
        self.assertLess(score, 4.0)
        self.assertGreater(score, 0.0)
        self.assertEqual(severity_for(score), Severity.LOW)

    def test_none_score(self) -> None:
        vector = parse_cvss("CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:N/I:N/A:N")
        self.assertEqual(cvss_score(vector), 0.0)
        self.assertEqual(severity_for(0.0), Severity.NONE)

    def test_invalid_vector(self) -> None:
        with self.assertRaises(VulnError):
            parse_cvss("CVSS:3.1/AV:X/AC:L/PR:N/UI:N/S:U/C:N/I:N/A:N")
        with self.assertRaises(VulnError):
            parse_cvss("CVSS:3.1/AV:N/AC:L")


class TestVulnerability(unittest.TestCase):
    def test_record(self) -> None:
        vector = parse_cvss("CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H")
        vuln = Vulnerability("CVE-2024-0001", "rce", vector)
        self.assertEqual(vuln.score, 9.6)
        self.assertEqual(vuln.severity, Severity.CRITICAL)


class TestExposure(unittest.TestCase):
    def test_risk_score(self) -> None:
        manager = VulnManager()
        vector = parse_cvss("CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H")
        vuln = Vulnerability("V1", "rce", vector)
        manager.register(vuln)
        exposure = manager.assign("V1", Asset("a1", "web", criticality=1.0,
                                             internet_facing=True))
        # 9.6 * (1 + 1*2) * 2 = 57.6 -> critical
        self.assertEqual(exposure.risk_level, "critical")

    def test_low_exposure(self) -> None:
        manager = VulnManager()
        vector = parse_cvss("CVSS:3.1/AV:A/AC:H/PR:H/UI:R/S:U/C:L/I:N/A:N")
        vuln = Vulnerability("V1", "low", vector)
        manager.register(vuln)
        exposure = manager.assign("V1", Asset("a1", "internal",
                                             criticality=0.2))
        self.assertEqual(exposure.risk_level, "low")


class TestSLA(unittest.TestCase):
    def test_compliant(self) -> None:
        manager = VulnManager()
        vector = parse_cvss("CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H")
        vuln = Vulnerability("V1", "rce", vector, discovered=0.0)
        manager.register(vuln)
        verdict: RemediationVerdict = manager.check_sla("V1", now=5.0)
        self.assertTrue(verdict.compliant)
        self.assertFalse(verdict.breached)
        self.assertEqual(verdict.target_days, 7)

    def test_breach(self) -> None:
        manager = VulnManager()
        vector = parse_cvss("CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H")
        vuln = Vulnerability("V1", "rce", vector, discovered=0.0)
        manager.register(vuln)
        verdict = manager.check_sla("V1", now=30.0)
        self.assertTrue(verdict.breached)
        self.assertIn(vuln, manager.breach_report(now=30.0))

    def test_resolved_not_breached(self) -> None:
        manager = VulnManager()
        vector = parse_cvss("CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H")
        vuln = Vulnerability("V1", "rce", vector, discovered=0.0)
        manager.register(vuln)
        manager.resolve("V1")
        verdict = manager.check_sla("V1", now=100.0)
        self.assertTrue(verdict.compliant)

    def test_prioritize_and_rate(self) -> None:
        manager = VulnManager()
        v1 = Vulnerability("V1", "rce",
                           parse_cvss("CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H"))
        v2 = Vulnerability("V2", "low",
                           parse_cvss("CVSS:3.1/AV:A/AC:H/PR:H/UI:R/S:U/C:N/I:N/A:N"))
        manager.register(v1)
        manager.register(v2)
        manager.assign("V1", Asset("a1", "web", internet_facing=True))
        manager.assign("V2", Asset("a2", "internal", criticality=0.2))
        ordered = manager.prioritize()
        self.assertEqual(ordered[0].vulnerability.vuln_id, "V1")
        manager.resolve("V1")
        self.assertAlmostEqual(manager.remediation_rate(), 0.5)

    def test_unknown(self) -> None:
        manager = VulnManager()
        with self.assertRaises(VulnError):
            manager.assign("ghost", Asset("a", "x"))
        with self.assertRaises(VulnError):
            manager.check_sla("ghost", 1.0)


if __name__ == "__main__":
    unittest.main()
