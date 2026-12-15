"""Tests for S179 customs/border security."""

import unittest

from capri_runtime.customs_security import (
    BorderCrossing,
    CargoDeclaration,
    CustomsError,
    CustomsOperation,
    check_crossing,
    check_declaration,
    score_customs_risk,
)


class TestModel(unittest.TestCase):
    def test_crossing(self):
        b = BorderCrossing("b1", True, True, True, True)
        self.assertEqual(b.crossing_id, "b1")

    def test_crossing_requires_id(self):
        with self.assertRaises(CustomsError):
            BorderCrossing("", True, True, True, True)

    def test_declaration(self):
        d = CargoDeclaration("d1", True, True, True, True)
        self.assertEqual(d.declaration_id, "d1")

    def test_operation(self):
        b = BorderCrossing("b1", True, True, True, True)
        d = CargoDeclaration("d1", True, True, True, True)
        o = CustomsOperation("o1", b, d, True, True)
        self.assertEqual(o.operation_id, "o1")


class TestCrossing(unittest.TestCase):
    def test_safe(self):
        v = check_crossing(BorderCrossing("b1", True, True, True, True))
        self.assertTrue(v.safe)

    def test_cargo_unverified(self):
        v = check_crossing(BorderCrossing("b1", False, True, True, True))
        self.assertIn("cargo-unverified", v.reasons)

    def test_documents_unverified(self):
        v = check_crossing(BorderCrossing("b1", True, False, True, True))
        self.assertIn("traveler-documents-unverified", v.reasons)

    def test_capacity_inadequate(self):
        v = check_crossing(BorderCrossing("b1", True, True, False, True))
        self.assertIn("inspection-capacity-inadequate", v.reasons)

    def test_scanner_unverified(self):
        v = check_crossing(BorderCrossing("b1", True, True, True, False))
        self.assertIn("scanner-equipment-unverified", v.reasons)


class TestDeclaration(unittest.TestCase):
    def test_safe(self):
        v = check_declaration(CargoDeclaration("d1", True, True, True,
                                               True))
        self.assertTrue(v.safe)

    def test_contents_mismatched(self):
        v = check_declaration(CargoDeclaration("d1", False, True, True,
                                               True))
        self.assertIn("declaration-contents-mismatched", v.reasons)

    def test_unreviewed(self):
        v = check_declaration(CargoDeclaration("d1", True, False, True,
                                               True))
        self.assertIn("declaration-unreviewed", v.reasons)

    def test_not_risk_screened(self):
        v = check_declaration(CargoDeclaration("d1", True, True, False,
                                               True))
        self.assertIn("declaration-not-risk-screened", v.reasons)

    def test_duties_unassessed(self):
        v = check_declaration(CargoDeclaration("d1", True, True, True,
                                               False))
        self.assertIn("declaration-duties-unassessed", v.reasons)


class TestRisk(unittest.TestCase):
    def _clean(self):
        b = BorderCrossing("b1", True, True, True, True)
        d = CargoDeclaration("d1", True, True, True, True)
        op = CustomsOperation("o1", b, d, True, True)
        return score_customs_risk(op, check_crossing(b),
                                  check_declaration(d))

    def test_clean(self):
        r = self._clean()
        self.assertLess(r.score, 20.0)
        self.assertEqual(r.level, "low")

    def test_breach(self):
        b = BorderCrossing("b1", True, True, True, True)
        d = CargoDeclaration("d1", True, True, True, True)
        op = CustomsOperation("o1", b, d, True, True)
        r = score_customs_risk(op, check_crossing(b),
                               check_declaration(d), True)
        self.assertIn("border-breach", r.factors)

    def test_bad_crossing_declaration(self):
        b = BorderCrossing("b1", False, False, False, False)
        d = CargoDeclaration("d1", False, False, False, False)
        op = CustomsOperation("o1", b, d, False, False)
        r = score_customs_risk(op, check_crossing(b), check_declaration(d))
        self.assertIn("cargo-unverified", r.factors)
        self.assertIn("declaration-contents-mismatched", r.factors)
        self.assertIn("supply-chain-undocumented", r.factors)
        self.assertIn("reconciliation-not-performed", r.factors)

    def test_critical(self):
        b = BorderCrossing("b1", False, False, False, False)
        d = CargoDeclaration("d1", False, False, False, False)
        op = CustomsOperation("o1", b, d, False, False)
        r = score_customs_risk(op, check_crossing(b), check_declaration(d),
                               True)
        self.assertGreaterEqual(r.score, 70.0)
        self.assertEqual(r.level, "critical")


if __name__ == "__main__":
    unittest.main()
