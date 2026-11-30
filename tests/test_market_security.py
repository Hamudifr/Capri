"""Tests for S170 market and trading-system security."""

import unittest

from capri_runtime.market_security import (
    MarketDataFeed,
    MarketError,
    SettlementRecord,
    TradingOrder,
    check_feed,
    check_order,
    check_settlement,
    score_market_risk,
)


class TestModel(unittest.TestCase):
    def test_order(self):
        o = TradingOrder("o1", "AAPL", 100.0, 150.0, True, True)
        self.assertEqual(o.order_id, "o1")

    def test_order_requires_id(self):
        with self.assertRaises(MarketError):
            TradingOrder("", "AAPL", 100.0, 150.0, True, True)

    def test_order_positive(self):
        with self.assertRaises(MarketError):
            TradingOrder("o1", "AAPL", -1.0, 150.0, True, True)

    def test_feed(self):
        f = MarketDataFeed("f1", True, True, True, 100)
        self.assertEqual(f.feed_id, "f1")

    def test_settlement(self):
        s = SettlementRecord("s1", True, True, True)
        self.assertEqual(s.settlement_id, "s1")


class TestOrder(unittest.TestCase):
    def test_safe(self):
        v = check_order(TradingOrder("o1", "X", 1.0, 1.0, True, True))
        self.assertTrue(v.safe)

    def test_unsigned(self):
        v = check_order(TradingOrder("o1", "X", 1.0, 1.0, False, True))
        self.assertIn("order-unsigned", v.reasons)

    def test_unauthenticated(self):
        v = check_order(TradingOrder("o1", "X", 1.0, 1.0, True, False))
        self.assertIn("order-unauthenticated", v.reasons)


class TestFeed(unittest.TestCase):
    def test_safe(self):
        v = check_feed(MarketDataFeed("f1", True, True, True))
        self.assertTrue(v.safe)

    def test_sequence_gap(self):
        v = check_feed(MarketDataFeed("f1", False, True, True))
        self.assertIn("feed-sequence-gap", v.reasons)

    def test_unencrypted(self):
        v = check_feed(MarketDataFeed("f1", True, False, True))
        self.assertIn("feed-unencrypted", v.reasons)

    def test_unauthenticated(self):
        v = check_feed(MarketDataFeed("f1", True, True, False))
        self.assertIn("feed-unauthenticated", v.reasons)


class TestSettlement(unittest.TestCase):
    def test_safe(self):
        v = check_settlement(SettlementRecord("s1", True, True, True))
        self.assertTrue(v.safe)

    def test_unmatched(self):
        v = check_settlement(SettlementRecord("s1", False, True, True))
        self.assertIn("settlement-unmatched", v.reasons)

    def test_unconfirmed(self):
        v = check_settlement(SettlementRecord("s1", True, False, True))
        self.assertIn("settlement-unconfirmed", v.reasons)

    def test_unreconciled(self):
        v = check_settlement(SettlementRecord("s1", True, True, False))
        self.assertIn("settlement-unreconciled", v.reasons)


class TestRisk(unittest.TestCase):
    def _clean(self):
        o = check_order(TradingOrder("o1", "X", 1.0, 1.0, True, True))
        f = check_feed(MarketDataFeed("f1", True, True, True))
        s = check_settlement(SettlementRecord("s1", True, True, True))
        return score_market_risk(o, f, s, False)

    def test_clean(self):
        r = self._clean()
        self.assertLess(r.score, 20.0)
        self.assertEqual(r.level, "low")

    def test_rejected(self):
        o = check_order(TradingOrder("o1", "X", 1.0, 1.0, True, True))
        f = check_feed(MarketDataFeed("f1", True, True, True))
        s = check_settlement(SettlementRecord("s1", True, True, True))
        r = score_market_risk(o, f, s, True)
        self.assertIn("order-rejected", r.factors)

    def test_bad_order_feed(self):
        o = check_order(TradingOrder("o1", "X", 1.0, 1.0, False, False))
        f = check_feed(MarketDataFeed("f1", False, False, False))
        s = check_settlement(SettlementRecord("s1", True, True, True))
        r = score_market_risk(o, f, s, False)
        self.assertIn("order-unsigned", r.factors)
        self.assertIn("feed-sequence-gap", r.factors)

    def test_critical(self):
        o = check_order(TradingOrder("o1", "X", 1.0, 1.0, False, False))
        f = check_feed(MarketDataFeed("f1", False, False, False))
        s = check_settlement(SettlementRecord("s1", False, False, False))
        r = score_market_risk(o, f, s, True)
        self.assertGreaterEqual(r.score, 70.0)
        self.assertEqual(r.level, "critical")


if __name__ == "__main__":
    unittest.main()
