"""Tests for S99 — web application firewall."""

from __future__ import annotations

import unittest

from capri_runtime.web_application_firewall import (
    BypassVerdict,
    HTTPRequest,
    WAFEngine,
    WAFError,
    WAFRule,
    WAFRuleSet,
    WAFVerdict,
    default_rule_set,
    detect_bypass,
)


class TestWAFEngine(unittest.TestCase):
    def _engine(self) -> WAFEngine:
        return WAFEngine()

    def test_allow_clean(self) -> None:
        verdict: WAFVerdict = self._engine().evaluate(
            HTTPRequest("GET", "/home", "q=hello"))
        self.assertEqual(verdict.action, "allow")

    def test_block_sqli(self) -> None:
        verdict = self._engine().evaluate(
            HTTPRequest("GET", "/search", "q=1 OR 1=1"))
        self.assertEqual(verdict.action, "block")
        self.assertIn("sqli", verdict.attack_classes)

    def test_block_xss(self) -> None:
        verdict = self._engine().evaluate(
            HTTPRequest("POST", "/comment", "",
                        body="<script>alert(1)</script>"))
        self.assertEqual(verdict.action, "block")
        self.assertIn("xss", verdict.attack_classes)

    def test_block_traversal(self) -> None:
        verdict = self._engine().evaluate(
            HTTPRequest("GET", "/../../etc/passwd"))
        self.assertEqual(verdict.action, "block")
        self.assertIn("path-traversal", verdict.attack_classes)

    def test_log_rule(self) -> None:
        rule_set = WAFRuleSet("log-only")
        import re
        rule_set.add(WAFRule("probe", "scanner",
                             re.compile(r"probe", re.I), action="log"))
        engine = WAFEngine([rule_set])
        verdict = engine.evaluate(HTTPRequest("GET", "/probe"))
        self.assertEqual(verdict.action, "log")
        self.assertIn("probe", verdict.matched_rules)

    def test_invalid_action(self) -> None:
        import re
        with self.assertRaises(WAFError):
            WAFRule("r", "xss", re.compile("x"), action="drop")


class TestBypass(unittest.TestCase):
    def test_double_encoding(self) -> None:
        verdict: BypassVerdict = detect_bypass(
            HTTPRequest("GET", "/x", "id=%2527%2520union%2520select"))
        self.assertTrue(verdict.suspicious)
        kinds = {s.kind for s in verdict.signals}
        self.assertIn("double-encoding", kinds)

    def test_encoding_variant(self) -> None:
        verdict = detect_bypass(
            HTTPRequest("GET", "/x", "id=%75nion%20select"))
        self.assertTrue(verdict.suspicious)
        kinds = {s.kind for s in verdict.signals}
        self.assertIn("encoding-variant", kinds)

    def test_clean(self) -> None:
        verdict = detect_bypass(HTTPRequest("GET", "/home", "q=hello"))
        self.assertFalse(verdict.suspicious)


if __name__ == "__main__":
    unittest.main()
