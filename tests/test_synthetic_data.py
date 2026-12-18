"""Tests for S137 synthetic data security."""

import unittest

from capri_runtime.synthetic_data import (
    GenerationConfig,
    SyntheticDataError,
    SyntheticDataset,
    check_leakage,
    detect_drift,
    evaluate_utility,
    score_synthetic_risk,
)


class TestDataset(unittest.TestCase):
    def test_create(self):
        ds = SyntheticDataset("s1", records=[{"id": 1}])
        self.assertEqual(ds.name, "s1")


class TestGenerationConfig(unittest.TestCase):
    def test_valid_methods(self):
        for m in ("gan", "diffusion", "parametric"):
            cfg = GenerationConfig(method=m)
            self.assertEqual(cfg.method, m)

    def test_invalid_method(self):
        with self.assertRaises(SyntheticDataError):
            GenerationConfig(method="magic")


class TestLeakage(unittest.TestCase):
    def test_empty(self):
        v = check_leakage(SyntheticDataset("s"))
        self.assertFalse(v.leaking)

    def test_duplicate_ids(self):
        ds = SyntheticDataset("s", records=[{"id": 1}, {"id": 1}, {"id": 1}])
        v = check_leakage(ds, unique_ratio=0.9)
        self.assertTrue(v.leaking)
        self.assertIn("near-identical-records", v.reasons)

    def test_unattributed(self):
        ds = SyntheticDataset("s", records=[{"id": 1}],
                              source_name="src", generated_by="")
        v = check_leakage(ds)
        self.assertTrue(v.leaking)
        self.assertIn("unattributed-generation", v.reasons)

    def test_clean(self):
        ds = SyntheticDataset("s", records=[{"id": i} for i in range(5)],
                              source_name="src", generated_by="gan")
        v = check_leakage(ds)
        self.assertFalse(v.leaking)


class TestUtility(unittest.TestCase):
    def test_similar_distributions(self):
        syn = SyntheticDataset("s",
                               records=[{"id": i, "x": 10} for i in range(3)])
        src = SyntheticDataset("src",
                               records=[{"id": i, "x": 10} for i in range(3)])
        v = evaluate_utility(syn, src)
        self.assertTrue(v.useful)
        self.assertGreaterEqual(v.score, 0.6)

    def test_mismatched(self):
        syn = SyntheticDataset("s",
                               records=[{"id": i, "x": 100} for i in range(3)])
        src = SyntheticDataset("src",
                               records=[{"id": i, "x": 10} for i in range(3)])
        v = evaluate_utility(syn, src)
        self.assertFalse(v.useful)
        self.assertIn("distribution-mismatch", v.reasons)

    def test_empty(self):
        v = evaluate_utility(SyntheticDataset("s"), SyntheticDataset("src"))
        self.assertFalse(v.useful)
        self.assertIn("empty-datasets", v.reasons)


class TestDrift(unittest.TestCase):
    def test_no_drift(self):
        syn = SyntheticDataset("s",
                               records=[{"id": i, "x": 5} for i in range(3)])
        src = SyntheticDataset("src",
                               records=[{"id": i, "x": 5} for i in range(3)])
        v = detect_drift(syn, src)
        self.assertFalse(v.drifted)

    def test_drift(self):
        syn = SyntheticDataset("s",
                               records=[{"id": i, "x": 500} for i in range(3)])
        src = SyntheticDataset("src",
                               records=[{"id": i, "x": 5} for i in range(3)])
        v = detect_drift(syn, src)
        self.assertTrue(v.drifted)


class TestRisk(unittest.TestCase):
    def _good_dataset(self):
        return SyntheticDataset(
            "s", records=[{"id": i, "x": 10} for i in range(5)],
            source_name="src", generated_by="gan")

    def test_clean(self):
        ds = self._good_dataset()
        cfg = GenerationConfig()
        leakage = check_leakage(ds)
        utility = evaluate_utility(ds, ds)
        r = score_synthetic_risk(ds, cfg, leakage, utility)
        self.assertLess(r.score, 20.0)
        self.assertEqual(r.level, "low")

    def test_leakage_boost(self):
        ds = SyntheticDataset("s", records=[{"id": 1}] * 5)
        cfg = GenerationConfig()
        leakage = check_leakage(ds)
        utility = evaluate_utility(ds, ds)
        r = score_synthetic_risk(ds, cfg, leakage, utility)
        self.assertIn("near-identical-records", r.factors)

    def test_low_utility_boost(self):
        ds = self._good_dataset()
        cfg = GenerationConfig()
        leakage = check_leakage(ds)
        mismatched = SyntheticDataset("m",
                                      records=[{"id": i, "x": 500}
                                               for i in range(5)])
        utility = evaluate_utility(ds, mismatched)
        r = score_synthetic_risk(ds, cfg, leakage, utility)
        self.assertIn("distribution-mismatch", r.factors)

    def test_high_privacy_budget(self):
        ds = self._good_dataset()
        cfg = GenerationConfig(privacy_budget=2.0)
        r = score_synthetic_risk(ds, cfg, check_leakage(ds),
                                 evaluate_utility(ds, ds))
        self.assertIn("high-privacy-budget", r.factors)

    def test_records_over_limit(self):
        ds = SyntheticDataset("s",
                              records=[{"id": i} for i in range(10)],
                              source_name="src", generated_by="gan")
        cfg = GenerationConfig(max_records=5)
        r = score_synthetic_risk(ds, cfg, check_leakage(ds),
                                 evaluate_utility(ds, ds))
        self.assertIn("records-over-limit", r.factors)

    def test_critical(self):
        ds = SyntheticDataset("s", records=[{"id": 1}] * 3,
                              source_name="src", generated_by="")
        cfg = GenerationConfig(privacy_budget=2.0, max_records=1)
        leakage = check_leakage(ds)
        utility = evaluate_utility(ds, ds)
        r = score_synthetic_risk(ds, cfg, leakage, utility)
        self.assertGreaterEqual(r.score, 70.0)
        self.assertEqual(r.level, "critical")


if __name__ == "__main__":
    unittest.main()
