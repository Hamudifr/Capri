"""Tests for S201 petroleum/oil-gas/refining security."""

import unittest

from capri_runtime.petroleum_security import (
    ExtractionFacility,
    PetroleumError,
    PetroleumOperation,
    RefineryOperation,
    check_facility,
    check_refinery,
    score_petroleum_risk,
)


class TestModel(unittest.TestCase):
    def test_facility(self):
        f = ExtractionFacility("f1", True, True, True, True)
        self.assertEqual(f.facility_id, "f1")

    def test_facility_requires_id(self):
        with self.assertRaises(PetroleumError):
            ExtractionFacility("", True, True, True, True)

    def test_refinery(self):
        r = RefineryOperation("r1", True, True, True, True)
        self.assertEqual(r.refinery_id, "r1")

    def test_operation(self):
        f = ExtractionFacility("f1", True, True, True, True)
        r = RefineryOperation("r1", True, True, True, True)
        o = PetroleumOperation("o1", f, r, True, True)
        self.assertEqual(o.operation_id, "o1")


class TestFacility(unittest.TestCase):
    def test_safe(self):
        v = check_facility(ExtractionFacility("f1", True, True, True, True))
        self.assertTrue(v.safe)

    def test_access_uncontrolled(self):
        v = check_facility(ExtractionFacility("f1", False, True, True,
                                             True))
        self.assertIn("facility-access-uncontrolled", v.reasons)

    def test_safety_unverified(self):
        v = check_facility(ExtractionFacility("f1", True, False, True,
                                             True))
        self.assertIn("safety-systems-unverified", v.reasons)

    def test_environmental(self):
        v = check_facility(ExtractionFacility("f1", True, True, False,
                                             True))
        self.assertIn("environmental-controls-unverified", v.reasons)

    def test_systems_uncontrolled(self):
        v = check_facility(ExtractionFacility("f1", True, True, True,
                                             False))
        self.assertIn("systems-access-uncontrolled", v.reasons)


class TestRefinery(unittest.TestCase):
    def test_safe(self):
        v = check_refinery(RefineryOperation("r1", True, True, True, True))
        self.assertTrue(v.safe)

    def test_process_unsecured(self):
        v = check_refinery(RefineryOperation("r1", False, True, True,
                                             True))
        self.assertIn("process-control-unsecured", v.reasons)

    def test_interlocks_unverified(self):
        v = check_refinery(RefineryOperation("r1", True, False, True,
                                             True))
        self.assertIn("safety-interlocks-unverified", v.reasons)

    def test_product_unchecked(self):
        v = check_refinery(RefineryOperation("r1", True, True, False,
                                             True))
        self.assertIn("product-integrity-unchecked", v.reasons)

    def test_not_audited(self):
        v = check_refinery(RefineryOperation("r1", True, True, True,
                                             False))
        self.assertIn("refinery-not-audited", v.reasons)


class TestRisk(unittest.TestCase):
    def _clean(self):
        f = ExtractionFacility("f1", True, True, True, True)
        r = RefineryOperation("r1", True, True, True, True)
        op = PetroleumOperation("o1", f, r, True, True)
        return score_petroleum_risk(op, check_facility(f),
                                    check_refinery(r))

    def test_clean(self):
        r = self._clean()
        self.assertLess(r.score, 20.0)
        self.assertEqual(r.level, "low")

    def test_incident(self):
        f = ExtractionFacility("f1", True, True, True, True)
        r = RefineryOperation("r1", True, True, True, True)
        op = PetroleumOperation("o1", f, r, True, True)
        risk = score_petroleum_risk(op, check_facility(f),
                                    check_refinery(r), True)
        self.assertIn("operational-incident", risk.factors)

    def test_bad_facility_refinery(self):
        f = ExtractionFacility("f1", False, False, False, False)
        r = RefineryOperation("r1", False, False, False, False)
        op = PetroleumOperation("o1", f, r, False, False)
        risk = score_petroleum_risk(op, check_facility(f),
                                    check_refinery(r))
        self.assertIn("facility-access-uncontrolled", risk.factors)
        self.assertIn("process-control-unsecured", risk.factors)
        self.assertIn("pipeline-integrity-unchecked", risk.factors)
        self.assertIn("compliance-unaudited", risk.factors)

    def test_critical(self):
        f = ExtractionFacility("f1", False, False, False, False)
        r = RefineryOperation("r1", False, False, False, False)
        op = PetroleumOperation("o1", f, r, False, False)
        risk = score_petroleum_risk(op, check_facility(f),
                                    check_refinery(r), True)
        self.assertGreaterEqual(risk.score, 70.0)
        self.assertEqual(risk.level, "critical")


if __name__ == "__main__":
    unittest.main()
