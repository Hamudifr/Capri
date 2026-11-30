"""Tests for S94 — policy as code."""

from __future__ import annotations

import unittest

from capri_runtime.policy_as_code import (
    CoverageAnalyzer,
    CoverageReport,
    DriftDetector,
    EvaluationContext,
    PolicyDocument,
    PolicyError,
    PolicyEngine,
    PolicySet,
    PolicyStatement,
    PolicyVerdict,
    Rule,
)


def build_policy_set() -> PolicySet:
    policy_set = PolicySet()
    document = PolicyDocument("net-policy", "1.0")
    statement = PolicyStatement("deny-internal")
    statement.add(Rule("deny-ssh", "deny", "ssh", {"env": "prod"}))
    statement.add(Rule("allow-http", "allow", "http"))
    document.add_statement(statement)
    policy_set.add(document)
    return policy_set


class TestRules(unittest.TestCase):
    def test_invalid_effect(self) -> None:
        with self.assertRaises(PolicyError):
            Rule("r", "quarantine", "*")

    def test_matching(self) -> None:
        rule = Rule("r", "deny", "ssh", {"env": "prod"})
        self.assertTrue(rule.matches("ssh", {"env": "prod"}))
        self.assertFalse(rule.matches("ssh", {"env": "dev"}))
        self.assertFalse(rule.matches("http", {"env": "prod"}))


class TestPolicyEngine(unittest.TestCase):
    def test_deny_first(self) -> None:
        engine = PolicyEngine(build_policy_set())
        verdict: PolicyVerdict = engine.evaluate(
            EvaluationContext("ssh", {"env": "prod"}))
        self.assertEqual(verdict.effect, "deny")
        self.assertEqual(verdict.rule_name, "deny-ssh")

    def test_allow(self) -> None:
        engine = PolicyEngine(build_policy_set())
        verdict = engine.evaluate(EvaluationContext("http"))
        self.assertEqual(verdict.effect, "allow")

    def test_no_match(self) -> None:
        engine = PolicyEngine(build_policy_set())
        verdict = engine.evaluate(EvaluationContext("database"))
        self.assertEqual(verdict.effect, "none")


class TestDrift(unittest.TestCase):
    def test_detect_removal(self) -> None:
        expected = build_policy_set()
        effective = build_policy_set()
        # Remove the deny rule from effective.
        for statement in effective.documents[0].statements:
            statement.rules = [r for r in statement.rules
                               if r.name != "deny-ssh"]
        detector = DriftDetector(expected, effective)
        drifts = detector.compare()
        kinds = {d.kind for d in drifts}
        self.assertIn("rule-removed", kinds)

    def test_no_drift(self) -> None:
        detector = DriftDetector(build_policy_set(), build_policy_set())
        self.assertEqual(detector.compare(), [])


class TestCoverage(unittest.TestCase):
    def test_coverage_report(self) -> None:
        analyzer = CoverageAnalyzer(build_policy_set())
        report: CoverageReport = analyzer.analyze(
            ["ssh", "http", "database", "cache"])
        self.assertEqual(report.total_resources, 4)
        self.assertEqual(report.covered, 2)
        self.assertEqual(report.uncovered, ["database", "cache"])
        self.assertAlmostEqual(report.coverage_ratio, 0.5)


if __name__ == "__main__":
    unittest.main()
