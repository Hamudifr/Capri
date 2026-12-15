import unittest

from capri_runtime.model_compression_engineering import (
    CompressionError, CompressionJob, CompressionPlan, CompressedArtifact,
    check_artifact, check_plan, score_compression_risk,
)


def _plan(**over):
    base = dict(plan_id="plan-1", method_valid=True, ratio_targeted=True,
                accuracy_retained=True, pruning_structured=True)
    base.update(over)
    return CompressionPlan(**base)


def _artifact(**over):
    base = dict(artifact_id="art-1", size_verified=True, latency_verified=True,
                accuracy_verified=True, deployment_ready=True)
    base.update(over)
    return CompressedArtifact(**base)


def _job(plan, artifact, **over):
    base = dict(job_id="job-1", plan=plan, artifact=artifact,
                verification_run=True, regression_checked=True)
    base.update(over)
    return CompressionJob(**base)


class TestS229ModelCompression(unittest.TestCase):

    def test_check_plan_pass(self):
        self.assertTrue(check_plan(_plan()).safe)

    def test_check_plan_fail_method(self):
        v = check_plan(_plan(method_valid=False))
        self.assertFalse(v.safe)
        self.assertIn("method-invalid", v.reasons)

    def test_check_plan_fail_ratio(self):
        v = check_plan(_plan(ratio_targeted=False))
        self.assertIn("ratio-untargeted", v.reasons)

    def test_check_plan_fail_accuracy(self):
        v = check_plan(_plan(accuracy_retained=False))
        self.assertIn("accuracy-unretained", v.reasons)

    def test_check_plan_fail_pruning(self):
        v = check_plan(_plan(pruning_structured=False))
        self.assertIn("pruning-unstructured", v.reasons)

    def test_check_artifact_pass(self):
        self.assertTrue(check_artifact(_artifact()).safe)

    def test_check_artifact_fail_size(self):
        v = check_artifact(_artifact(size_verified=False))
        self.assertFalse(v.safe)
        self.assertIn("size-unverified", v.reasons)

    def test_check_artifact_fail_latency(self):
        v = check_artifact(_artifact(latency_verified=False))
        self.assertIn("latency-unverified", v.reasons)

    def test_check_artifact_fail_accuracy(self):
        v = check_artifact(_artifact(accuracy_verified=False))
        self.assertIn("accuracy-unverified", v.reasons)

    def test_check_artifact_fail_deployment(self):
        v = check_artifact(_artifact(deployment_ready=False))
        self.assertIn("deployment-unready", v.reasons)

    def test_score_low_clean(self):
        risk = score_compression_risk(_job(_plan(), _artifact()),
                                      check_plan(_plan()), check_artifact(_artifact()))
        self.assertEqual(risk.level, "low")
        self.assertEqual(risk.score, 0.0)
        self.assertEqual(risk.factors, [])

    def test_score_accuracy_loss_critical(self):
        risk = score_compression_risk(_job(_plan(), _artifact()),
                                      check_plan(_plan()), check_artifact(_artifact()),
                                      accuracy_loss=True)
        self.assertGreater(risk.score, 0.0)
        self.assertIn("accuracy-loss", risk.factors)

    def test_score_plan_reason_weight(self):
        v = check_plan(_plan(method_valid=False))
        risk = score_compression_risk(_job(_plan(method_valid=False), _artifact()),
                                      v, check_artifact(_artifact()))
        self.assertIn("method-invalid", risk.factors)

    def test_score_artifact_reason_weight(self):
        v = check_artifact(_artifact(size_verified=False))
        risk = score_compression_risk(_job(_plan(), _artifact(size_verified=False)),
                                      check_plan(_plan()), v)
        self.assertIn("size-unverified", risk.factors)

    def test_score_verification_unrun(self):
        risk = score_compression_risk(_job(_plan(), _artifact(), verification_run=False),
                                      check_plan(_plan()), check_artifact(_artifact()))
        self.assertIn("verification-unrun", risk.factors)

    def test_score_regression_unchecked(self):
        risk = score_compression_risk(_job(_plan(), _artifact(), regression_checked=False),
                                      check_plan(_plan()), check_artifact(_artifact()))
        self.assertIn("regression-unchecked", risk.factors)

    def test_score_capped(self):
        risk = score_compression_risk(
            _job(_plan(method_valid=False, ratio_targeted=False,
                       accuracy_retained=False, pruning_structured=False),
                 _artifact(size_verified=False, latency_verified=False,
                           accuracy_verified=False, deployment_ready=False),
                 verification_run=False, regression_checked=False),
            check_plan(_plan(method_valid=False, ratio_targeted=False,
                             accuracy_retained=False, pruning_structured=False)),
            check_artifact(_artifact(size_verified=False, latency_verified=False,
                                     accuracy_verified=False, deployment_ready=False)))
        self.assertEqual(risk.score, 100.0)

    def test_invalid_plan_id(self):
        with self.assertRaises(CompressionError):
            CompressionPlan(plan_id="", method_valid=True, ratio_targeted=True,
                            accuracy_retained=True, pruning_structured=True)


if __name__ == "__main__":
    unittest.main()
