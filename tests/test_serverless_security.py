"""Tests for S109 — serverless / cloud-function security."""

from __future__ import annotations

import unittest

from capri_runtime.serverless_security import (
    EventTrigger,
    FunctionPermission,
    FunctionRisk,
    HardeningPlan,
    ServerlessError,
    ServerlessFunction,
    TriggerVerdict,
    evaluate_trigger,
    score_function,
)


class TestTrigger(unittest.TestCase):
    def test_http_without_validation(self) -> None:
        verdict: TriggerVerdict = evaluate_trigger(
            EventTrigger("http", "untrusted"))
        self.assertTrue(verdict.risky)

    def test_http_validated(self) -> None:
        verdict = evaluate_trigger(
            EventTrigger("http", "untrusted", validates_payload=True))
        self.assertFalse(verdict.risky)

    def test_trusted(self) -> None:
        verdict = evaluate_trigger(EventTrigger("queue", "trusted"))
        self.assertFalse(verdict.risky)

    def test_invalid(self) -> None:
        with self.assertRaises(ServerlessError):
            EventTrigger("smtp")
        with self.assertRaises(ServerlessError):
            EventTrigger("http", trust="maybe")


class TestFunction(unittest.TestCase):
    def test_write_permissions(self) -> None:
        function = ServerlessFunction("fn")
        function.add_permission(FunctionPermission("bucket", ("read",)))
        function.add_permission(FunctionPermission("table", ("write",)))
        self.assertEqual(len(function.write_permissions), 1)


class TestScoring(unittest.TestCase):
    def test_clean_function(self) -> None:
        function = ServerlessFunction("fn", triggers=[
            EventTrigger("queue", "trusted"),
        ])
        risk: FunctionRisk = score_function(function)
        self.assertEqual(risk.level, "low")

    def test_risky_function(self) -> None:
        function = ServerlessFunction(
            "fn", public=True, verbose_logging=True,
            secrets_in_config=True, image_mb=500.0,
            permissions=[FunctionPermission("db", ("write",))],
            triggers=[EventTrigger("http", "untrusted")])
        risk = score_function(function)
        self.assertEqual(risk.level, "critical")
        self.assertGreaterEqual(risk.score, 70.0)
        self.assertIn("public-exposure", risk.factors)
        self.assertIn("secrets-in-config", risk.factors)
        self.assertIn("large-image-cold-start", risk.factors)

    def test_risky_trigger_factor(self) -> None:
        function = ServerlessFunction(
            "fn", triggers=[EventTrigger("http", "untrusted")])
        risk = score_function(function)
        self.assertTrue(any(f.startswith("risky-trigger")
                            for f in risk.factors))


class TestHardening(unittest.TestCase):
    def test_plan_for_risky(self) -> None:
        function = ServerlessFunction(
            "fn", public=True, triggers=[EventTrigger("http", "untrusted")])
        risk = score_function(function)
        plan = HardeningPlan.for_function(risk)
        actions = {a.action for a in plan.actions}
        self.assertIn("disable-public", actions)
        self.assertIn("validate-payload", actions)
        self.assertEqual(plan.action_count, 2)

    def test_plan_for_clean(self) -> None:
        function = ServerlessFunction("fn", triggers=[
            EventTrigger("queue", "trusted")])
        risk = score_function(function)
        plan = HardeningPlan.for_function(risk)
        self.assertEqual(plan.action_count, 0)


if __name__ == "__main__":
    unittest.main()
