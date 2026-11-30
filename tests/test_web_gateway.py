"""Tests for capri_runtime.web_gateway (S121)."""

import unittest

from capri_runtime.web_gateway import (
    CategoryPolicy,
    ContentInspector,
    FilterVerdict,
    Gateway,
    InspectionVerdict,
    UrlCategorizer,
    URL,
    URLCategory,
    UrlFilter,
    WebGatewayError,
    detect_malicious_url,
)


class TestURL(unittest.TestCase):

    def test_domain_and_path(self):
        url = URL("https://example.com/path/page?x=1")
        self.assertEqual(url.domain, "example.com")
        self.assertEqual(url.path, "path/page?x=1")

    def test_bad_url(self):
        with self.assertRaises(WebGatewayError):
            URL("ftp://example.com")


class TestCategorization(unittest.TestCase):

    def _categorizer(self) -> UrlCategorizer:
        categorizer = UrlCategorizer()
        categorizer.add_category(URLCategory(
            "gambling", patterns=[r"casino", r"bet", r"\.win$"]))
        categorizer.add_category(URLCategory(
            "known-good", domains=frozenset({"example.com"})))
        return categorizer

    def test_domain_match(self):
        categorizer = self._categorizer()
        category = categorizer.categorize(URL("https://example.com/x"))
        self.assertEqual(category, "known-good")

    def test_pattern_match(self):
        categorizer = self._categorizer()
        category = categorizer.categorize(URL("https://bestcasino.win/x"))
        self.assertEqual(category, "gambling")

    def test_uncategorized(self):
        categorizer = self._categorizer()
        category = categorizer.categorize(URL("https://mystery.org"))
        self.assertEqual(category, "uncategorized")


class TestFiltering(unittest.TestCase):

    def test_allow(self):
        categorizer = UrlCategorizer()
        categorizer.add_category(URLCategory(
            "news", patterns=[r"news"]))
        filter_ = UrlFilter(categorizer=categorizer)
        filter_.add_policy(CategoryPolicy("news", "allow"))
        verdict: FilterVerdict = filter_.check(URL("https://news.example"))
        self.assertTrue(verdict.allowed)
        self.assertEqual(verdict.reason, "policy-allow")

    def test_block(self):
        categorizer = UrlCategorizer()
        categorizer.add_category(URLCategory(
            "gambling", patterns=[r"bet"]))
        filter_ = UrlFilter(categorizer=categorizer)
        filter_.add_policy(CategoryPolicy(
            "gambling", "block", "blocked-by-policy"))
        verdict = filter_.check(URL("https://bet.example"))
        self.assertFalse(verdict.allowed)
        self.assertEqual(verdict.reason, "blocked-by-policy")

    def test_no_policy_allows(self):
        categorizer = UrlCategorizer()
        categorizer.add_category(URLCategory(
            "news", patterns=[r"news"]))
        filter_ = UrlFilter(categorizer=categorizer)
        verdict = filter_.check(URL("https://news.example"))
        self.assertTrue(verdict.allowed)
        self.assertEqual(verdict.reason, "no-policy-allow")

    def test_bad_action(self):
        with self.assertRaises(WebGatewayError):
            CategoryPolicy("x", "maybe")


class TestMalicious(unittest.TestCase):

    def test_phishing(self):
        verdict = detect_malicious_url(
            URL("https://login-verify.example.top/steal"))
        self.assertTrue(verdict.malicious)
        self.assertIn("phishing-keywords", verdict.reasons)

    def test_risky_tld(self):
        verdict = detect_malicious_url(URL("https://shop.xyz/deals"))
        self.assertIn("risky-tld", verdict.reasons)

    def test_typosquat(self):
        verdict = detect_malicious_url(
            URL("https://paypal-secure.com/x"))
        self.assertIn("typosquatting", verdict.reasons)

    def test_clean(self):
        verdict = detect_malicious_url(URL("https://example.com/about"))
        self.assertTrue(verdict.malicious is False)
        self.assertEqual(verdict.reasons, [])


class TestGateway(unittest.TestCase):

    def test_malicious_blocked_even_if_allowed(self):
        categorizer = UrlCategorizer()
        categorizer.add_category(URLCategory(
            "news", patterns=[r"news"]))
        gateway = Gateway()
        gateway.filter.categorizer = categorizer
        gateway.filter.add_policy(CategoryPolicy("news", "allow"))
        verdict = gateway.check(URL("https://login-verify.example.top/x"))
        self.assertFalse(verdict.allowed)
        self.assertIn("malicious", verdict.reason)

    def test_content_inspection(self):
        categorizer = UrlCategorizer()
        categorizer.add_category(URLCategory(
            "news", patterns=[r"news"]))
        gateway = Gateway()
        gateway.filter.categorizer = categorizer
        gateway.filter.add_policy(CategoryPolicy("news", "allow"))
        gateway.inspector.add_signature("malware", "<script>evil()</script>")
        verdict = gateway.check(
            URL("https://news.example/a"),
            "<html><script>evil()</script></html>")
        self.assertFalse(verdict.allowed)
        self.assertIn("content:malware", verdict.reason)

    def test_clean_passes(self):
        categorizer = UrlCategorizer()
        categorizer.add_category(URLCategory(
            "news", patterns=[r"news"]))
        gateway = Gateway()
        gateway.filter.categorizer = categorizer
        gateway.filter.add_policy(CategoryPolicy("news", "allow"))
        verdict = gateway.check(URL("https://news.example/a"), "ok")
        self.assertTrue(verdict.allowed)


if __name__ == "__main__":
    unittest.main()
