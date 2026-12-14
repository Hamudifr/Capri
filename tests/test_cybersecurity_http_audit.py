from __future__ import annotations

import http.client
import json
import socket
import threading
import unittest
from unittest.mock import patch
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from labs.cybersecurity.http_header_audit import (
    AuditError, audit_url, evaluate_headers, validate_local_url,
    _format_text, _redact_header_value, _create_loopback_connection,
)


class _Handler(BaseHTTPRequestHandler):
    redirect_to = None
    response_code = 200
    request_methods = []
    request_paths = []
    redirect_map = {}

    def do_HEAD(self):
        type(self).request_methods.append("HEAD")
        type(self).request_paths.append(self.path)
        if self.path in type(self).redirect_map:
            self.send_response(302)
            self.send_header("Location", type(self).redirect_map[self.path])
            self.end_headers()
            return
        if self.path == "/redirect":
            self.send_response(302)
            self.send_header("Location", self.redirect_to or "http://example.com/")
            self.end_headers()
            return
        self.send_response(self.response_code)
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'self'; frame-ancestors 'none'")
        self.send_header("Referrer-Policy", "strict-origin-when-cross-origin")
        self.send_header("Set-Cookie", "session=DO_NOT_LEAK_SESSION_123; HttpOnly; SameSite=Lax")
        self.send_header("Set-Cookie", "csrf=DO_NOT_LEAK_CSRF_456; Secure; HttpOnly; SameSite=None")
        if self.path.startswith("/report-metadata"):
            self.send_header("Location", "/next?LOCATION_QUERY_SENTINEL=redirect-secret")
        self.end_headers()

    def do_GET(self):
        type(self).request_methods.append("GET")
        self.send_response(500)
        self.end_headers()

    def log_message(self, format, *args):
        pass


class LocalHttpAuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base = f"http://127.0.0.1:{cls.server.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=2)

    def test_accepts_only_explicit_loopback_hosts(self):
        for url in ("http://localhost:8000/", "http://127.0.0.1/", "http://[::1]:8000/"):
            self.assertEqual(validate_local_url(url), url)
        for url in (
            "https://example.com/", "file:///etc/passwd", "http://127.0.0.2/",
            "http://user:pass@localhost/", "http://localhost:0/", "http://localhost:99999/",
            "http://localhost:/", "http://[::1]:/",
            "http://localhost/#fragment", "http://localhost.evil.test/",
            "http://127.0.0.1:8080/\r\nX-Test: injected",
        ):
            with self.subTest(url=url), self.assertRaises(AuditError):
                validate_local_url(url)

    def test_reads_headers_without_downloading_body_and_reports_findings(self):
        _Handler.request_methods = []
        report = audit_url(self.base + "/")
        self.assertEqual(report.status_code, 200)
        self.assertEqual(_Handler.request_methods, ["HEAD"])
        codes = {finding.code for finding in report.findings}
        self.assertNotIn("content_type_nosniff", codes)
        self.assertNotIn("content_security_policy", codes)
        self.assertNotIn("cookie_1_httponly", codes)
        self.assertNotIn("cookie_1_secure", codes)  # Secure is not required on HTTP.
        self.assertNotIn("hsts", codes)  # HSTS is only evaluated on HTTPS.

    def test_hostname_resolution_to_non_loopback_is_rejected_before_socket_creation(self):
        external_result = [
            (socket.AF_INET, socket.SOCK_STREAM, socket.IPPROTO_TCP, "", ("203.0.113.9", 80))
        ]
        with patch("labs.cybersecurity.http_header_audit.socket.getaddrinfo", return_value=external_result):
            with patch("labs.cybersecurity.http_header_audit.socket.socket") as socket_factory:
                with self.assertRaises(AuditError):
                    _create_loopback_connection(("localhost", 80), timeout=1)
                socket_factory.assert_not_called()

    def test_hostname_resolution_with_mixed_loopback_and_external_addresses_is_rejected(self):
        mixed_results = [
            (socket.AF_INET, socket.SOCK_STREAM, socket.IPPROTO_TCP, "", ("127.0.0.1", 80)),
            (socket.AF_INET, socket.SOCK_STREAM, socket.IPPROTO_TCP, "", ("203.0.113.9", 80)),
        ]
        with patch("labs.cybersecurity.http_header_audit.socket.getaddrinfo", return_value=mixed_results):
            with patch("labs.cybersecurity.http_header_audit.socket.socket") as socket_factory:
                with self.assertRaises(AuditError):
                    _create_loopback_connection(("localhost", 80), timeout=1)
                socket_factory.assert_not_called()

    def test_redirect_to_non_loopback_is_blocked(self):
        _Handler.redirect_to = "http://example.com/should-not-be-requested"
        try:
            with self.assertRaises(AuditError):
                audit_url(self.base + "/redirect")
        finally:
            _Handler.redirect_to = None

    def test_redirect_to_loopback_with_empty_port_is_blocked(self):
        _Handler.redirect_to = "http://localhost:/should-not-be-requested"
        try:
            with self.assertRaises(AuditError):
                audit_url(self.base + "/redirect")
        finally:
            _Handler.redirect_to = None

    def test_local_redirect_chain_within_limit_is_followed(self):
        _Handler.request_paths = []
        _Handler.redirect_map = {
            "/chain-1": "/chain-2",
            "/chain-2": "/chain-3",
            "/chain-3": "/chain-final",
        }
        try:
            report = audit_url(self.base + "/chain-1")
            self.assertEqual(report.status_code, 200)
            self.assertEqual(
                _Handler.request_paths,
                ["/chain-1", "/chain-2", "/chain-3", "/chain-final"],
            )
        finally:
            _Handler.redirect_map = {}

    def test_redirect_chain_beyond_limit_is_bounded(self):
        _Handler.request_paths = []
        _Handler.redirect_map = {
            "/long-1": "/long-2",
            "/long-2": "/long-3",
            "/long-3": "/long-4",
            "/long-4": "/long-5",
            "/long-5": "/long-final",
        }
        try:
            report = audit_url(self.base + "/long-1")
            self.assertEqual(report.status_code, 302)
            self.assertLessEqual(len(_Handler.request_paths), 4)
            self.assertNotIn("/long-final", _Handler.request_paths)
        finally:
            _Handler.redirect_map = {}

    def test_repeated_redirect_loop_is_bounded(self):
        _Handler.request_paths = []
        _Handler.redirect_map = {
            "/loop-a": "/loop-b",
            "/loop-b": "/loop-a",
        }
        try:
            report = audit_url(self.base + "/loop-a")
            self.assertEqual(report.status_code, 302)
            self.assertLessEqual(len(_Handler.request_paths), 4)
        finally:
            _Handler.redirect_map = {}

    def test_refresh_and_link_header_urls_are_redacted(self):
        refresh = _redact_header_value(
            "Refresh", '0; url="https://localhost/next?token=REFRESH_SECRET#frag"'
        )
        self.assertEqual(refresh, '0; url="https://localhost/next?[REDACTED]"')
        self.assertNotIn("REFRESH_SECRET", refresh)
        link = _redact_header_value(
            "Link",
            '<https://localhost/a?code=LINK_SECRET>; rel="next", </b?token=SECOND_SECRET>; rel="alternate"',
        )
        self.assertEqual(
            link,
            '<https://localhost/a?[REDACTED]>; rel="next", </b?[REDACTED]>; rel="alternate"',
        )
        self.assertNotIn("LINK_SECRET", link)
        self.assertNotIn("SECOND_SECRET", link)
        self.assertEqual(_redact_header_value("Link", "<broken; rel=next"), "[REDACTED URL]")

    def test_http_error_status_still_returns_headers(self):
        _Handler.response_code = 404
        try:
            report = audit_url(self.base + "/missing")
            self.assertEqual(report.status_code, 404)
        finally:
            _Handler.response_code = 200

    def test_hsts_is_only_required_for_https_and_disabled_hsts_is_flagged(self):
        http_findings = {item.code for item in evaluate_headers({}, "http")}
        https_findings = {item.code for item in evaluate_headers({}, "https")}
        self.assertNotIn("hsts", http_findings)
        self.assertIn("hsts", https_findings)
        active = {
            "X-Content-Type-Options": "nosniff",
            "Content-Security-Policy": "default-src 'self'; frame-ancestors 'none'",
            "Strict-Transport-Security": "max-age=31536000",
        }
        self.assertNotIn("hsts", {item.code for item in evaluate_headers(active, "https")})
        active["Strict-Transport-Security"] = "max-age=0"
        self.assertIn("hsts", {item.code for item in evaluate_headers(active, "https")})

    def test_recognizes_a_strong_header_profile(self):
        headers = {
            "X-Content-Type-Options": "nosniff",
            "Content-Security-Policy": "default-src 'self'; frame-ancestors 'none'",
            "Referrer-Policy": "no-referrer",
            "Permissions-Policy": "camera=(), microphone=()",
            "Strict-Transport-Security": "max-age=31536000",
        }
        findings = evaluate_headers(headers, "https")
        self.assertFalse(any(item.severity == "WARN" for item in findings))

    def test_samesite_none_requires_secure_without_matching_cookie_value_text(self):
        missing_secure = {item.code for item in evaluate_headers(
            {"Set-Cookie": "session=abc; HttpOnly; SameSite=None"}, "https"
        )}
        self.assertIn("cookie_1_samesite_secure", missing_secure)
        safe_cookie = {item.code for item in evaluate_headers(
            {"Set-Cookie": "session=abc; HttpOnly; SameSite=None; Secure"}, "https"
        )}
        self.assertNotIn("cookie_1_samesite_secure", safe_cookie)
        misleading_value = {item.code for item in evaluate_headers(
            {"Set-Cookie": "session=samesite=none; HttpOnly; SameSite=Lax"}, "https"
        )}
        self.assertNotIn("cookie_1_samesite_secure", misleading_value)

    def test_request_parser_errors_are_reported_as_audit_errors(self):
        with patch("labs.cybersecurity.http_header_audit._build_opener") as build:
            build.return_value.open.side_effect = ValueError("malformed request")
            with self.assertRaises(AuditError):
                audit_url(self.base + "/")
        with patch("labs.cybersecurity.http_header_audit._build_opener") as build:
            build.return_value.open.side_effect = http.client.BadStatusLine("not HTTP")
            with self.assertRaises(AuditError):
                audit_url(self.base + "/")


    def test_report_redacts_multiple_cookie_values_but_preserves_attributes(self):
        report = audit_url(self.base + "/")
        serialized = str(report.to_dict())
        self.assertNotIn("DO_NOT_LEAK_SESSION_123", serialized)
        self.assertNotIn("DO_NOT_LEAK_CSRF_456", serialized)
        cookie_headers = [
            value for name, value in report.headers if name.lower() == "set-cookie"
        ]
        self.assertEqual(len(cookie_headers), 2)
        self.assertIn("session=[REDACTED]", cookie_headers[0])
        self.assertIn("HttpOnly", cookie_headers[0])
        self.assertIn("SameSite=Lax", cookie_headers[0])
        self.assertIn("csrf=[REDACTED]", cookie_headers[1])
        self.assertIn("Secure", cookie_headers[1])
        self.assertIn("SameSite=None", cookie_headers[1])
        codes = {finding.code for finding in report.findings}
        self.assertNotIn("cookie_1_httponly", codes)
        self.assertNotIn("cookie_2_httponly", codes)
        self.assertNotIn("cookie_2_samesite_secure", codes)

    def test_report_redacts_url_queries_and_location_headers(self):
        _Handler.request_paths = []
        requested = (
            self.base
            + "/report-metadata?REQUEST_QUERY_SENTINEL=request-secret%2Fvalue"
        )
        report = audit_url(requested)

        # The real request still receives the caller's original query string.
        self.assertEqual(
            _Handler.request_paths,
            ["/report-metadata?REQUEST_QUERY_SENTINEL=request-secret%2Fvalue"],
        )
        self.assertEqual(
            report.requested_url, self.base + "/report-metadata?[REDACTED]"
        )
        self.assertEqual(
            report.final_url, self.base + "/report-metadata?[REDACTED]"
        )

        location_values = [
            value for name, value in report.headers if name.lower() == "location"
        ]
        self.assertEqual(location_values, ["/next?[REDACTED]"])

        serialized = json.dumps(report.to_dict())
        text_output = _format_text(report)
        for output in (serialized, text_output):
            self.assertNotIn("REQUEST_QUERY_SENTINEL", output)
            self.assertNotIn("request-secret", output)
            self.assertNotIn("LOCATION_QUERY_SENTINEL", output)
            self.assertNotIn("redirect-secret", output)

        # Absolute and relative URL references are sanitized consistently.
        self.assertEqual(
            _redact_header_value(
                "Location", "https://user:pass@localhost/callback?code=secret"
            ),
            "https://localhost/callback?[REDACTED]",
        )
        self.assertEqual(
            _redact_header_value("Content-Location", "../next?token=secret"),
            "../next?[REDACTED]",
        )

    def test_timeout_is_bounded(self):
        with self.assertRaises(AuditError):
            audit_url(self.base + "/", timeout=11)


if __name__ == "__main__":
    unittest.main()
