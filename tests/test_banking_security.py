"""Tests for S195 banking/financial-institution security."""

import unittest

from capri_runtime.banking_security import (
    BankingError,
    BankingOperation,
    CustomerAccount,
    LedgerEntry,
    check_account,
    check_ledger,
    score_banking_risk,
)


class TestModel(unittest.TestCase):
    def test_account(self):
        a = CustomerAccount("a1", True, True, True, True)
        self.assertEqual(a.account_id, "a1")

    def test_account_requires_id(self):
        with self.assertRaises(BankingError):
            CustomerAccount("", True, True, True, True)

    def test_ledger(self):
        l = LedgerEntry("l1", True, True, True, True)
        self.assertEqual(l.entry_id, "l1")

    def test_operation(self):
        a = CustomerAccount("a1", True, True, True, True)
        l = LedgerEntry("l1", True, True, True, True)
        o = BankingOperation("o1", a, l, True, True)
        self.assertEqual(o.operation_id, "o1")


class TestAccount(unittest.TestCase):
    def test_safe(self):
        v = check_account(CustomerAccount("a1", True, True, True, True))
        self.assertTrue(v.safe)

    def test_unencrypted(self):
        v = check_account(CustomerAccount("a1", False, True, True, True))
        self.assertIn("account-unencrypted", v.reasons)

    def test_access_unrestricted(self):
        v = check_account(CustomerAccount("a1", True, False, True, True))
        self.assertIn("account-access-unrestricted", v.reasons)

    def test_transaction_unauthenticated(self):
        v = check_account(CustomerAccount("a1", True, True, False, True))
        self.assertIn("transaction-unauthenticated", v.reasons)

    def test_not_audited(self):
        v = check_account(CustomerAccount("a1", True, True, True, False))
        self.assertIn("account-not-audited", v.reasons)


class TestLedger(unittest.TestCase):
    def test_safe(self):
        v = check_ledger(LedgerEntry("l1", True, True, True, True))
        self.assertTrue(v.safe)

    def test_integrity_unverified(self):
        v = check_ledger(LedgerEntry("l1", False, True, True, True))
        self.assertIn("ledger-integrity-unverified", v.reasons)

    def test_not_dual_authorized(self):
        v = check_ledger(LedgerEntry("l1", True, False, True, True))
        self.assertIn("ledger-not-dual-authorized", v.reasons)

    def test_not_reconciled(self):
        v = check_ledger(LedgerEntry("l1", True, True, False, True))
        self.assertIn("ledger-not-reconciled", v.reasons)

    def test_not_tamper_evident(self):
        v = check_ledger(LedgerEntry("l1", True, True, True, False))
        self.assertIn("ledger-not-tamper-evident", v.reasons)


class TestRisk(unittest.TestCase):
    def _clean(self):
        a = CustomerAccount("a1", True, True, True, True)
        l = LedgerEntry("l1", True, True, True, True)
        op = BankingOperation("o1", a, l, True, True)
        return score_banking_risk(op, check_account(a), check_ledger(l))

    def test_clean(self):
        r = self._clean()
        self.assertLess(r.score, 20.0)
        self.assertEqual(r.level, "low")

    def test_fraud(self):
        a = CustomerAccount("a1", True, True, True, True)
        l = LedgerEntry("l1", True, True, True, True)
        op = BankingOperation("o1", a, l, True, True)
        r = score_banking_risk(op, check_account(a), check_ledger(l),
                               True)
        self.assertIn("banking-fraud", r.factors)

    def test_bad_account_ledger(self):
        a = CustomerAccount("a1", False, False, False, False)
        l = LedgerEntry("l1", False, False, False, False)
        op = BankingOperation("o1", a, l, False, False)
        r = score_banking_risk(op, check_account(a), check_ledger(l))
        self.assertIn("account-unencrypted", r.factors)
        self.assertIn("ledger-integrity-unverified", r.factors)
        self.assertIn("fraud-detection-inactive", r.factors)
        self.assertIn("compliance-unaudited", r.factors)

    def test_critical(self):
        a = CustomerAccount("a1", False, False, False, False)
        l = LedgerEntry("l1", False, False, False, False)
        op = BankingOperation("o1", a, l, False, False)
        r = score_banking_risk(op, check_account(a), check_ledger(l),
                               True)
        self.assertGreaterEqual(r.score, 70.0)
        self.assertEqual(r.level, "critical")


if __name__ == "__main__":
    unittest.main()
