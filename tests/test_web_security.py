"""Tests for S38 — web/application security (capri_runtime.web_security)."""

from __future__ import annotations

import unittest

from capri_runtime.web_security import (
    OWASP_TOP_10,
    SECURITY_HEADERS,
    WebSecurityError,
    detect_injection,
    detect_path_traversal,
    detect_xss,
    generate_csrf_token,
    is_hardened,
    is_injection_risk,
    is_safe_url,
    is_traversal_risk,
    is_xss_risk,
    owasp_category,
    security_headers_report,
    safe_url_or_error,
    validate_csrf_token,
)


class TestOWASPModel(unittest.TestCase):
    def test_category_lookup(self) -> None:
        self.assertEqual(owasp_category("A03"), "Injection")
        self.assertEqual(owasp_category("a10"), "Server-Side Request Forgery (SSRF)")

    def test_unknown_category(self) -> None:
        with self.assertRaises(WebSecurityError):
            owasp_category("A99")

    def test_top10_complete(self) -> None:
        self.assertEqual(len(OWASP_TOP_10), 10)


class TestInjectionDetection(unittest.TestCase):
    def test_sql_injection_detected(self) -> None:
        self.assertIn("sql_union", detect_injection("1 UNION SELECT * FROM users"))
        self.assertIn("sql_or", detect_injection("x OR 1=1"))
        self.assertTrue(is_injection_risk("'; DROP TABLE users; --"))

    def test_command_injection_detected(self) -> None:
        self.assertIn("command_substitution", detect_injection("$(whoami)"))

    def test_benign_input_clean(self) -> None:
        self.assertEqual(detect_injection("hello world 123"), [])
        self.assertFalse(is_injection_risk("just a normal sentence"))


class TestXSSDetection(unittest.TestCase):
    def test_script_detected(self) -> None:
        self.assertIn("script_tag", detect_xss("<script>alert(1)</script>"))
        self.assertIn("event_handler", detect_xss("<img src=x onerror=alert(1)>"))
        self.assertTrue(is_xss_risk("javascript:alert(1)"))

    def test_benign_input_clean(self) -> None:
        self.assertEqual(detect_xss("hello <b>world</b>"), [])


class TestPathTraversal(unittest.TestCase):
    def test_traversal_detected(self) -> None:
        self.assertIn("dotdot_slash", detect_path_traversal("../../etc/passwd"))
        self.assertIn("url_encoded", detect_path_traversal("%2e%2e%2fetc%2fpasswd"))
        self.assertTrue(is_traversal_risk("..\\..\\windows\\system32"))

    def test_benign_input_clean(self) -> None:
        self.assertEqual(detect_path_traversal("report/2026/q4.pdf"), [])


class TestCSRF(unittest.TestCase):
    def test_token_generate_and_validate(self) -> None:
        token = generate_csrf_token()
        self.assertTrue(validate_csrf_token(token, token))

    def test_token_mismatch_rejected(self) -> None:
        self.assertFalse(validate_csrf_token("token-a", "token-b"))
        self.assertFalse(validate_csrf_token("", "token-b"))

    def test_tokens_unique(self) -> None:
        self.assertNotEqual(generate_csrf_token(), generate_csrf_token())


class TestSecurityHeaders(unittest.TestCase):
    def test_missing_headers_reported(self) -> None:
        missing = security_headers_report({})
        self.assertEqual(len(missing), len(SECURITY_HEADERS))

    def test_full_set_is_hardened(self) -> None:
        present = {name: policy for name, policy in SECURITY_HEADERS.items()}
        self.assertTrue(is_hardened(present))

    def test_misconfigured_x_frame_detected(self) -> None:
        present = {name: policy for name, policy in SECURITY_HEADERS.items()}
        present["X-Frame-Options"] = "ALLOWALL"
        self.assertIn("X-Frame-Options", security_headers_report(present))

    def test_case_insensitive_matching(self) -> None:
        present = {name.upper(): policy for name, policy in SECURITY_HEADERS.items()}
        self.assertTrue(is_hardened(present))


class TestURLSafety(unittest.TestCase):
    def test_http_https_safe(self) -> None:
        self.assertTrue(is_safe_url("https://example.com/path"))
        self.assertTrue(is_safe_url("http://example.com"))

    def test_unsafe_schemes_blocked(self) -> None:
        for url in ("javascript:alert(1)", "data:text/html,<script>", "file:///etc/passwd"):
            self.assertFalse(is_safe_url(url))

    def test_safe_url_or_error(self) -> None:
        self.assertEqual(safe_url_or_error("https://x.example"), "https://x.example")
        with self.assertRaises(WebSecurityError):
            safe_url_or_error("javascript:alert(1)")


if __name__ == "__main__":
    unittest.main()
