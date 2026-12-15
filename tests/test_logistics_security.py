"""Tests for S183 logistics/supply-chain security."""

import unittest

from capri_runtime.logistics_security import (
    FreightShipment,
    LogisticsError,
    LogisticsOperation,
    Warehouse,
    check_shipment,
    check_warehouse,
    score_logistics_risk,
)


class TestModel(unittest.TestCase):
    def test_warehouse(self):
        w = Warehouse("w1", True, True, True, True)
        self.assertEqual(w.warehouse_id, "w1")

    def test_warehouse_requires_id(self):
        with self.assertRaises(LogisticsError):
            Warehouse("", True, True, True, True)

    def test_shipment(self):
        s = FreightShipment("s1", True, True, True, True)
        self.assertEqual(s.shipment_id, "s1")

    def test_operation(self):
        w = Warehouse("w1", True, True, True, True)
        s = FreightShipment("s1", True, True, True, True)
        o = LogisticsOperation("o1", w, s, True, True)
        self.assertEqual(o.operation_id, "o1")


class TestWarehouse(unittest.TestCase):
    def test_safe(self):
        v = check_warehouse(Warehouse("w1", True, True, True, True))
        self.assertTrue(v.safe)

    def test_access_uncontrolled(self):
        v = check_warehouse(Warehouse("w1", False, True, True, True))
        self.assertIn("warehouse-access-uncontrolled", v.reasons)

    def test_inventory_unverified(self):
        v = check_warehouse(Warehouse("w1", True, False, True, True))
        self.assertIn("inventory-unverified", v.reasons)

    def test_cargo_unsegregated(self):
        v = check_warehouse(Warehouse("w1", True, True, False, True))
        self.assertIn("cargo-unsegregated", v.reasons)

    def test_not_audited(self):
        v = check_warehouse(Warehouse("w1", True, True, True, False))
        self.assertIn("warehouse-not-audited", v.reasons)


class TestShipment(unittest.TestCase):
    def test_safe(self):
        v = check_shipment(FreightShipment("s1", True, True, True, True))
        self.assertTrue(v.safe)

    def test_custody_unverified(self):
        v = check_shipment(FreightShipment("s1", False, True, True, True))
        self.assertIn("shipment-custody-unverified", v.reasons)

    def test_tracking_tamperable(self):
        v = check_shipment(FreightShipment("s1", True, False, True, True))
        self.assertIn("shipment-tracking-tamperable", v.reasons)

    def test_transport_unsecured(self):
        v = check_shipment(FreightShipment("s1", True, True, False, True))
        self.assertIn("transport-unsecured", v.reasons)

    def test_delivery_unconfirmed(self):
        v = check_shipment(FreightShipment("s1", True, True, True, False))
        self.assertIn("delivery-unconfirmed", v.reasons)


class TestRisk(unittest.TestCase):
    def _clean(self):
        w = Warehouse("w1", True, True, True, True)
        s = FreightShipment("s1", True, True, True, True)
        op = LogisticsOperation("o1", w, s, True, True)
        return score_logistics_risk(op, check_warehouse(w),
                                    check_shipment(s))

    def test_clean(self):
        r = self._clean()
        self.assertLess(r.score, 20.0)
        self.assertEqual(r.level, "low")

    def test_cargo_theft(self):
        w = Warehouse("w1", True, True, True, True)
        s = FreightShipment("s1", True, True, True, True)
        op = LogisticsOperation("o1", w, s, True, True)
        r = score_logistics_risk(op, check_warehouse(w), check_shipment(s),
                                 True)
        self.assertIn("cargo-theft", r.factors)

    def test_bad_warehouse_shipment(self):
        w = Warehouse("w1", False, False, False, False)
        s = FreightShipment("s1", False, False, False, False)
        op = LogisticsOperation("o1", w, s, False, False)
        r = score_logistics_risk(op, check_warehouse(w), check_shipment(s))
        self.assertIn("warehouse-access-uncontrolled", r.factors)
        self.assertIn("shipment-custody-unverified", r.factors)
        self.assertIn("supplier-unverified", r.factors)
        self.assertIn("customs-docs-incomplete", r.factors)

    def test_critical(self):
        w = Warehouse("w1", False, False, False, False)
        s = FreightShipment("s1", False, False, False, False)
        op = LogisticsOperation("o1", w, s, False, False)
        r = score_logistics_risk(op, check_warehouse(w), check_shipment(s),
                                 True)
        self.assertGreaterEqual(r.score, 70.0)
        self.assertEqual(r.level, "critical")


if __name__ == "__main__":
    unittest.main()
