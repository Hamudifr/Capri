"""Tests for S92 — risk quantification."""

from __future__ import annotations

import unittest

from capri_runtime.risk_quantification import (
    Distribution,
    LossEvent,
    RiskAppetite,
    RiskDecision,
    RiskPool,
    RiskQuantError,
    RiskQuantifier,
    evaluate_risk,
)


class TestDistribution(unittest.TestCase):
    def test_expected(self) -> None:
        dist = Distribution()
        dist.add(10.0, 0.5)
        dist.add(20.0, 0.5)
        self.assertEqual(dist.expected(), 15.0)

    def test_probability_at_least(self) -> None:
        dist = Distribution()
        dist.add(10.0, 0.5)
        dist.add(20.0, 0.5)
        self.assertEqual(dist.probability_at_least(15.0), 0.5)

    def test_negative_probability(self) -> None:
        dist = Distribution()
        with self.assertRaises(RiskQuantError):
            dist.add(10.0, -0.1)


class TestLossEvent(unittest.TestCase):
    def test_annual_loss(self) -> None:
        event = LossEvent("ransomware", frequency=0.2, magnitude=500000,
                          exposure_factor=0.8)
        self.assertEqual(event.annual_loss(), 80000.0)

    def test_invalid(self) -> None:
        with self.assertRaises(RiskQuantError):
            LossEvent("x", frequency=-1, magnitude=100)
        with self.assertRaises(RiskQuantError):
            LossEvent("x", frequency=1, magnitude=100, exposure_factor=2.0)


class TestRiskQuantifier(unittest.TestCase):
    def test_aggregate_independent(self) -> None:
        q = RiskQuantifier()
        q.add(LossEvent("a", 1.0, 1000.0))
        q.add(LossEvent("b", 2.0, 500.0))
        self.assertEqual(q.aggregate_annual_loss(), 2000.0)

    def test_aggregate_correlated(self) -> None:
        q = RiskQuantifier()
        q.add(LossEvent("a", 1.0, 1000.0))
        q.add(LossEvent("b", 1.0, 1000.0))
        self.assertEqual(q.aggregate_annual_loss(correlated=True,
                                                 correlation=1.0), 2000.0)

    def test_top_events(self) -> None:
        q = RiskQuantifier()
        q.add(LossEvent("small", 1.0, 100.0))
        q.add(LossEvent("big", 1.0, 10000.0))
        top = q.top_events(1)
        self.assertEqual(top[0].name, "big")

    def test_unknown_event(self) -> None:
        q = RiskQuantifier()
        with self.assertRaises(RiskQuantError):
            q.annualized_loss("nope")


class TestRiskAppetite(unittest.TestCase):
    def test_within_and_breach(self) -> None:
        appetite = RiskAppetite(threshold=100000.0)
        self.assertTrue(appetite.within_appetite(50000.0))
        self.assertFalse(appetite.within_appetite(150000.0))
        self.assertEqual(appetite.breach_amount(150000.0), 50000.0)


class TestRiskDecision(unittest.TestCase):
    def test_evaluate(self) -> None:
        q = RiskQuantifier()
        q.add(LossEvent("a", 1.0, 50000.0))
        pool = RiskPool("pool-1", q)
        decision: RiskDecision = evaluate_risk(pool, RiskAppetite(100000.0))
        self.assertTrue(decision.acceptable)
        decision2 = evaluate_risk(pool, RiskAppetite(10000.0))
        self.assertFalse(decision2.acceptable)
        self.assertIn("exceeds-appetite", decision2.reason)
