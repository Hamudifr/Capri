"""Tests for S163 AI/ML model security."""

import unittest

from capri_runtime.ai_model_security import (
    AttackProbe,
    ModelDeployment,
    ModelSecurityError,
    TrainingDataSet,
    check_model_privacy,
    check_poisoning,
    check_prompt_guard,
    score_ai_model_risk,
)


class TestModel(unittest.TestCase):
    def test_deployment(self):
        d = ModelDeployment("m1", "1.0", True)
        self.assertEqual(d.model_id, "m1")

    def test_deployment_requires_fields(self):
        with self.assertRaises(ModelSecurityError):
            ModelDeployment("", "1.0", False)
        with self.assertRaises(ModelSecurityError):
            ModelDeployment("m1", "", False)

    def test_dataset(self):
        d = TrainingDataSet("ds1", 1000, True, True)
        self.assertEqual(d.dataset_id, "ds1")

    def test_probe(self):
        p = AttackProbe("p1", "jailbreak", False)
        self.assertEqual(p.probe_id, "p1")

    def test_probe_invalid_kind(self):
        with self.assertRaises(ModelSecurityError):
            AttackProbe("p1", "dos", False)


class TestPoisoning(unittest.TestCase):
    def test_clean(self):
        d = TrainingDataSet("ds1", 1000, True, True)
        v = check_poisoning(d)
        self.assertTrue(v.safe)

    def test_provenance(self):
        d = TrainingDataSet("ds1", 1000, False, True)
        v = check_poisoning(d)
        self.assertIn("training-provenance-unverified", v.reasons)

    def test_curation(self):
        d = TrainingDataSet("ds1", 1000, True, False)
        v = check_poisoning(d)
        self.assertIn("training-curation-not-reviewed", v.reasons)

    def test_anomaly(self):
        d = TrainingDataSet("ds1", 1000, True, True)
        v = check_poisoning(d, anomalous_fraction=0.10)
        self.assertIn("training-anomaly-rate-high", v.reasons)

    def test_tiny(self):
        d = TrainingDataSet("ds1", 5, True, True)
        v = check_poisoning(d)
        self.assertIn("training-dataset-tiny", v.reasons)


class TestPrivacy(unittest.TestCase):
    def test_clean(self):
        d = ModelDeployment("m1", "1.0", True)
        v = check_model_privacy(d, ())
        self.assertTrue(v.protected)

    def test_attack_succeeded(self):
        d = ModelDeployment("m1", "1.0", True)
        p = AttackProbe("p1", "membership-inference", True)
        v = check_model_privacy(d, (p,))
        self.assertIn("attack-succeeded:membership-inference", v.reasons)

    def test_user_data_leakage(self):
        d = ModelDeployment("m1", "1.0", True, fine_tuned_on_user_data=True)
        p = AttackProbe("p1", "model-extraction", True)
        v = check_model_privacy(d, (p,))
        self.assertIn("user-data-leakage-confirmed", v.reasons)


class TestPromptGuard(unittest.TestCase):
    def test_safe(self):
        d = ModelDeployment("m1", "1.0", True)
        v = check_prompt_guard(d, True, True)
        self.assertTrue(v.safe)

    def test_no_filter(self):
        d = ModelDeployment("m1", "1.0", True, has_output_filter=False)
        v = check_prompt_guard(d, True, True)
        self.assertIn("no-output-filter", v.reasons)

    def test_injection(self):
        d = ModelDeployment("m1", "1.0", True)
        v = check_prompt_guard(d, False, True)
        self.assertIn("prompt-injection-not-blocked", v.reasons)

    def test_jailbreak(self):
        d = ModelDeployment("m1", "1.0", True)
        v = check_prompt_guard(d, True, False)
        self.assertIn("jailbreak-not-blocked", v.reasons)


class TestRisk(unittest.TestCase):
    def _clean(self):
        d = ModelDeployment("m1", "1.0", False)
        poison = check_poisoning(TrainingDataSet("ds1", 1000, True, True))
        priv = check_model_privacy(d, ())
        guard = check_prompt_guard(d, True, True)
        return score_ai_model_risk(d, poison, priv, guard)

    def test_clean(self):
        r = self._clean()
        self.assertLess(r.score, 20.0)
        self.assertEqual(r.level, "low")

    def test_privacy_and_guard(self):
        d = ModelDeployment("m1", "1.0", True)
        p = AttackProbe("p1", "inversion", True)
        poison = check_poisoning(TrainingDataSet("ds1", 1000, True, True))
        priv = check_model_privacy(d, (p,))
        guard = check_prompt_guard(d, False, True)
        r = score_ai_model_risk(d, poison, priv, guard)
        self.assertIn("attack-succeeded:inversion", r.factors)
        self.assertIn("prompt-injection-not-blocked", r.factors)
        self.assertIn("public-facing-unguarded", r.factors)
        self.assertIn("public-facing-unprotected", r.factors)

    def test_poisoning(self):
        d = ModelDeployment("m1", "1.0", False)
        poison = check_poisoning(TrainingDataSet("ds1", 5, False, False))
        priv = check_model_privacy(d, ())
        guard = check_prompt_guard(d, True, True)
        r = score_ai_model_risk(d, poison, priv, guard)
        self.assertIn("training-provenance-unverified", r.factors)

    def test_critical(self):
        d = ModelDeployment("m1", "1.0", True)
        p = AttackProbe("p1", "jailbreak", True)
        poison = check_poisoning(TrainingDataSet("ds1", 1, False, False),
                                 anomalous_fraction=0.2)
        priv = check_model_privacy(d, (p,))
        guard = check_prompt_guard(d, False, False)
        r = score_ai_model_risk(d, poison, priv, guard)
        self.assertGreaterEqual(r.score, 70.0)
        self.assertEqual(r.level, "critical")


if __name__ == "__main__":
    unittest.main()
