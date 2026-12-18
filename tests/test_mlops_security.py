"""Tests for S173 MLOps and AI-operations security."""

import unittest

from capri_runtime.mlops_security import (
    InferenceService,
    MLOpsError,
    ModelRegistryEntry,
    TrainingPipeline,
    check_pipeline,
    check_registry_entry,
    check_serving,
    score_mlops_risk,
)


class TestModel(unittest.TestCase):
    def test_pipeline(self):
        p = TrainingPipeline("p1", True, True, True)
        self.assertEqual(p.pipeline_id, "p1")

    def test_pipeline_requires_id(self):
        with self.assertRaises(MLOpsError):
            TrainingPipeline("", True, True, True)

    def test_registry_entry(self):
        e = ModelRegistryEntry("m1", "2.0", True, True, True)
        self.assertEqual(e.model_id, "m1")

    def test_service(self):
        s = InferenceService("s1", "m1:2.0", True, True, True)
        self.assertEqual(s.service_id, "s1")


class TestPipeline(unittest.TestCase):
    def test_safe(self):
        v = check_pipeline(TrainingPipeline("p1", True, True, True))
        self.assertTrue(v.safe)

    def test_unsigned(self):
        v = check_pipeline(TrainingPipeline("p1", False, True, True))
        self.assertIn("pipeline-unsigned", v.reasons)

    def test_data_unverified(self):
        v = check_pipeline(TrainingPipeline("p1", True, False, True))
        self.assertIn("pipeline-data-unverified", v.reasons)

    def test_not_reproducible(self):
        v = check_pipeline(TrainingPipeline("p1", True, True, False))
        self.assertIn("pipeline-not-reproducible", v.reasons)


class TestRegistry(unittest.TestCase):
    def test_safe(self):
        v = check_registry_entry(ModelRegistryEntry("m1", "2.0", True,
                                                    True, True))
        self.assertTrue(v.safe)

    def test_unsigned(self):
        v = check_registry_entry(ModelRegistryEntry("m1", "2.0", False,
                                                    True, True))
        self.assertIn("model-unsigned", v.reasons)

    def test_unapproved(self):
        v = check_registry_entry(ModelRegistryEntry("m1", "2.0", True,
                                                    True, False))
        self.assertIn("model-unapproved", v.reasons)

    def test_no_approval_needed(self):
        v = check_registry_entry(ModelRegistryEntry("m1", "2.0", True,
                                                    False, False))
        self.assertNotIn("model-unapproved", v.reasons)


class TestServing(unittest.TestCase):
    def test_safe(self):
        v = check_serving(InferenceService("s1", "m:2.0", True, True, True))
        self.assertTrue(v.safe)

    def test_uncontrolled(self):
        v = check_serving(InferenceService("s1", "m:2.0", False, True, True))
        self.assertIn("serving-access-uncontrolled", v.reasons)

    def test_input_unvalidated(self):
        v = check_serving(InferenceService("s1", "m:2.0", True, False, True))
        self.assertIn("serving-input-unvalidated", v.reasons)

    def test_logging_disabled(self):
        v = check_serving(InferenceService("s1", "m:2.0", True, True,
                                           False))
        self.assertIn("serving-logging-disabled", v.reasons)


class TestRisk(unittest.TestCase):
    def _clean(self):
        p = check_pipeline(TrainingPipeline("p1", True, True, True))
        r = check_registry_entry(ModelRegistryEntry("m1", "2.0", True,
                                                    True, True))
        s = check_serving(InferenceService("s1", "m:2.0", True, True, True))
        return score_mlops_risk(p, r, s, False)

    def test_clean(self):
        r = self._clean()
        self.assertLess(r.score, 20.0)
        self.assertEqual(r.level, "low")

    def test_registry_compromised(self):
        p = check_pipeline(TrainingPipeline("p1", True, True, True))
        r = check_registry_entry(ModelRegistryEntry("m1", "2.0", True,
                                                    True, True))
        s = check_serving(InferenceService("s1", "m:2.0", True, True, True))
        risk = score_mlops_risk(p, r, s, True)
        self.assertIn("registry-compromised", risk.factors)

    def test_bad_registry_pipeline(self):
        p = check_pipeline(TrainingPipeline("p1", False, False, False))
        r = check_registry_entry(ModelRegistryEntry("m1", "2.0", False,
                                                    True, False))
        s = check_serving(InferenceService("s1", "m:2.0", True, True, True))
        risk = score_mlops_risk(p, r, s, False)
        self.assertIn("pipeline-unsigned", risk.factors)
        self.assertIn("model-unapproved", risk.factors)

    def test_critical(self):
        p = check_pipeline(TrainingPipeline("p1", False, False, False))
        r = check_registry_entry(ModelRegistryEntry("m1", "2.0", False,
                                                    True, False))
        s = check_serving(InferenceService("s1", "m:2.0", False, False,
                                           False))
        risk = score_mlops_risk(p, r, s, True)
        self.assertGreaterEqual(risk.score, 70.0)
        self.assertEqual(risk.level, "critical")


if __name__ == "__main__":
    unittest.main()
