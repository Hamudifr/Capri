"""Tests for S182 retail/point-of-sale security."""

import unittest

from capri_runtime.retail_security import (
    CustomerRecord,
    POSTerminal,
    RetailError,
    RetailOperation,
    check_customer,
    check_terminal,
    score_retail_risk,
)


class TestModel(unittest.TestCase):
    def test_terminal(self):
        t = POSTerminal("t1", True, True, True, True)
        self.assertEqual(t.terminal_id, "t1")

    def test_terminal_requires_id(self):
        with self.assertRaises(RetailError):
            POSTerminal("", True, True, True, True)

    def test_customer(self):
        c = CustomerRecord("c1", True, True, True, True)
        self.assertEqual(c.record_id, "c1")

    def test_operation(self):
        t = POSTerminal("t1", True, True, True, True)
        c = CustomerRecord("c1", True, True, True, True)
        o = RetailOperation("o1", t, c, True, True)
        self.assertEqual(o.operation_id, "o1")


class TestTerminal(unittest.TestCase):
    def test_safe(self):
        v = check_terminal(POSTerminal("t1", True, True, True, True))
        self.assertTrue(v.safe)

    def test_unencrypted(self):
        v = check_terminal(POSTerminal("t1", False, True, True, True))
        self.assertIn("terminal-unencrypted", v.reasons)

    def test_payment_data_stored(self):
        v = check_terminal(POSTerminal("t1", True, False, True, True))
        self.assertIn("payment-data-stored", v.reasons)

    def test_access_uncontrolled(self):
        v = check_terminal(POSTerminal("t1", True, True, False, True))
        self.assertIn("terminal-access-uncontrolled", v.reasons)

    def test_unpatched(self):
        v = check_terminal(POSTerminal("t1", True, True, True, False))
        self.assertIn("terminal-unpatched", v.reasons)


class TestCustomer(unittest.TestCase):
    def test_safe(self):
        v = check_customer(CustomerRecord("c1", True, True, True, True))
        self.assertTrue(v.safe)

    def test_data_unencrypted(self):
        v = check_customer(CustomerRecord("c1", False, True, True, True))
        self.assertIn("customer-data-unencrypted", v.reasons)

    def test_access_unrestricted(self):
        v = check_customer(CustomerRecord("c1", True, False, True, True))
        self.assertIn("customer-access-unrestricted", v.reasons)

    def test_not_audited(self):
        v = check_customer(CustomerRecord("c1", True, True, False, True))
        self.assertIn("customer-not-audited", v.reasons)

    def test_out_of_pci_scope(self):
        v = check_customer(CustomerRecord("c1", True, True, True, False))
        self.assertIn("customer-out-of-pci-scope", v.reasons)


class TestRisk(unittest.TestCase):
    def _clean(self):
        t = POSTerminal("t1", True, True, True, True)
        c = CustomerRecord("c1", True, True, True, True)
        op = RetailOperation("o1", t, c, True, True)
        return score_retail_risk(op, check_terminal(t), check_customer(c))

    def test_clean(self):
        r = self._clean()
        self.assertLess(r.score, 20.0)
        self.assertEqual(r.level, "low")

    def test_card_compromise(self):
        t = POSTerminal("t1", True, True, True, True)
        c = CustomerRecord("c1", True, True, True, True)
        op = RetailOperation("o1", t, c, True, True)
        r = score_retail_risk(op, check_terminal(t), check_customer(c),
                              True)
        self.assertIn("card-data-compromise", r.factors)

    def test_bad_terminal_customer(self):
        t = POSTerminal("t1", False, False, False, False)
        c = CustomerRecord("c1", False, False, False, False)
        op = RetailOperation("o1", t, c, False, False)
        r = score_retail_risk(op, check_terminal(t), check_customer(c))
        self.assertIn("terminal-unencrypted", r.factors)
        self.assertIn("customer-data-unencrypted", r.factors)
        self.assertIn("inventory-unverified", r.factors)
        self.assertIn("refund-uncontrolled", r.factors)

    def test_critical(self):
        t = POSTerminal("t1", False, False, False, False)
        c = CustomerRecord("c1", False, False, False, False)
        op = RetailOperation("o1", t, c, False, False)
        r = score_retail_risk(op, check_terminal(t), check_customer(c),
                              True)
        self.assertGreaterEqual(r.score, 70.0)
        self.assertEqual(r.level, "critical")


if __name__ == "__main__":
    unittest.main()
