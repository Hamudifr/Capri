"""Tests for S81 — privacy-enhancing technologies."""

from __future__ import annotations

import random
import unittest

from capri_runtime.pets import (
    DPQuery,
    DPResult,
    FederatedAggregator,
    FederatedClient,
    LaplaceMechanism,
    PETError,
    PrivacyBudget,
    anonymization_tradeoff,
    check_membership_inference,
)


class TestPrivacyBudget(unittest.TestCase):
    def test_spend(self) -> None:
        budget = PrivacyBudget(1.0)
        self.assertTrue(budget.spend(0.5))
        self.assertFalse(budget.exhausted())
        self.assertTrue(budget.spend(0.5))
        self.assertTrue(budget.exhausted())

    def test_compose(self) -> None:
        self.assertAlmostEqual(
            PrivacyBudget(0.5).compose(PrivacyBudget(0.3)), 0.8)

    def test_invalid(self) -> None:
        with self.assertRaises(PETError):
            PrivacyBudget(-1.0)
        with self.assertRaises(PETError):
            PrivacyBudget(1.0).spend(-1.0)


class TestLaplace(unittest.TestCase):
    def test_noise_scales_with_epsilon(self) -> None:
        mech = LaplaceMechanism(random.Random(42))
        tight = mech.add_noise(100.0, 1.0, 5.0)
        loose = mech.add_noise(100.0, 1.0, 0.1)
        # Smaller epsilon -> larger expected noise magnitude.
        self.assertLess(abs(tight - 100.0), abs(loose - 100.0) + 1e-9)

    def test_invalid_epsilon(self) -> None:
        mech = LaplaceMechanism(random.Random(1))
        with self.assertRaises(PETError):
            mech.add_noise(1.0, 1.0, 0.0)


class TestDPQuery(unittest.TestCase):
    def test_run(self) -> None:
        query = DPQuery("mean", sensitivity=1.0, epsilon=1.0)
        result: DPResult = query.run([1.0, 2.0, 3.0])
        self.assertAlmostEqual(result.true_value, 2.0)
        self.assertEqual(result.privacy_cost, 1.0)

    def test_empty(self) -> None:
        with self.assertRaises(PETError):
            DPQuery("mean").run([])


class TestFederated(unittest.TestCase):
    def test_robust_aggregation(self) -> None:
        clients = [
            FederatedClient("c1", [1.0, 1.1]),
            FederatedClient("c2", [1.05, 1.02]),
            FederatedClient("c3", [0.98, 1.01]),
            FederatedClient("evil", [1.0], malicious=True),
        ]
        aggregator = FederatedAggregator()
        report = aggregator.aggregate(clients)
        self.assertIn("evil", report.excluded_clients)
        self.assertAlmostEqual(report.mean, 1.03, places=2)

    def test_no_finite(self) -> None:
        aggregator = FederatedAggregator()
        with self.assertRaises(PETError):
            aggregator.aggregate([FederatedClient("evil", [1.0],
                                                  malicious=True)])


class TestMembershipInference(unittest.TestCase):
    def test_member(self) -> None:
        verdict = check_membership_inference(
            sample=5.0, population_mean=0.0, model_mean=4.5)
        self.assertTrue(verdict.member)
        self.assertGreater(verdict.confidence, 0.5)

    def test_non_member(self) -> None:
        verdict = check_membership_inference(
            sample=5.0, population_mean=4.5, model_mean=4.6)
        self.assertFalse(verdict.member)


class TestTradeoff(unittest.TestCase):
    def test_values(self) -> None:
        report = anonymization_tradeoff(rows=1000, k=10)
        self.assertEqual(report.k, 10)
        self.assertGreater(report.privacy_gain, 0)
        self.assertLess(report.utility_loss, 1.0)

    def test_invalid(self) -> None:
        with self.assertRaises(PETError):
            anonymization_tradeoff(rows=0, k=5)
        with self.assertRaises(PETError):
            anonymization_tradeoff(rows=10, k=0)


if __name__ == "__main__":
    unittest.main()
