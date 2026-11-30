"""Tests for S184 agriculture/agri-food security."""

import unittest

from capri_runtime.agriculture_security import (
    AgriFoodOperation,
    AgricultureError,
    CropOperation,
    LivestockOperation,
    check_crop,
    check_livestock,
    score_agriculture_risk,
)


class TestModel(unittest.TestCase):
    def test_crop(self):
        c = CropOperation("c1", True, True, True, True)
        self.assertEqual(c.operation_id, "c1")

    def test_crop_requires_id(self):
        with self.assertRaises(AgricultureError):
            CropOperation("", True, True, True, True)

    def test_livestock(self):
        l = LivestockOperation("l1", True, True, True, True)
        self.assertEqual(l.operation_id, "l1")

    def test_operation(self):
        c = CropOperation("c1", True, True, True, True)
        l = LivestockOperation("l1", True, True, True, True)
        o = AgriFoodOperation("o1", c, l, True, True)
        self.assertEqual(o.operation_id, "o1")


class TestCrop(unittest.TestCase):
    def test_safe(self):
        v = check_crop(CropOperation("c1", True, True, True, True))
        self.assertTrue(v.safe)

    def test_seed_provenance(self):
        v = check_crop(CropOperation("c1", False, True, True, True))
        self.assertIn("seed-provenance-unverified", v.reasons)

    def test_pesticide_unrecorded(self):
        v = check_crop(CropOperation("c1", True, False, True, True))
        self.assertIn("pesticide-use-unrecorded", v.reasons)

    def test_harvest_untraceable(self):
        v = check_crop(CropOperation("c1", True, True, False, True))
        self.assertIn("harvest-untraceable", v.reasons)

    def test_storage_temperature(self):
        v = check_crop(CropOperation("c1", True, True, True, False))
        self.assertIn("storage-temperature-uncontrolled", v.reasons)


class TestLivestock(unittest.TestCase):
    def test_safe(self):
        v = check_livestock(LivestockOperation("l1", True, True, True,
                                               True))
        self.assertTrue(v.safe)

    def test_identification(self):
        v = check_livestock(LivestockOperation("l1", False, True, True,
                                               True))
        self.assertIn("animal-identification-unverified", v.reasons)

    def test_vaccination(self):
        v = check_livestock(LivestockOperation("l1", True, False, True,
                                               True))
        self.assertIn("vaccination-unrecorded", v.reasons)

    def test_movement(self):
        v = check_livestock(LivestockOperation("l1", True, True, False,
                                               True))
        self.assertIn("animal-movement-undocumented", v.reasons)

    def test_feed(self):
        v = check_livestock(LivestockOperation("l1", True, True, True,
                                               False))
        self.assertIn("feed-provenance-unverified", v.reasons)


class TestRisk(unittest.TestCase):
    def _clean(self):
        c = CropOperation("c1", True, True, True, True)
        l = LivestockOperation("l1", True, True, True, True)
        op = AgriFoodOperation("o1", c, l, True, True)
        return score_agriculture_risk(op, check_crop(c),
                                      check_livestock(l))

    def test_clean(self):
        r = self._clean()
        self.assertLess(r.score, 20.0)
        self.assertEqual(r.level, "low")

    def test_contamination(self):
        c = CropOperation("c1", True, True, True, True)
        l = LivestockOperation("l1", True, True, True, True)
        op = AgriFoodOperation("o1", c, l, True, True)
        r = score_agriculture_risk(op, check_crop(c),
                                   check_livestock(l), True)
        self.assertIn("food-contamination", r.factors)

    def test_bad_crop_livestock(self):
        c = CropOperation("c1", False, False, False, False)
        l = LivestockOperation("l1", False, False, False, False)
        op = AgriFoodOperation("o1", c, l, False, False)
        r = score_agriculture_risk(op, check_crop(c),
                                   check_livestock(l))
        self.assertIn("seed-provenance-unverified", r.factors)
        self.assertIn("animal-identification-unverified", r.factors)
        self.assertIn("food-safety-uninspected", r.factors)
        self.assertIn("recall-traceability-unverified", r.factors)

    def test_critical(self):
        c = CropOperation("c1", False, False, False, False)
        l = LivestockOperation("l1", False, False, False, False)
        op = AgriFoodOperation("o1", c, l, False, False)
        r = score_agriculture_risk(op, check_crop(c),
                                   check_livestock(l), True)
        self.assertGreaterEqual(r.score, 70.0)
        self.assertEqual(r.level, "critical")


if __name__ == "__main__":
    unittest.main()
