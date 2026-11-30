"""Tests for S185 mining/extraction security."""

import unittest

from capri_runtime.mining_security import (
    ExtractionSite,
    MaterialBatch,
    MiningError,
    MiningOperation,
    check_batch,
    check_site,
    score_mining_risk,
)


class TestModel(unittest.TestCase):
    def test_site(self):
        s = ExtractionSite("s1", True, True, True, True)
        self.assertEqual(s.site_id, "s1")

    def test_site_requires_id(self):
        with self.assertRaises(MiningError):
            ExtractionSite("", True, True, True, True)

    def test_batch(self):
        b = MaterialBatch("b1", True, True, True, True)
        self.assertEqual(b.batch_id, "b1")

    def test_operation(self):
        s = ExtractionSite("s1", True, True, True, True)
        b = MaterialBatch("b1", True, True, True, True)
        o = MiningOperation("o1", s, b, True, True)
        self.assertEqual(o.operation_id, "o1")


class TestSite(unittest.TestCase):
    def test_safe(self):
        v = check_site(ExtractionSite("s1", True, True, True, True))
        self.assertTrue(v.safe)

    def test_access_uncontrolled(self):
        v = check_site(ExtractionSite("s1", False, True, True, True))
        self.assertIn("site-access-uncontrolled", v.reasons)

    def test_permit_unverified(self):
        v = check_site(ExtractionSite("s1", True, False, True, True))
        self.assertIn("site-permit-unverified", v.reasons)

    def test_safety_monitoring(self):
        v = check_site(ExtractionSite("s1", True, True, False, True))
        self.assertIn("safety-monitoring-inactive", v.reasons)

    def test_environmental(self):
        v = check_site(ExtractionSite("s1", True, True, True, False))
        self.assertIn("environmental-controls-unverified", v.reasons)


class TestBatch(unittest.TestCase):
    def test_safe(self):
        v = check_batch(MaterialBatch("b1", True, True, True, True))
        self.assertTrue(v.safe)

    def test_origin(self):
        v = check_batch(MaterialBatch("b1", False, True, True, True))
        self.assertIn("batch-origin-unverified", v.reasons)

    def test_quantity(self):
        v = check_batch(MaterialBatch("b1", True, False, True, True))
        self.assertIn("batch-quantity-unrecorded", v.reasons)

    def test_composition(self):
        v = check_batch(MaterialBatch("b1", True, True, False, True))
        self.assertIn("batch-composition-unverified", v.reasons)

    def test_transport_unsealed(self):
        v = check_batch(MaterialBatch("b1", True, True, True, False))
        self.assertIn("batch-transport-unsealed", v.reasons)


class TestRisk(unittest.TestCase):
    def _clean(self):
        s = ExtractionSite("s1", True, True, True, True)
        b = MaterialBatch("b1", True, True, True, True)
        op = MiningOperation("o1", s, b, True, True)
        return score_mining_risk(op, check_site(s), check_batch(b))

    def test_clean(self):
        r = self._clean()
        self.assertLess(r.score, 20.0)
        self.assertEqual(r.level, "low")

    def test_diversion(self):
        s = ExtractionSite("s1", True, True, True, True)
        b = MaterialBatch("b1", True, True, True, True)
        op = MiningOperation("o1", s, b, True, True)
        r = score_mining_risk(op, check_site(s), check_batch(b), True)
        self.assertIn("material-diversion", r.factors)

    def test_bad_site_batch(self):
        s = ExtractionSite("s1", False, False, False, False)
        b = MaterialBatch("b1", False, False, False, False)
        op = MiningOperation("o1", s, b, False, False)
        r = score_mining_risk(op, check_site(s), check_batch(b))
        self.assertIn("site-access-uncontrolled", r.factors)
        self.assertIn("batch-origin-unverified", r.factors)
        self.assertIn("worker-training-unverified", r.factors)
        self.assertIn("compliance-unaudited", r.factors)

    def test_critical(self):
        s = ExtractionSite("s1", False, False, False, False)
        b = MaterialBatch("b1", False, False, False, False)
        op = MiningOperation("o1", s, b, False, False)
        r = score_mining_risk(op, check_site(s), check_batch(b), True)
        self.assertGreaterEqual(r.score, 70.0)
        self.assertEqual(r.level, "critical")


if __name__ == "__main__":
    unittest.main()
