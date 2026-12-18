"""Tests for S199 labor/workplace security."""

import unittest

from capri_runtime.labor_security import (
    EmployeeRecord,
    LaborError,
    LaborOperation,
    WorkplaceEnvironment,
    check_employee,
    check_workplace,
    score_labor_risk,
)


class TestModel(unittest.TestCase):
    def test_employee(self):
        e = EmployeeRecord("e1", True, True, True, True)
        self.assertEqual(e.record_id, "e1")

    def test_employee_requires_id(self):
        with self.assertRaises(LaborError):
            EmployeeRecord("", True, True, True, True)

    def test_workplace(self):
        w = WorkplaceEnvironment("w1", True, True, True, True)
        self.assertEqual(w.workplace_id, "w1")

    def test_operation(self):
        e = EmployeeRecord("e1", True, True, True, True)
        w = WorkplaceEnvironment("w1", True, True, True, True)
        o = LaborOperation("o1", e, w, True, True)
        self.assertEqual(o.operation_id, "o1")


class TestEmployee(unittest.TestCase):
    def test_safe(self):
        v = check_employee(EmployeeRecord("e1", True, True, True, True))
        self.assertTrue(v.safe)

    def test_unencrypted(self):
        v = check_employee(EmployeeRecord("e1", False, True, True, True))
        self.assertIn("employee-record-unencrypted", v.reasons)

    def test_access_unrestricted(self):
        v = check_employee(EmployeeRecord("e1", True, False, True, True))
        self.assertIn("employee-record-access-unrestricted", v.reasons)

    def test_integrity_unverified(self):
        v = check_employee(EmployeeRecord("e1", True, True, False, True))
        self.assertIn("employee-record-integrity-unverified", v.reasons)

    def test_not_audited(self):
        v = check_employee(EmployeeRecord("e1", True, True, True, False))
        self.assertIn("employee-record-not-audited", v.reasons)


class TestWorkplace(unittest.TestCase):
    def test_safe(self):
        v = check_workplace(WorkplaceEnvironment("w1", True, True, True,
                                                 True))
        self.assertTrue(v.safe)

    def test_access_uncontrolled(self):
        v = check_workplace(WorkplaceEnvironment("w1", False, True, True,
                                                 True))
        self.assertIn("workplace-access-uncontrolled", v.reasons)

    def test_safety_unverified(self):
        v = check_workplace(WorkplaceEnvironment("w1", True, False, True,
                                                 True))
        self.assertIn("workplace-safety-unverified", v.reasons)

    def test_systems_uncontrolled(self):
        v = check_workplace(WorkplaceEnvironment("w1", True, True, False,
                                                 True))
        self.assertIn("workplace-systems-uncontrolled", v.reasons)

    def test_monitoring_noncompliant(self):
        v = check_workplace(WorkplaceEnvironment("w1", True, True, True,
                                                 False))
        self.assertIn("workplace-monitoring-noncompliant", v.reasons)


class TestRisk(unittest.TestCase):
    def _clean(self):
        e = EmployeeRecord("e1", True, True, True, True)
        w = WorkplaceEnvironment("w1", True, True, True, True)
        op = LaborOperation("o1", e, w, True, True)
        return score_labor_risk(op, check_employee(e),
                                check_workplace(w))

    def test_clean(self):
        r = self._clean()
        self.assertLess(r.score, 20.0)
        self.assertEqual(r.level, "low")

    def test_breach(self):
        e = EmployeeRecord("e1", True, True, True, True)
        w = WorkplaceEnvironment("w1", True, True, True, True)
        op = LaborOperation("o1", e, w, True, True)
        risk = score_labor_risk(op, check_employee(e),
                                check_workplace(w), True)
        self.assertIn("employee-data-breach", risk.factors)

    def test_bad_employee_workplace(self):
        e = EmployeeRecord("e1", False, False, False, False)
        w = WorkplaceEnvironment("w1", False, False, False, False)
        op = LaborOperation("o1", e, w, False, False)
        risk = score_labor_risk(op, check_employee(e), check_workplace(w))
        self.assertIn("employee-record-unencrypted", risk.factors)
        self.assertIn("workplace-access-uncontrolled", risk.factors)
        self.assertIn("hr-system-unsecured", risk.factors)
        self.assertIn("policy-compliance-unaudited", risk.factors)

    def test_critical(self):
        e = EmployeeRecord("e1", False, False, False, False)
        w = WorkplaceEnvironment("w1", False, False, False, False)
        op = LaborOperation("o1", e, w, False, False)
        risk = score_labor_risk(op, check_employee(e),
                                check_workplace(w), True)
        self.assertGreaterEqual(risk.score, 70.0)
        self.assertEqual(risk.level, "critical")


if __name__ == "__main__":
    unittest.main()
