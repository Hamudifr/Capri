"""Tests for S192 tax/fiscal-administration security."""

import unittest

from capri_runtime.tax_security import (
    RevenueRecord,
    TaxError,
    TaxFiling,
    TaxOperation,
    check_filing,
    check_revenue,
    score_tax_risk,
)


class TestModel(unittest.TestCase):
    def test_filing(self):
        f = TaxFiling("f1", True, True, True, True)
        self.assertEqual(f.filing_id, "f1")

    def test_filing_requires_id(self):
        with self.assertRaises(TaxError):
            TaxFiling("", True, True, True, True)

    def test_revenue(self):
        r = RevenueRecord("r1", True, True, True, True)
        self.assertEqual(r.record_id, "r1")

    def test_operation(self):
        f = TaxFiling("f1", True, True, True, True)
        r = RevenueRecord("r1", True, True, True, True)
        o = TaxOperation("o1", f, r, True, True)
        self.assertEqual(o.operation_id, "o1")


class TestFiling(unittest.TestCase):
    def test_safe(self):
        v = check_filing(TaxFiling("f1", True, True, True, True))
        self.assertTrue(v.safe)

    def test_integrity_unverified(self):
        v = check_filing(TaxFiling("f1", False, True, True, True))
        self.assertIn("filing-integrity-unverified", v.reasons)

    def test_identity_unverified(self):
        v = check_filing(TaxFiling("f1", True, False, True, True))
        self.assertIn("taxpayer-identity-unverified", v.reasons)

    def test_data_unencrypted(self):
        v = check_filing(TaxFiling("f1", True, True, False, True))
        self.assertIn("filing-data-unencrypted", v.reasons)

    def test_access_unrestricted(self):
        v = check_filing(TaxFiling("f1", True, True, True, False))
        self.assertIn("filing-access-unrestricted", v.reasons)


class TestRevenue(unittest.TestCase):
    def test_safe(self):
        v = check_revenue(RevenueRecord("r1", True, True, True, True))
        self.assertTrue(v.safe)

    def test_amount_unverified(self):
        v = check_revenue(RevenueRecord("r1", False, True, True, True))
        self.assertIn("revenue-amount-unverified", v.reasons)

    def test_payment_unauthenticated(self):
        v = check_revenue(RevenueRecord("r1", True, False, True, True))
        self.assertIn("payment-unauthenticated", v.reasons)

    def test_reconciliation(self):
        v = check_revenue(RevenueRecord("r1", True, True, False, True))
        self.assertIn("reconciliation-not-performed", v.reasons)

    def test_not_audited(self):
        v = check_revenue(RevenueRecord("r1", True, True, True, False))
        self.assertIn("revenue-not-audited", v.reasons)


class TestRisk(unittest.TestCase):
    def _clean(self):
        f = TaxFiling("f1", True, True, True, True)
        r = RevenueRecord("r1", True, True, True, True)
        op = TaxOperation("o1", f, r, True, True)
        return score_tax_risk(op, check_filing(f), check_revenue(r))

    def test_clean(self):
        r = self._clean()
        self.assertLess(r.score, 20.0)
        self.assertEqual(r.level, "low")

    def test_fraud(self):
        f = TaxFiling("f1", True, True, True, True)
        r = RevenueRecord("r1", True, True, True, True)
        op = TaxOperation("o1", f, r, True, True)
        r = score_tax_risk(op, check_filing(f), check_revenue(r), True)
        self.assertIn("tax-fraud", r.factors)

    def test_bad_filing_revenue(self):
        f = TaxFiling("f1", False, False, False, False)
        r = RevenueRecord("r1", False, False, False, False)
        op = TaxOperation("o1", f, r, False, False)
        r = score_tax_risk(op, check_filing(f), check_revenue(r))
        self.assertIn("filing-integrity-unverified", r.factors)
        self.assertIn("revenue-amount-unverified", r.factors)
        self.assertIn("reporting-integrity-unchecked", r.factors)
        self.assertIn("system-access-uncontrolled", r.factors)

    def test_critical(self):
        f = TaxFiling("f1", False, False, False, False)
        r = RevenueRecord("r1", False, False, False, False)
        op = TaxOperation("o1", f, r, False, False)
        r = score_tax_risk(op, check_filing(f), check_revenue(r), True)
        self.assertGreaterEqual(r.score, 70.0)
        self.assertEqual(r.level, "critical")


if __name__ == "__main__":
    unittest.main()
