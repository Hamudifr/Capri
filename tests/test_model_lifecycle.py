import unittest

from capri_runtime.model_lifecycle import (
    DeploymentConfig, ModelLifecycle, ModelLifecycleError, ModelRegistry,
    check_deployment, check_registry, score_lifecycle_risk,
)


def _registry(**over):
    base = dict(registry_id="reg-1", model_catalogued=True,
                version_tracked=True, metadata_complete=True,
                lineage_recorded=True)
    base.update(over)
    return ModelRegistry(**base)


def _deployment(**over):
    base = dict(config_id="dep-1", deployment_configured=True,
                routing_configured=True, rollback_configured=True,
                monitoring_configured=True)
    base.update(over)
    return DeploymentConfig(**base)


def _lifecycle(registry, deployment, **over):
    base = dict(lifecycle_id="lc-1", registry=registry, deployment=deployment,
                promotion_gated=True, deprecation_planned=True)
    base.update(over)
    return ModelLifecycle(**base)


class TestS234ModelLifecycle(unittest.TestCase):

    def test_check_registry_pass(self):
        self.assertTrue(check_registry(_registry()).safe)

    def test_check_registry_fail_catalogued(self):
        v = check_registry(_registry(model_catalogued=False))
        self.assertFalse(v.safe)
        self.assertIn("model-uncatalogued", v.reasons)

    def test_check_registry_fail_version(self):
        v = check_registry(_registry(version_tracked=False))
        self.assertIn("version-untracked", v.reasons)

    def test_check_registry_fail_metadata(self):
        v = check_registry(_registry(metadata_complete=False))
        self.assertIn("metadata-incomplete", v.reasons)

    def test_check_registry_fail_lineage(self):
        v = check_registry(_registry(lineage_recorded=False))
        self.assertIn("lineage-unrecorded", v.reasons)

    def test_check_deployment_pass(self):
        self.assertTrue(check_deployment(_deployment()).safe)

    def test_check_deployment_fail_deployment(self):
        v = check_deployment(_deployment(deployment_configured=False))
        self.assertFalse(v.safe)
        self.assertIn("deployment-unconfigured", v.reasons)

    def test_check_deployment_fail_routing(self):
        v = check_deployment(_deployment(routing_configured=False))
        self.assertIn("routing-unconfigured", v.reasons)

    def test_check_deployment_fail_rollback(self):
        v = check_deployment(_deployment(rollback_configured=False))
        self.assertIn("rollback-unconfigured", v.reasons)

    def test_check_deployment_fail_monitoring(self):
        v = check_deployment(_deployment(monitoring_configured=False))
        self.assertIn("monitoring-unconfigured", v.reasons)

    def test_score_low_clean(self):
        risk = score_lifecycle_risk(_lifecycle(_registry(), _deployment()),
                                    check_registry(_registry()),
                                    check_deployment(_deployment()))
        self.assertEqual(risk.level, "low")
        self.assertEqual(risk.score, 0.0)
        self.assertEqual(risk.factors, [])

    def test_score_failed_deployment_critical(self):
        risk = score_lifecycle_risk(_lifecycle(_registry(), _deployment()),
                                    check_registry(_registry()),
                                    check_deployment(_deployment()),
                                    failed_deployment=True)
        self.assertGreater(risk.score, 0.0)
        self.assertIn("failed-deployment", risk.factors)

    def test_score_registry_reason_weight(self):
        v = check_registry(_registry(version_tracked=False))
        risk = score_lifecycle_risk(_lifecycle(_registry(version_tracked=False),
                                               _deployment()),
                                    v, check_deployment(_deployment()))
        self.assertIn("version-untracked", risk.factors)

    def test_score_deployment_reason_weight(self):
        v = check_deployment(_deployment(rollback_configured=False))
        risk = score_lifecycle_risk(_lifecycle(_registry(),
                                               _deployment(rollback_configured=False)),
                                    check_registry(_registry()), v)
        self.assertIn("rollback-unconfigured", risk.factors)

    def test_score_promotion_ungated(self):
        risk = score_lifecycle_risk(_lifecycle(_registry(), _deployment(),
                                               promotion_gated=False),
                                    check_registry(_registry()),
                                    check_deployment(_deployment()))
        self.assertIn("promotion-ungated", risk.factors)

    def test_score_deprecation_unplanned(self):
        risk = score_lifecycle_risk(_lifecycle(_registry(), _deployment(),
                                               deprecation_planned=False),
                                    check_registry(_registry()),
                                    check_deployment(_deployment()))
        self.assertIn("deprecation-unplanned", risk.factors)

    def test_score_capped(self):
        risk = score_lifecycle_risk(
            _lifecycle(_registry(model_catalogued=False, version_tracked=False,
                                 metadata_complete=False, lineage_recorded=False),
                       _deployment(deployment_configured=False,
                                   routing_configured=False,
                                   rollback_configured=False,
                                   monitoring_configured=False),
                       promotion_gated=False, deprecation_planned=False),
            check_registry(_registry(model_catalogued=False, version_tracked=False,
                                     metadata_complete=False,
                                     lineage_recorded=False)),
            check_deployment(_deployment(deployment_configured=False,
                                         routing_configured=False,
                                         rollback_configured=False,
                                         monitoring_configured=False)))
        self.assertEqual(risk.score, 100.0)

    def test_invalid_registry_id(self):
        with self.assertRaises(ModelLifecycleError):
            ModelRegistry(registry_id="", model_catalogued=True,
                          version_tracked=True, metadata_complete=True,
                          lineage_recorded=True)


if __name__ == "__main__":
    unittest.main()
