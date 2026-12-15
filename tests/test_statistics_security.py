"""Tests for S175 statistical and census-data security."""

import unittest

from capri_runtime.statistics_security import (
    CensusOperation,
    DisclosureControl,
    StatisticsError,
    TabulationRecord,
    check_census,
    check_control,
    check_tabulation,
    score_statistics_risk,
)


class TestModel(unittest.TestCase):
    def test_census(self):
        c = CensusOperation("op1", True, True, True)
        self.assertEqual(c.operation_id, "op1")

    def test_control(self):
        d = DisclosureControl("dc1", "suppression", True, True)
        self.assertEqual(d.control_id, "dc1")

    def test_control_invalid_method(self):
        with self.assertRaises(StatisticsError):
            DisclosureControl("dc1", "hashing", True, True)

    def test_tabulation(self):
        t = TabulationRecord("t1", True, True, True)
        self.assertEqual(t.record_id, "t1")


class TestCensus(unittest.TestCase):
    def test_safe(self):
        v = check_census(CensusOperation("op1", True, True, True))
        self.assertTrue(v.safe)

    def test_collection(self):
        v = check_census(CensusOperation("op1", False, True, True))
        self.assertIn("census-collection-insecure", v.reasons)

    def test_confidentiality(self):
        v = check_census(CensusOperation("op1", True, False, True))
        self.assertIn("confidentiality-unprotected", v.reasons)

    def test_not_audited(self):
        v = check_census(CensusOperation("op1", True, True, False))
        self.assertIn("census-not-audited", v.reasons)


class TestControl(unittest.TestCase):
    def test_safe(self):
        v = check_control(DisclosureControl("dc1", "rounding", True, True))
        self.assertTrue(v.safe)

    def test_threshold(self):
        v = check_control(DisclosureControl("dc1", "suppression", False,
                                            True))
        self.assertIn("control-threshold-not-enforced", v.reasons)

    def test_not_reviewed(self):
        v = check_control(DisclosureControl("dc1", "top-coding", True,
                                            False))
        self.assertIn("control-not-reviewed", v.reasons)


class TestTabulation(unittest.TestCase):
    def test_safe(self):
        v = check_tabulation(TabulationRecord("t1", True, True, True))
        self.assertTrue(v.safe)

    def test_source_unverified(self):
        v = check_tabulation(TabulationRecord("t1", False, True, True))
        self.assertIn("tabulation-source-unverified", v.reasons)

    def test_aggregate_unchecked(self):
        v = check_tabulation(TabulationRecord("t1", True, False, True))
        self.assertIn("tabulation-aggregate-unchecked", v.reasons)

    def test_published_unverified(self):
        v = check_tabulation(TabulationRecord("t1", True, False, True))
        self.assertIn("tabulation-published-unverified", v.reasons)

    def test_unpublished_ok(self):
        v = check_tabulation(TabulationRecord("t1", True, False, False))
        self.assertNotIn("tabulation-published-unverified", v.reasons)


class TestRisk(unittest.TestCase):
    def _clean(self):
        c = check_census(CensusOperation("op1", True, True, True))
        d = check_control(DisclosureControl("dc1", "suppression", True,
                                            True))
        t = check_tabulation(TabulationRecord("t1", True, True, True))
        return score_statistics_risk(c, d, t, False)

    def test_clean(self):
        r = self._clean()
        self.assertLess(r.score, 20.0)
        self.assertEqual(r.level, "low")

    def test_reidentification(self):
        c = check_census(CensusOperation("op1", True, True, True))
        d = check_control(DisclosureControl("dc1", "suppression", True,
                                            True))
        t = check_tabulation(TabulationRecord("t1", True, True, True))
        r = score_statistics_risk(c, d, t, True)
        self.assertIn("reidentification-evidence", r.factors)

    def test_bad_census_control(self):
        c = check_census(CensusOperation("op1", False, False, False))
        d = check_control(DisclosureControl("dc1", "k-anonymity", False,
                                            False))
        t = check_tabulation(TabulationRecord("t1", True, True, True))
        r = score_statistics_risk(c, d, t, False)
        self.assertIn("census-collection-insecure", r.factors)
        self.assertIn("control-threshold-not-enforced", r.factors)

    def test_critical(self):
        c = check_census(CensusOperation("op1", False, False, False))
        d = check_control(DisclosureControl("dc1", "noise-addition", False,
                                            False))
        t = check_tabulation(TabulationRecord("t1", False, False, False))
        r = score_statistics_risk(c, d, t, True)
        self.assertGreaterEqual(r.score, 70.0)
        self.assertEqual(r.level, "critical")


if __name__ == "__main__":
    unittest.main()
