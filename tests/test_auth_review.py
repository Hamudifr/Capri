"""Tests for the OAuth/CSRF review checker (Notion skill S17)."""
from __future__ import annotations

import unittest

from capri_runtime.auth_review import (
    AuthReviewError,
    OAuthReviewer,
    ReviewFinding,
)


class RedirectTests(unittest.TestCase):
    def setUp(self) -> None:
        self.reviewer = OAuthReviewer()

    def test_matching_redirect_passes(self) -> None:
        cfg = {
            "redirect_uri": "https://app.example.com/callback",
            "registered_redirect_uri": "https://app.example.com/callback",
            "state": "xyz123",
            "flow": "authorization_code",
            "code_challenge": "abc",
            "code_challenge_method": "S256",
        }
        report = self.reviewer.review(cfg)
        self.assertTrue(report.passed)
        self.assertEqual(report.critical_count, 0)

    def test_redirect_mismatch_flagged(self) -> None:
        cfg = {
            "redirect_uri": "https://evil.example.com/callback",
            "registered_redirect_uri": "https://app.example.com/callback",
            "state": "xyz",
        }
        report = self.reviewer.review(cfg)
        self.assertFalse(report.passed)
        self.assertTrue(any(f.rule == "redirect" and f.severity == "critical"
                            for f in report.findings))

    def test_scheme_drift_flagged(self) -> None:
        cfg = {
            "redirect_uri": "http://app.example.com/callback",
            "registered_redirect_uri": "https://app.example.com/callback",
            "state": "xyz",
        }
        report = self.reviewer.review(cfg)
        self.assertFalse(report.passed)

    def test_path_drift_flagged(self) -> None:
        cfg = {
            "redirect_uri": "https://app.example.com/other",
            "registered_redirect_uri": "https://app.example.com/callback",
            "state": "xyz",
        }
        report = self.reviewer.review(cfg)
        self.assertFalse(report.passed)

    def test_open_redirector_flagged(self) -> None:
        cfg = {"redirect_uri": "/callback", "state": "xyz"}
        report = self.reviewer.review(cfg)
        self.assertFalse(report.passed)
        self.assertTrue(any("open redirector" in f.message for f in report.findings))

    def test_wildcard_redirect_flagged(self) -> None:
        cfg = {"redirect_uri": "https://*.example.com/cb", "state": "xyz"}
        report = self.reviewer.review(cfg)
        self.assertFalse(report.passed)

    def test_missing_redirect_flagged(self) -> None:
        cfg = {"state": "xyz"}
        report = self.reviewer.review(cfg)
        self.assertFalse(report.passed)

    def test_malformed_registered_redirect_flagged(self) -> None:
        cfg = {
            "redirect_uri": "https://app.example.com/cb",
            "registered_redirect_uri": "not-a-url",
            "state": "xyz",
        }
        report = self.reviewer.review(cfg)
        self.assertFalse(report.passed)


class CsrfTests(unittest.TestCase):
    def setUp(self) -> None:
        self.reviewer = OAuthReviewer()

    def test_missing_state_flagged(self) -> None:
        cfg = {"redirect_uri": "https://app.example.com/cb"}
        report = self.reviewer.review(cfg)
        self.assertFalse(report.passed)
        self.assertTrue(any(f.rule == "csrf" and f.severity == "critical"
                            for f in report.findings))

    def test_state_present_passes(self) -> None:
        cfg = {"redirect_uri": "https://app.example.com/cb", "state": "abc"}
        report = self.reviewer.review(cfg)
        self.assertTrue(any(f.rule == "csrf" and f.severity == "pass"
                            for f in report.findings))


class PkceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.reviewer = OAuthReviewer()

    def test_ac_flow_without_pkce_flagged(self) -> None:
        cfg = {
            "redirect_uri": "https://app.example.com/cb",
            "state": "abc",
            "flow": "authorization_code",
        }
        report = self.reviewer.review(cfg)
        self.assertFalse(report.passed)
        self.assertTrue(any(f.rule == "pkce" and f.severity == "critical"
                            for f in report.findings))

    def test_ac_flow_with_pkce_passes(self) -> None:
        cfg = {
            "redirect_uri": "https://app.example.com/cb",
            "state": "abc",
            "flow": "authorization_code",
            "code_challenge": "xyz",
            "code_challenge_method": "S256",
        }
        report = self.reviewer.review(cfg)
        self.assertTrue(any(f.rule == "pkce" and f.severity == "pass"
                            for f in report.findings))

    def test_unsupported_pkce_method_warning(self) -> None:
        cfg = {
            "redirect_uri": "https://app.example.com/cb",
            "state": "abc",
            "flow": "authorization_code",
            "code_challenge": "xyz",
            "code_challenge_method": "MD5",
        }
        report = self.reviewer.review(cfg)
        self.assertTrue(any(f.rule == "pkce" and f.severity == "warning"
                            for f in report.findings))


class IssuerAndCodeTests(unittest.TestCase):
    def setUp(self) -> None:
        self.reviewer = OAuthReviewer()

    def test_issuer_mismatch_flagged(self) -> None:
        cfg = {
            "redirect_uri": "https://app.example.com/cb",
            "state": "abc",
            "expected_issuer": "https://idp.example.com",
            "token_issuer": "https://evil.example.com",
        }
        report = self.reviewer.review(cfg)
        self.assertFalse(report.passed)
        self.assertTrue(any(f.rule == "issuer" for f in report.findings))

    def test_code_from_other_redirect_flagged(self) -> None:
        cfg = {
            "redirect_uri": "https://app.example.com/cb",
            "state": "abc",
            "code_from_other_redirect": True,
        }
        report = self.reviewer.review(cfg)
        self.assertFalse(report.passed)
        self.assertTrue(any(f.rule == "code-binding" for f in report.findings))


class ValidationTests(unittest.TestCase):
    def test_non_mapping_config_rejected(self) -> None:
        with self.assertRaises(AuthReviewError):
            OAuthReviewer().review("not-a-dict")  # type: ignore[arg-type]

    def test_finding_severity_validated(self) -> None:
        with self.assertRaises(AuthReviewError):
            ReviewFinding("rule", "bad", "msg")

    def test_report_id_and_passed(self) -> None:
        report = OAuthReviewer().review(
            {"redirect_uri": "https://a.example.com/cb", "state": "x"})
        self.assertTrue(report.review_id.startswith("auth-review-"))
        self.assertIsInstance(report.passed, bool)


if __name__ == "__main__":
    unittest.main()
