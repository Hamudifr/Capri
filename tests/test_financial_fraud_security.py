"""Tests for S162 financial fraud / AML security."""

import unittest

from capri_runtime.financial_fraud_security import (
    CustomerIdentity,
    FinancialFraudError,
    SanctionsEntry,
    Transaction,
    check_kyc,
    check_sanctions,
    check_transaction,
    score_fraud_risk,
)


class TestModel(unittest.TestCase):
    def test_transaction(self):
        t = Transaction("t1", 100.0, "EUR", "online", "cp", 12)
        self.assertEqual(t.transaction_id, "t1")

    def test_transaction_requires_id(self):
        with self.assertRaises(FinancialFraudError):
            Transaction("", 100.0, "EUR", "online", "cp", 12)

    def test_transaction_negative_amount(self):
        with self.assertRaises(FinancialFraudError):
            Transaction("t1", -1.0, "EUR", "online", "cp", 12)

    def test_transaction_bad_hour(self):
        with self.assertRaises(FinancialFraudError):
            Transaction("t1", 100.0, "EUR", "online", "cp", 30)

    def test_identity(self):
        i = CustomerIdentity("cust1", True, "high")
        self.assertEqual(i.customer_id, "cust1")

    def test_identity_invalid_tier(self):
        with self.assertRaises(FinancialFraudError):
            CustomerIdentity("cust1", True, "vip")


class TestTransaction(unittest.TestCase):
    def test_clean(self):
        t = Transaction("t1", 100.0, "EUR", "domestic", "cp", 12)
        v = check_transaction(t, daily_velocity=1000.0, prior_geo_regions=1,
                              round_trip_hours=72.0)
        self.assertTrue(v.safe)

    def test_high_value_round_trip(self):
        t = Transaction("t1", 10000.0, "EUR", "domestic", "cp", 12)
        v = check_transaction(t, round_trip_hours=2.0)
        self.assertIn("high-value-round-trip", v.reasons)

    def test_velocity(self):
        t = Transaction("t1", 100.0, "EUR", "domestic", "cp", 12)
        v = check_transaction(t, daily_velocity=60000.0)
        self.assertIn("velocity-anomaly", v.reasons)

    def test_geo_jump(self):
        t = Transaction("t1", 100.0, "EUR", "international", "cp", 12)
        v = check_transaction(t, prior_geo_regions=4)
        self.assertIn("geo-jump-anomaly", v.reasons)

    def test_off_hours(self):
        t = Transaction("t1", 100.0, "EUR", "domestic", "cp", 2)
        v = check_transaction(t)
        self.assertIn("off-hours-transaction", v.reasons)


class TestKYC(unittest.TestCase):
    def test_verified(self):
        v = check_kyc(CustomerIdentity("c1", True))
        self.assertTrue(v.verified)

    def test_unverified(self):
        v = check_kyc(CustomerIdentity("c1", False))
        self.assertIn("kyc-unverified", v.reasons)

    def test_pep_unverified(self):
        v = check_kyc(CustomerIdentity("c1", False, "politically-exposed"))
        self.assertIn("pep-unverified", v.reasons)


class TestSanctions(unittest.TestCase):
    def test_clear(self):
        entries = (SanctionsEntry("s1", "ACME Corp", "OFAC"),)
        v = check_sanctions("Other Corp", entries)
        self.assertTrue(v.clear)

    def test_direct_match(self):
        entries = (SanctionsEntry("s1", "ACME Corp", "OFAC"),)
        v = check_sanctions("ACME Corp", entries)
        self.assertIn("sanctions-match:OFAC", v.reasons)

    def test_matched_entry(self):
        entries = (SanctionsEntry("s1", "ACME", "EU", matched=True),)
        v = check_sanctions("ACME Trading Ltd", entries)
        self.assertIn("sanctions-match:EU", v.reasons)


class TestRisk(unittest.TestCase):
    def _clean(self):
        t = Transaction("t1", 100.0, "EUR", "domestic", "cp", 12)
        tx = check_transaction(t)
        kyc = check_kyc(CustomerIdentity("c1", True))
        sanc = check_sanctions("Good Corp", ())
        return score_fraud_risk(tx, kyc, sanc, False)

    def test_clean(self):
        r = self._clean()
        self.assertLess(r.score, 20.0)
        self.assertEqual(r.level, "low")

    def test_sanctions_weight(self):
        t = Transaction("t1", 100.0, "EUR", "domestic", "cp", 12)
        tx = check_transaction(t)
        kyc = check_kyc(CustomerIdentity("c1", True))
        sanc = check_sanctions("Bad Corp",
                               (SanctionsEntry("s1", "Bad Corp", "OFAC"),))
        r = score_fraud_risk(tx, kyc, sanc, False)
        self.assertIn("sanctions-match:OFAC", r.factors)
        self.assertGreaterEqual(r.score, 40.0)

    def test_structuring(self):
        t = Transaction("t1", 100.0, "EUR", "domestic", "cp", 12)
        tx = check_transaction(t)
        kyc = check_kyc(CustomerIdentity("c1", True))
        sanc = check_sanctions("Good Corp", ())
        r = score_fraud_risk(tx, kyc, sanc, True)
        self.assertIn("structuring-suspected", r.factors)

    def test_critical(self):
        t = Transaction("t1", 10000.0, "EUR", "international", "cp", 3)
        tx = check_transaction(t, daily_velocity=100000.0,
                               prior_geo_regions=5, round_trip_hours=1.0)
        kyc = check_kyc(CustomerIdentity("c1", False))
        sanc = check_sanctions("Bad Corp",
                               (SanctionsEntry("s1", "Bad Corp", "OFAC"),))
        r = score_fraud_risk(tx, kyc, sanc, True)
        self.assertGreaterEqual(r.score, 70.0)
        self.assertEqual(r.level, "critical")


if __name__ == "__main__":
    unittest.main()
