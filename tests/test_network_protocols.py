"""Tests for S45 — network protocol security (DNS, HTTP, protocol profiles)."""

from __future__ import annotations

import unittest

from capri_runtime.network_protocols import (
    DNS_RCODES,
    DNS_RECORD_TYPES,
    DNSMessage,
    DNSRecord,
    PROTOCOL_PROFILES,
    ProtocolSecurityError,
    high_risk_protocols,
    is_cache_safe,
    is_credential_safe,
    is_response_spoofed,
    is_safe_method,
    is_valid_http_url,
    method_security,
    protocol_profile,
    requires_csrf_protection,
    validate_dnssec,
)


class TestDNS(unittest.TestCase):
    def test_record_types(self) -> None:
        for rtype in ("A", "AAAA", "MX", "TXT", "CNAME", "NS", "PTR", "SOA", "SRV", "CAA"):
            self.assertIn(rtype, DNS_RECORD_TYPES)

    def test_unknown_record_type(self) -> None:
        with self.assertRaises(ProtocolSecurityError):
            DNSRecord("example.com", "WACKY", "value")

    def test_message_validation(self) -> None:
        with self.assertRaises(ProtocolSecurityError):
            DNSMessage(70000, "example.com")  # ID out of range
        with self.assertRaises(ProtocolSecurityError):
            DNSMessage(1, "example.com", rcode="BOGUS")

    def test_spoofed_response_detected(self) -> None:
        query = DNSMessage(100, "example.com")
        ok = DNSMessage(100, "example.com", is_response=True)
        self.assertFalse(is_response_spoofed(query, ok))
        bad_id = DNSMessage(200, "example.com", is_response=True)
        self.assertTrue(is_response_spoofed(query, bad_id))
        bad_question = DNSMessage(100, "evil.com", is_response=True)
        self.assertTrue(is_response_spoofed(query, bad_question))

    def test_dnssec_validation(self) -> None:
        status = validate_dnssec(DNSMessage(1, "x"), signed=False, signature_present=False)
        self.assertTrue(status.validated)
        status = validate_dnssec(DNSMessage(1, "x"), signed=True, signature_present=False)
        self.assertFalse(status.validated)
        self.assertIn("signature missing", status.reason)
        status = validate_dnssec(DNSMessage(1, "x"), signed=True, signature_present=True)
        self.assertTrue(status.validated)

    def test_rcodes(self) -> None:
        self.assertIn("NXDOMAIN", DNS_RCODES)
        self.assertIn("SERVFAIL", DNS_RCODES)


class TestHTTPMethods(unittest.TestCase):
    def test_method_security(self) -> None:
        self.assertEqual(method_security("GET"), "safe")
        self.assertEqual(method_security("POST"), "unsafe")

    def test_safe_methods(self) -> None:
        for method in ("GET", "HEAD", "OPTIONS", "TRACE"):
            self.assertTrue(is_safe_method(method))
            self.assertTrue(is_cache_safe(method))

    def test_csrf_protection_required(self) -> None:
        for method in ("POST", "PUT", "DELETE", "PATCH"):
            self.assertTrue(requires_csrf_protection(method))
        self.assertFalse(requires_csrf_protection("GET"))

    def test_unknown_method(self) -> None:
        with self.assertRaises(ProtocolSecurityError):
            method_security("FLY")


class TestProtocolProfiles(unittest.TestCase):
    def test_credential_safety(self) -> None:
        self.assertTrue(is_credential_safe("SSH"))
        self.assertTrue(is_credential_safe("HTTPS"))
        self.assertFalse(is_credential_safe("FTP"))   # cleartext creds
        self.assertFalse(is_credential_safe("Telnet"))
        self.assertFalse(is_credential_safe("HTTP"))

    def test_high_risk_protocols(self) -> None:
        risky = high_risk_protocols()
        self.assertIn("FTP", risky)
        self.assertIn("Telnet", risky)
        self.assertNotIn("HTTPS", risky)

    def test_profile_lookup(self) -> None:
        profile = protocol_profile("https")
        self.assertEqual(profile.port, 443)
        self.assertTrue(profile.encrypts)

    def test_unknown_protocol(self) -> None:
        with self.assertRaises(ProtocolSecurityError):
            protocol_profile("QRP")

    def test_registry_size(self) -> None:
        self.assertGreater(len(PROTOCOL_PROFILES), 8)


class TestURLValidation(unittest.TestCase):
    def test_valid_urls(self) -> None:
        self.assertTrue(is_valid_http_url("https://example.com/path"))
        self.assertTrue(is_valid_http_url("http://localhost:8080"))

    def test_invalid_urls(self) -> None:
        self.assertFalse(is_valid_http_url("ftp://example.com"))
        self.assertFalse(is_valid_http_url("https://"))  # no host
        self.assertFalse(is_valid_http_url("https://ex\x00ample.com"))  # control char


if __name__ == "__main__":
    unittest.main()
