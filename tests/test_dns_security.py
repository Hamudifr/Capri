"""Tests for S86 — DNS security."""

from __future__ import annotations

import unittest

from capri_runtime.dns_security import (
    DNSAnomaly,
    DNSAnomalyReport,
    DNSRecord,
    DNSQuery,
    DNSSECStatus,
    DNSSecurityError,
    DNSZone,
    QueryLog,
    ZoneTransferVerdict,
    analyze_dns_traffic,
    check_zone_transfer,
    validate_dnssec,
)


class TestZone(unittest.TestCase):
    def test_invalid_type(self) -> None:
        with self.assertRaises(DNSSecurityError):
            DNSRecord("x", "BOGUS", "v")

    def test_by_type(self) -> None:
        zone = DNSZone("example.com")
        zone.add(DNSRecord("example.com", "A", "1.2.3.4"))
        zone.add(DNSRecord("example.com", "MX", "mail.example.com"))
        self.assertEqual(len(zone.by_type("A")), 1)
        self.assertEqual(zone.find("example.com", "MX").value,
                         "mail.example.com")


class TestDNSSEC(unittest.TestCase):
    def test_no_dnssec(self) -> None:
        zone = DNSZone("x.com")
        zone.add(DNSRecord("x.com", "A", "1.2.3.4"))
        verdict = validate_dnssec(zone)
        self.assertEqual(verdict.status, DNSSECStatus.INSECURE)

    def test_secure(self) -> None:
        zone = DNSZone("x.com")
        zone.add(DNSRecord("x.com", "A", "1.2.3.4", signed=True))
        zone.add(DNSRecord("x.com", "DNSKEY", "key-abc"))
        zone.add(DNSRecord("x.com", "RRSIG", "sig"))
        verdict = validate_dnssec(zone, trust_anchor="key-abc")
        self.assertEqual(verdict.status, DNSSECStatus.SECURE)

    def test_no_trust_anchor(self) -> None:
        zone = DNSZone("x.com")
        zone.add(DNSRecord("x.com", "A", "1.2.3.4", signed=True))
        zone.add(DNSRecord("x.com", "DNSKEY", "key-abc"))
        zone.add(DNSRecord("x.com", "RRSIG", "sig"))
        verdict = validate_dnssec(zone)
        self.assertEqual(verdict.status, DNSSECStatus.INSECURE)

    def test_bogus_unsigned(self) -> None:
        zone = DNSZone("x.com")
        zone.add(DNSRecord("x.com", "A", "1.2.3.4", signed=False))
        zone.add(DNSRecord("x.com", "DNSKEY", "key-abc"))
        zone.add(DNSRecord("x.com", "RRSIG", "sig"))
        verdict = validate_dnssec(zone, trust_anchor="key-abc")
        self.assertEqual(verdict.status, DNSSECStatus.BOGUS)

    def test_rrsig_without_dnskey(self) -> None:
        zone = DNSZone("x.com")
        zone.add(DNSRecord("x.com", "RRSIG", "sig"))
        verdict = validate_dnssec(zone, trust_anchor="x")
        self.assertEqual(verdict.status, DNSSECStatus.BOGUS)


class TestTrafficAnalysis(unittest.TestCase):
    def test_high_entropy(self) -> None:
        log = QueryLog()
        # Long random-looking label -> high entropy.
        log.add(DNSQuery(1.0, "aB3xK9mP2qR7sT4uV6wX1yZ0aB3cD5e.evil.com",
                         "A", client="c1"))
        report = analyze_dns_traffic(log)
        self.assertFalse(report.clean)
        self.assertTrue(any(a.kind == "high-entropy-subdomain"
                            for a in report.anomalies))

    def test_nxdomain_flood(self) -> None:
        log = QueryLog()
        for i in range(12):
            log.add(DNSQuery(float(i), f"host{i}.random.com", "A",
                             client="c1", response_code="NXDOMAIN"))
        report = analyze_dns_traffic(log)
        self.assertTrue(any(a.kind == "nxdomain-flood"
                            for a in report.anomalies))

    def test_clean(self) -> None:
        log = QueryLog()
        log.add(DNSQuery(1.0, "example.com", "A", client="c1"))
        report = analyze_dns_traffic(log)
        self.assertTrue(report.clean)
        self.assertIn("1 queries", report.summary())


class TestZoneTransfer(unittest.TestCase):
    def test_allowlisted(self) -> None:
        verdict = check_zone_transfer(DNSZone("x.com"), "10.0.0.2",
                                      frozenset({"10.0.0.2"}))
        self.assertTrue(verdict.allowed)

    def test_blocked(self) -> None:
        verdict = check_zone_transfer(DNSZone("x.com"), "1.2.3.4")
        self.assertFalse(verdict.allowed)
        self.assertEqual(verdict.reason, "requester-not-allowlisted")

    def test_wildcard_blocked(self) -> None:
        verdict = check_zone_transfer(DNSZone("x.com"), "*",
                                      allow_any=True)
        self.assertTrue(verdict.allowed)
        verdict2 = check_zone_transfer(DNSZone("x.com"), "0.0.0.0")
        self.assertFalse(verdict2.allowed)
        self.assertEqual(verdict2.reason, "wildcard-requester-blocked")


if __name__ == "__main__":
    unittest.main()
