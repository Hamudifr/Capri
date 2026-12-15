import unittest

import capri_runtime.auction_security as m


class TestAuctionBid(unittest.TestCase):
    def test_all_healthy(self):
        b = m.BidRecord("B1", True, True, True, True)
        self.assertTrue(m.check_bid(b).safe)

    def test_bidder_unverified(self):
        b = m.BidRecord("B2", False, True, True, True)
        v = m.check_bid(b)
        self.assertFalse(v.safe)
        self.assertIn("bidder-identity-unverified", v.reasons)

    def test_bid_integrity_unverified(self):
        b = m.BidRecord("B3", True, False, True, True)
        self.assertIn("bid-integrity-unverified", m.check_bid(b).reasons)

    def test_spoofing_possible(self):
        b = m.BidRecord("B4", True, True, False, True)
        self.assertIn("bid-spoofing-possible", m.check_bid(b).reasons)

    def test_not_audited(self):
        b = m.BidRecord("B5", True, True, True, False)
        self.assertIn("bid-not-audited", m.check_bid(b).reasons)

    def test_empty_id_raises(self):
        with self.assertRaises(m.AuctionError):
            m.BidRecord("  ", True, True, True, True)


class TestAuctionSettlement(unittest.TestCase):
    def test_all_healthy(self):
        s = m.Settlement("S1", True, True, True, True)
        self.assertTrue(m.check_settlement(s).safe)

    def test_settlement_unverified(self):
        s = m.Settlement("S2", False, True, True, True)
        self.assertFalse(m.check_settlement(s).safe)

    def test_transfer_unauthenticated(self):
        s = m.Settlement("S3", True, False, True, True)
        self.assertIn("transfer-unauthenticated", m.check_settlement(s).reasons)

    def test_escrow_unsecured(self):
        s = m.Settlement("S4", True, True, False, True)
        self.assertIn("escrow-unsecured", m.check_settlement(s).reasons)

    def test_reconciliation_incomplete(self):
        s = m.Settlement("S5", True, True, True, False)
        self.assertIn("reconciliation-incomplete", m.check_settlement(s).reasons)

    def test_empty_id_raises(self):
        with self.assertRaises(m.AuctionError):
            m.Settlement("", True, True, True, True)


class TestAuctionOperation(unittest.TestCase):
    def _op(self):
        b = m.BidRecord("B", True, True, True, True)
        s = m.Settlement("S", True, True, True, True)
        return m.AuctionOperation("O1", b, s, True, True)

    def test_healthy_score_low(self):
        op = self._op()
        score = m.score_auction_risk(op, m.check_bid(op.bid),
                                     m.check_settlement(op.settlement))
        self.assertEqual(score.score, 0.0)
        self.assertEqual(score.level, "low")

    def test_fraud_penalty(self):
        op = self._op()
        score = m.score_auction_risk(op, m.check_bid(op.bid),
                                     m.check_settlement(op.settlement), fraud=True)
        self.assertEqual(score.score, 30.0)
        self.assertIn("auction-fraud", score.factors)

    def test_monitoring_inactive(self):
        b = m.BidRecord("B", True, True, True, True)
        s = m.Settlement("S", True, True, True, True)
        op = m.AuctionOperation("O", b, s, False, True)
        score = m.score_auction_risk(op, m.check_bid(b), m.check_settlement(s))
        self.assertEqual(score.score, 15.0)

    def test_manipulation_inactive(self):
        b = m.BidRecord("B", True, True, True, True)
        s = m.Settlement("S", True, True, True, True)
        op = m.AuctionOperation("O", b, s, True, False)
        score = m.score_auction_risk(op, m.check_bid(b), m.check_settlement(s))
        self.assertEqual(score.score, 10.0)

    def test_capped_at_100(self):
        b = m.BidRecord("B", False, False, False, False)
        s = m.Settlement("S", False, False, False, False)
        op = m.AuctionOperation("O", b, s, False, False)
        score = m.score_auction_risk(op, m.check_bid(b),
                                     m.check_settlement(s), fraud=True)
        self.assertEqual(score.score, 100.0)
        self.assertEqual(score.level, "critical")

    def test_empty_operation_id(self):
        b = m.BidRecord("B", True, True, True, True)
        s = m.Settlement("S", True, True, True, True)
        with self.assertRaises(m.AuctionError):
            m.AuctionOperation("  ", b, s, True, True)


if __name__ == "__main__":
    unittest.main()
