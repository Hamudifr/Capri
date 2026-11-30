"""Tests for S205 military/defense-operations security."""

import unittest

from capri_runtime.military_security import (
    CombatSystem,
    MilitaryError,
    MilitaryOperation,
    MilitaryBase,
    check_base,
    check_system,
    score_military_risk,
)


class TestModel(unittest.TestCase):
    def test_base(self):
        b = MilitaryBase("b1", True, True, True, True)
        self.assertEqual(b.base_id, "b1")

    def test_base_requires_id(self):
        with self.assertRaises(MilitaryError):
            MilitaryBase("", True, True, True, True)

    def test_system(self):
        s = CombatSystem("s1", True, True, True, True)
        self.assertEqual(s.system_id, "s1")

    def test_operation(self):
        b = MilitaryBase("b1", True, True, True, True)
        s = CombatSystem("s1", True, True, True, True)
        o = MilitaryOperation("o1", b, s, True, True)
        self.assertEqual(o.operation_id, "o1")


class TestBase(unittest.TestCase):
    def test_safe(self):
        v = check_base(MilitaryBase("b1", True, True, True, True))
        self.assertTrue(v.safe)

    def test_perimeter_unsecured(self):
        v = check_base(MilitaryBase("b1", False, True, True, True))
        self.assertIn("base-perimeter-unsecured", v.reasons)

    def test_access_uncontrolled(self):
        v = check_base(MilitaryBase("b1", True, False, True, True))
        self.assertIn("base-access-uncontrolled", v.reasons)

    def test_surveillance_inactive(self):
        v = check_base(MilitaryBase("b1", True, True, False, True))
        self.assertIn("base-surveillance-inactive", v.reasons)

    def test_systems_uncontrolled(self):
        v = check_base(MilitaryBase("b1", True, True, True, False))
        self.assertIn("base-systems-uncontrolled", v.reasons)


class TestSystem(unittest.TestCase):
    def test_safe(self):
        v = check_system(CombatSystem("s1", True, True, True, True))
        self.assertTrue(v.safe)

    def test_command_unauthorized(self):
        v = check_system(CombatSystem("s1", False, True, True, True))
        self.assertIn("system-command-unauthorized", v.reasons)

    def test_unsecured(self):
        v = check_system(CombatSystem("s1", True, False, True, True))
        self.assertIn("system-unsecured", v.reasons)

    def test_integrity_unchecked(self):
        v = check_system(CombatSystem("s1", True, True, False, True))
        self.assertIn("system-integrity-unchecked", v.reasons)

    def test_access_uncontrolled(self):
        v = check_system(CombatSystem("s1", True, True, True, False))
        self.assertIn("system-access-uncontrolled", v.reasons)


class TestRisk(unittest.TestCase):
    def _clean(self):
        b = MilitaryBase("b1", True, True, True, True)
        s = CombatSystem("s1", True, True, True, True)
        op = MilitaryOperation("o1", b, s, True, True)
        return score_military_risk(op, check_base(b), check_system(s))

    def test_clean(self):
        r = self._clean()
        self.assertLess(r.score, 20.0)
        self.assertEqual(r.level, "low")

    def test_compromise(self):
        b = MilitaryBase("b1", True, True, True, True)
        s = CombatSystem("s1", True, True, True, True)
        op = MilitaryOperation("o1", b, s, True, True)
        risk = score_military_risk(op, check_base(b), check_system(s),
                                   True)
        self.assertIn("system-compromise", risk.factors)

    def test_bad_base_system(self):
        b = MilitaryBase("b1", False, False, False, False)
        s = CombatSystem("s1", False, False, False, False)
        op = MilitaryOperation("o1", b, s, False, False)
        risk = score_military_risk(op, check_base(b), check_system(s))
        self.assertIn("base-perimeter-unsecured", risk.factors)
        self.assertIn("system-command-unauthorized", risk.factors)
        self.assertIn("command-control-unsecured", risk.factors)
        self.assertIn("personnel-credentials-unverified", risk.factors)

    def test_critical(self):
        b = MilitaryBase("b1", False, False, False, False)
        s = CombatSystem("s1", False, False, False, False)
        op = MilitaryOperation("o1", b, s, False, False)
        risk = score_military_risk(op, check_base(b), check_system(s),
                                   True)
        self.assertGreaterEqual(risk.score, 70.0)
        self.assertEqual(risk.level, "critical")


if __name__ == "__main__":
    unittest.main()
