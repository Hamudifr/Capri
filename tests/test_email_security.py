"""Tests for S52 — email security."""

from __future__ import annotations

import unittest

from capri_runtime.email_security import (
    AuthResult,
    DomainReputation,
    EmailAuthReport,
    ReputationRegistry,
    analyze_url,
    evaluate_auth,
    is_phishing_url,
)


class TestEmailAuth(unittest.TestCase):
    def _report(self, spf: str, dkim: str, dmarc: str) -> EmailAuthReport:
        return evaluate_auth(
            AuthResult("SPF", spf),
            AuthResult("DKIM", dkim),
            AuthResult("DMARC", dmarc),
        )

    def test_authenticated_email(self) -> None:
        report = self._report("pass", "pass", "pass")
        self.assertTrue(report.is_authenticated())
        self.assertEqual(report.risk_score(), 0)

    def test_failed_spf(self) -> None:
        report = self._report("fail", "pass", "pass")
        self.assertFalse(report.is_authenticated())
        self.assertEqual(report.risk_score(), 40)

    def test_softfail_scores(self) -> None:
        report = self._report("softfail", "neutral", "pass")
        self.assertEqual(report.risk_score(), 30)

    def test_all_fail_critical(self) -> None:
        report = self._report("fail", "fail", "fail")
        self.assertFalse(report.is_authenticated())
        self.assertEqual(report.risk_score(), 120)


class TestPhishingURL(unittest.TestCase):
    def test_suspicious_tld(self) -> None:
        report = analyze_url("https://update-account.zip/verify")
        self.assertTrue(report.suspicious)
        self.assertTrue(any("TLD" in r for r in report.reasons))

    def test_ip_hosted(self) -> None:
        report = analyze_url("https://192.168.1.1/login")
        self.assertTrue(report.suspicious)
        self.assertIn("IP-hosted URL", report.reasons)

    def test_http_cleartext(self) -> None:
        report = analyze_url("http://example.com/login")
        self.assertTrue(report.suspicious)
        self.assertIn("cleartext HTTP", report.reasons)

    def test_embedded_credentials(self) -> None:
        report = analyze_url("https://user@example.com/path")
        self.assertTrue(report.suspicious)
        self.assertIn("embedded credentials (user@host)", report.reasons)

    def test_punycode(self) -> None:
        report = analyze_url("https://xn--evil-example.com/path")
        self.assertTrue(report.suspicious)
        self.assertIn("punycode domain (possible homograph)", report.reasons)

    def test_clean_url(self) -> None:
        self.assertFalse(is_phishing_url("https://example.com/login"))


class TestReputation(unittest.TestCase):
    def test_classification(self) -> None:
        self.assertEqual(DomainReputation("a.com", 90).classify(), "trusted")
        self.assertEqual(DomainReputation("b.com", 60).classify(), "neutral")
        self.assertEqual(DomainReputation("c.com", 30).classify(), "suspicious")
        self.assertEqual(DomainReputation("d.com", 5).classify(), "malicious")

    def test_blocked(self) -> None:
        self.assertTrue(DomainReputation("d.com", 5).classify() == "malicious")
        self.assertTrue(DomainReputation("c.com", 30).is_blocked)

    def test_registry(self) -> None:
        registry = ReputationRegistry()
        registry.add(DomainReputation("bad.com", 10))
        self.assertTrue(registry.is_blocked("bad.com"))
        self.assertFalse(registry.is_blocked("good.com"))  # unknown = not blocked
        self.assertEqual(registry.get("bad.com").classification, "malicious")


if __name__ == "__main__":
    unittest.main()
