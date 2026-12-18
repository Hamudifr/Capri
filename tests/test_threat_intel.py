"""Tests for S48 — threat intelligence and IOCs."""

from __future__ import annotations

import unittest

from capri_runtime.threat_intel import (
    IOC_TYPES,
    Indicator,
    PatternRule,
    ThreatFeed,
    ThreatIntelError,
    classify_malware,
    cvss_base_score,
    cvss_rating,
    file_hash,
    matches_indicators,
    scan_with_rules,
)


class TestIndicators(unittest.TestCase):
    def test_ioc_types(self) -> None:
        for t in ("sha256", "md5", "ip", "domain", "url", "email", "mutex", "file_name"):
            self.assertIn(t, IOC_TYPES)

    def test_invalid_ioc(self) -> None:
        with self.assertRaises(ThreatIntelError):
            Indicator("bogus", "x")
        with self.assertRaises(ThreatIntelError):
            Indicator("sha256", "")

    def test_hash_match(self) -> None:
        ind = Indicator("sha256", "abc123")
        self.assertEqual(matches_indicators([ind], "abc123"), [ind])
        self.assertEqual(matches_indicators([ind], "ABC123"), [ind])
        self.assertEqual(matches_indicators([ind], "def456"), [])

    def test_domain_suffix_match(self) -> None:
        ind = Indicator("domain", "evil.com")
        self.assertEqual(matches_indicators([ind], "evil.com"), [ind])
        self.assertEqual(matches_indicators([ind], "www.evil.com"), [ind])
        self.assertEqual(matches_indicators([ind], "not-evil.com"), [])

    def test_ip_match(self) -> None:
        ind = Indicator("ip", "10.0.0.5")
        self.assertEqual(matches_indicators([ind], "10.0.0.5"), [ind])
        self.assertEqual(matches_indicators([ind], "10.0.0.6"), [])

    def test_url_match(self) -> None:
        ind = Indicator("url", "evil.com/payload")
        self.assertEqual(matches_indicators([ind], "https://evil.com/payload?x=1"), [ind])


class TestThreatFeed(unittest.TestCase):
    def test_add_and_dedupe(self) -> None:
        feed = ThreatFeed("f1")
        self.assertTrue(feed.add(Indicator("domain", "evil.com")))
        self.assertFalse(feed.add(Indicator("domain", "evil.com")))  # duplicate
        self.assertEqual(feed.count(), 1)

    def test_merge(self) -> None:
        a = ThreatFeed("a")
        a.add(Indicator("domain", "evil.com"))
        b = ThreatFeed("b")
        b.add(Indicator("domain", "evil.com"))
        b.add(Indicator("ip", "1.2.3.4"))
        added = a.merge(b)
        self.assertEqual(added, 1)  # only the IP is new
        self.assertEqual(a.count(), 2)

    def test_check(self) -> None:
        feed = ThreatFeed("f")
        feed.add(Indicator("domain", "bad.example"))
        hits = feed.check("mail.bad.example")
        self.assertEqual(len(hits), 1)


class TestMalware(unittest.TestCase):
    def test_classify(self) -> None:
        profile = classify_malware("LockBit", ["ransomware", "backdoor"], "critical")
        self.assertEqual(profile.family, "LockBit")
        self.assertIn("ransomware", profile.behaviors)
        self.assertEqual(profile.severity, "critical")

    def test_unknown_behavior(self) -> None:
        with self.assertRaises(ThreatIntelError):
            classify_malware("X", ["not_a_behavior"])


class TestCVSS(unittest.TestCase):
    def test_critical_score(self) -> None:
        vector = {
            "attack_vector": "network", "attack_complexity": "low",
            "privileges_required": "none", "user_interaction": "none",
            "scope": "unchanged", "confidentiality": "high",
            "integrity": "high", "availability": "high",
        }
        score = cvss_base_score(vector)
        self.assertEqual(cvss_rating(score), "critical")

    def test_low_score(self) -> None:
        vector = {
            "attack_vector": "physical", "attack_complexity": "high",
            "privileges_required": "high", "user_interaction": "required",
            "scope": "unchanged", "confidentiality": "low",
            "integrity": "none", "availability": "none",
        }
        score = cvss_base_score(vector)
        self.assertEqual(cvss_rating(score), "low")

    def test_unknown_metric(self) -> None:
        with self.assertRaises(ThreatIntelError):
            cvss_base_score({"bogus": "x"})


class TestPatternRules(unittest.TestCase):
    def test_match(self) -> None:
        rule = PatternRule("evil_dropper")
        rule.add_pattern(r"cmd\.exe", "cmd execution")
        rule.add_pattern(r"powershell", "powershell usage")
        hits = rule.match(b"running cmd.exe now")
        self.assertEqual(hits, ["cmd execution"])

    def test_scan_multiple(self) -> None:
        r1 = PatternRule("a")
        r1.add_pattern("alpha", "alpha pattern")
        r2 = PatternRule("b")
        r2.add_pattern("beta", "beta pattern")
        results = scan_with_rules([r1, r2], "has alpha but not gamma")
        self.assertEqual(results, {"a": ["alpha pattern"]})
        self.assertNotIn("b", results)


class TestFileHash(unittest.TestCase):
    def test_file_hash_deterministic(self) -> None:
        import tempfile, os
        with tempfile.NamedTemporaryFile(delete=False) as f:
            f.write(b"content")
            path = f.name
        try:
            h1 = file_hash(path)
            h2 = file_hash(path)
            self.assertEqual(h1, h2)
            self.assertEqual(len(h1), 64)
        finally:
            os.unlink(path)


if __name__ == "__main__":
    unittest.main()
