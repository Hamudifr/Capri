"""Tests for capri_runtime.cloud_posture (S118)."""

import unittest

from capri_runtime.cloud_posture import (
    Baseline,
    CloudPostureError,
    CloudPostureManager,
    CloudResource,
    PostureFinding,
    PostureScore,
    apply_exception,
    evaluate_resource,
)


def _manager() -> CloudPostureManager:
    manager = CloudPostureManager()
    manager.add_baseline(Baseline(
        "bucket",
        required={"public": False, "encrypted": True},
        forbidden={"versioning": "disabled"}))
    return manager


class TestBaseline(unittest.TestCase):

    def test_required_drift(self):
        baseline = Baseline("bucket", required={"encrypted": True})
        resource = CloudResource("b1", "bucket", {"encrypted": False})
        finding: PostureFinding | None = evaluate_resource(resource,
                                                           baseline)
        self.assertIsNotNone(finding)
        self.assertEqual(finding.severity, "medium")
        self.assertEqual(len(finding.drifts), 1)

    def test_forbidden_drift_is_high(self):
        baseline = Baseline("bucket",
                            forbidden={"versioning": "disabled"})
        resource = CloudResource("b1", "bucket",
                                 {"versioning": "disabled"})
        finding = evaluate_resource(resource, baseline)
        self.assertEqual(finding.severity, "high")

    def test_compliant(self):
        baseline = Baseline("bucket", required={"encrypted": True})
        resource = CloudResource("b1", "bucket", {"encrypted": True})
        self.assertIsNone(evaluate_resource(resource, baseline))


class TestManager(unittest.TestCase):

    def test_evaluate_aggregate(self):
        manager = _manager()
        manager.add_resource(CloudResource("b1", "bucket",
                                          {"public": False,
                                           "encrypted": True}))
        manager.add_resource(CloudResource("b2", "bucket",
                                          {"public": True,
                                           "encrypted": True}))
        score: PostureScore = manager.evaluate()
        self.assertEqual(score.compliant, 1)
        self.assertEqual(score.drifted, 1)
        self.assertEqual(score.level, "at-risk")

    def test_all_drifted(self):
        manager = _manager()
        manager.add_resource(CloudResource("b1", "bucket",
                                          {"public": True,
                                           "encrypted": False}))
        score = manager.evaluate()
        self.assertEqual(score.drifted, 1)
        self.assertLess(score.score, 80.0)

    def test_empty_manager(self):
        score = _manager().evaluate()
        self.assertEqual(score.score, 100.0)
        self.assertEqual(score.level, "healthy")

    def test_exception_suppresses(self):
        manager = _manager()
        manager.add_resource(CloudResource("b1", "bucket",
                                          {"public": True,
                                           "encrypted": True}))
        apply_exception(manager, "b1")
        score = manager.evaluate()
        self.assertEqual(score.drifted, 0)
        self.assertEqual(score.compliant, 1)


if __name__ == "__main__":
    unittest.main()
