"""Tests for S108 — cyber insurance & risk transfer."""

from __future__ import annotations

import unittest

from capri_runtime.cyber_insurance import (
    AggregateLimit,
    ClaimScenario,
    ClaimType,
    CoveragePart,
    CyberPolicy,
    GapAnalysis,
    InsuranceError,
    PolicyEvaluator,
    analyze_gaps,
)


def build_policy() -> CyberPolicy:
    policy = CyberPolicy("POL-1", "Acme Insurer", aggregate_limit=1_000_000,
                         deductible=10_000)
    policy.add_part(CoveragePart("breach-response", 500_000,
                                 sublimit=200_000))
    policy.add_part(CoveragePart("data-loss", 300_000))
    return policy


class TestPolicy(unittest.TestCase):
    def test_invalid_part(self) -> None:
        with self.assertRaises(InsuranceError):
            CoveragePart("x", 100, sublimit=200)

    def test_part_lookup(self) -> None:
        policy = build_policy()
        self.assertEqual(policy.part_for("breach-response").limit, 500_000)
        self.assertIsNone(policy.part_for("nope"))

    def test_aggregate_erosion(self) -> None:
        policy = build_policy()
        policy.erode(400_000)
        self.assertEqual(policy.remaining_aggregate(), 600_000)


class TestEvaluator(unittest.TestCase):
    def test_covered_with_sublimit(self) -> None:
        policy = build_policy()
        evaluator = PolicyEvaluator(policy)
        payout = evaluator.evaluate(
            ClaimScenario(ClaimType.BREAK_RESPONSE, 300_000))
        # sublimit 200k caps, deductible 10k -> 190k.
        self.assertTrue(payout.covered)
        self.assertEqual(payout.payout, 190_000)

    def test_aggregate_cap(self) -> None:
        policy = build_policy()
        policy.erode(policy.aggregate_limit)  # exhausted
        evaluator = PolicyEvaluator(policy)
        payout = evaluator.evaluate(
            ClaimScenario(ClaimType.DATA_LOSS, 100_000))
        self.assertFalse(payout.covered)
        self.assertEqual(payout.payout, 0.0)

    def test_no_coverage_part(self) -> None:
        policy = build_policy()
        evaluator = PolicyEvaluator(policy)
        payout = evaluator.evaluate(
            ClaimScenario(ClaimType.REGULATORY, 50_000))
        self.assertFalse(payout.covered)
        self.assertEqual(payout.reason, "no-coverage-part")

    def test_invalid_scenario(self) -> None:
        with self.assertRaises(InsuranceError):
            ClaimScenario("arson", 100)
        with self.assertRaises(InsuranceError):
            ClaimScenario(ClaimType.DATA_LOSS, -5)


class TestAggregateLimit(unittest.TestCase):
    def test_tracking(self) -> None:
        limit = AggregateLimit(1000.0)
        self.assertEqual(limit.add_erosion(400.0), 600.0)
        self.assertEqual(limit.add_erosion(600.0), 0.0)


class TestGaps(unittest.TestCase):
    def test_gap_analysis(self) -> None:
        policy = build_policy()
        gap: GapAnalysis = analyze_gaps(800_000, policy,
                                        ClaimType.BREAK_RESPONSE)
        # covered = part limit 500k (sublimit not used in gap).
        self.assertEqual(gap.covered, 500_000)
        self.assertEqual(gap.gap, 300_000)
        self.assertAlmostEqual(gap.gap_ratio, 0.375)

    def test_no_gap(self) -> None:
        policy = build_policy()
        gap = analyze_gaps(100_000, policy, ClaimType.DATA_LOSS)
        self.assertEqual(gap.gap, 0.0)


if __name__ == "__main__":
    unittest.main()
