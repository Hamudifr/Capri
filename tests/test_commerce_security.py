"""Tests for S194 commerce/online-marketplace security."""

import unittest

from capri_runtime.commerce_security import (
    CommerceError,
    CommerceOperation,
    CommerceTransaction,
    SellerRecord,
    check_seller,
    check_transaction,
    score_commerce_risk,
)


class TestModel(unittest.TestCase):
    def test_transaction(self):
        t = CommerceTransaction("t1", True, True, True, True)
        self.assertEqual(t.transaction_id, "t1")

    def test_transaction_requires_id(self):
        with self.assertRaises(CommerceError):
            CommerceTransaction("", True, True, True, True)

    def test_seller(self):
        s = SellerRecord("s1", True, True, True, True)
        self.assertEqual(s.seller_id, "s1")

    def test_operation(self):
        t = CommerceTransaction("t1", True, True, True, True)
        s = SellerRecord("s1", True, True, True, True)
        o = CommerceOperation("o1", t, s, False, True)
        self.assertEqual(o.operation_id, "o1")


class TestTransaction(unittest.TestCase):
    def test_safe(self):
        v = check_transaction(CommerceTransaction("t1", True, True, True,
                                                 True))
        self.assertTrue(v.safe)

    def test_payment_unauthenticated(self):
        v = check_transaction(CommerceTransaction("t1", False, True, True,
                                                 True))
        self.assertIn("payment-unauthenticated", v.reasons)

    def test_integrity_unverified(self):
        v = check_transaction(CommerceTransaction("t1", True, False, True,
                                                 True))
        self.assertIn("transaction-integrity-unverified", v.reasons)

    def test_dispute_not_recorded(self):
        v = check_transaction(CommerceTransaction("t1", True, True, False,
                                                 True))
        self.assertIn("dispute-not-recorded", v.reasons)

    def test_data_unencrypted(self):
        v = check_transaction(CommerceTransaction("t1", True, True, True,
                                                 False))
        self.assertIn("transaction-data-unencrypted", v.reasons)


class TestSeller(unittest.TestCase):
    def test_safe(self):
        v = check_seller(SellerRecord("s1", True, True, True, True))
        self.assertTrue(v.safe)

    def test_identity_unverified(self):
        v = check_seller(SellerRecord("s1", False, True, True, True))
        self.assertIn("seller-identity-unverified", v.reasons)

    def test_listings_unchecked(self):
        v = check_seller(SellerRecord("s1", True, False, True, True))
        self.assertIn("listings-authenticity-unchecked", v.reasons)

    def test_access_uncontrolled(self):
        v = check_seller(SellerRecord("s1", True, True, False, True))
        self.assertIn("seller-access-uncontrolled", v.reasons)

    def test_reputation_unaudited(self):
        v = check_seller(SellerRecord("s1", True, True, True, False))
        self.assertIn("seller-reputation-unaudited", v.reasons)


class TestRisk(unittest.TestCase):
    def _clean(self):
        t = CommerceTransaction("t1", True, True, True, True)
        s = SellerRecord("s1", True, True, True, True)
        op = CommerceOperation("o1", t, s, False, True)
        return score_commerce_risk(op, check_transaction(t),
                                   check_seller(s))

    def test_clean(self):
        r = self._clean()
        self.assertLess(r.score, 20.0)
        self.assertEqual(r.level, "low")

    def test_fraud(self):
        t = CommerceTransaction("t1", True, True, True, True)
        s = SellerRecord("s1", True, True, True, True)
        op = CommerceOperation("o1", t, s, False, True)
        r = score_commerce_risk(op, check_transaction(t), check_seller(s),
                                True)
        self.assertIn("marketplace-fraud", r.factors)

    def test_bad_transaction_seller(self):
        t = CommerceTransaction("t1", False, False, False, False)
        s = SellerRecord("s1", False, False, False, False)
        op = CommerceOperation("o1", t, s, True, False)
        r = score_commerce_risk(op, check_transaction(t), check_seller(s))
        self.assertIn("payment-unauthenticated", r.factors)
        self.assertIn("seller-identity-unverified", r.factors)
        self.assertIn("fraud-detected", r.factors)
        self.assertIn("buyer-protection-inactive", r.factors)

    def test_critical(self):
        t = CommerceTransaction("t1", False, False, False, False)
        s = SellerRecord("s1", False, False, False, False)
        op = CommerceOperation("o1", t, s, True, False)
        r = score_commerce_risk(op, check_transaction(t), check_seller(s),
                                True)
        self.assertGreaterEqual(r.score, 70.0)
        self.assertEqual(r.level, "critical")


if __name__ == "__main__":
    unittest.main()
