"""Tests for S174 chemical, biological, and clinical security."""

import unittest

from capri_runtime.bio_security import (
    BioSample,
    BioError,
    ClinicalTrial,
    HazardousAgent,
    check_agent,
    check_sample,
    check_trial,
    score_bio_risk,
)


class TestModel(unittest.TestCase):
    def test_agent(self):
        a = HazardousAgent("a1", "chemical", True, True, True)
        self.assertEqual(a.agent_id, "a1")

    def test_agent_invalid_category(self):
        with self.assertRaises(BioError):
            HazardousAgent("a1", "minerals", True, True, True)

    def test_sample(self):
        s = BioSample("s1", True, True, True)
        self.assertEqual(s.sample_id, "s1")

    def test_trial(self):
        t = ClinicalTrial("t1", True, True, True)
        self.assertEqual(t.trial_id, "t1")


class TestAgent(unittest.TestCase):
    def test_safe(self):
        v = check_agent(HazardousAgent("a1", "chemical", True, True, True))
        self.assertTrue(v.safe)

    def test_unaccounted(self):
        v = check_agent(HazardousAgent("a1", "biological", False, True,
                                       True))
        self.assertIn("agent-unaccounted", v.reasons)

    def test_access_uncontrolled(self):
        v = check_agent(HazardousAgent("a1", "toxin", True, False, True))
        self.assertIn("agent-access-uncontrolled", v.reasons)

    def test_inventory_mismatch(self):
        v = check_agent(HazardousAgent("a1", "chemical", True, True, False))
        self.assertIn("agent-inventory-mismatch", v.reasons)


class TestSample(unittest.TestCase):
    def test_safe(self):
        v = check_sample(BioSample("s1", True, True, True))
        self.assertTrue(v.safe)

    def test_custody(self):
        v = check_sample(BioSample("s1", False, True, True))
        self.assertIn("custody-unverified", v.reasons)

    def test_unsealed(self):
        v = check_sample(BioSample("s1", True, False, True))
        self.assertIn("transport-unsealed", v.reasons)

    def test_temperature(self):
        v = check_sample(BioSample("s1", True, True, False))
        self.assertIn("storage-temperature-failure", v.reasons)


class TestTrial(unittest.TestCase):
    def test_safe(self):
        v = check_trial(ClinicalTrial("t1", True, True, True))
        self.assertTrue(v.safe)

    def test_integrity(self):
        v = check_trial(ClinicalTrial("t1", False, True, True))
        self.assertIn("trial-data-integrity-unchecked", v.reasons)

    def test_consent(self):
        v = check_trial(ClinicalTrial("t1", True, False, True))
        self.assertIn("trial-consent-unverified", v.reasons)

    def test_unlocked(self):
        v = check_trial(ClinicalTrial("t1", True, True, False))
        self.assertIn("trial-results-unlocked", v.reasons)


class TestRisk(unittest.TestCase):
    def _clean(self):
        a = check_agent(HazardousAgent("a1", "chemical", True, True, True))
        s = check_sample(BioSample("s1", True, True, True))
        t = check_trial(ClinicalTrial("t1", True, True, True))
        return score_bio_risk(a, s, t, False)

    def test_clean(self):
        r = self._clean()
        self.assertLess(r.score, 20.0)
        self.assertEqual(r.level, "low")

    def test_diversion(self):
        a = check_agent(HazardousAgent("a1", "chemical", True, True, True))
        s = check_sample(BioSample("s1", True, True, True))
        t = check_trial(ClinicalTrial("t1", True, True, True))
        r = score_bio_risk(a, s, t, True)
        self.assertIn("agent-diversion", r.factors)

    def test_bad_agent_sample(self):
        a = check_agent(HazardousAgent("a1", "biological", False, False,
                                       False))
        s = check_sample(BioSample("s1", False, False, False))
        t = check_trial(ClinicalTrial("t1", True, True, True))
        r = score_bio_risk(a, s, t, False)
        self.assertIn("agent-unaccounted", r.factors)
        self.assertIn("custody-unverified", r.factors)

    def test_critical(self):
        a = check_agent(HazardousAgent("a1", "toxin", False, False, False))
        s = check_sample(BioSample("s1", False, False, False))
        t = check_trial(ClinicalTrial("t1", False, False, False))
        r = score_bio_risk(a, s, t, True)
        self.assertGreaterEqual(r.score, 70.0)
        self.assertEqual(r.level, "critical")


if __name__ == "__main__":
    unittest.main()
