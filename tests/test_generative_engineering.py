import unittest

from capri_runtime.generative_engineering import (
    GenerativeConfig, GenerativeEngineeringError, GenerationOperation,
    check_config, check_operation, score_generative_risk,
)


def _config(**over):
    base = dict(config_id="cfg-1", architecture_selected=True,
                sampling_configured=True, density_estimated=True,
                latent_structure_set=True)
    base.update(over)
    return GenerativeConfig(**base)


def _op(config, **over):
    base = dict(operation_id="op-1", config=config, sample_quality_verified=True,
                diversity_verified=True, mode_coverage_checked=True)
    base.update(over)
    return GenerationOperation(**base)


class TestS240Generative(unittest.TestCase):

    def test_check_config_pass(self):
        self.assertTrue(check_config(_config()).safe)

    def test_check_config_fail_architecture(self):
        v = check_config(_config(architecture_selected=False))
        self.assertFalse(v.safe)
        self.assertIn("architecture-unselected", v.reasons)

    def test_check_config_fail_sampling(self):
        v = check_config(_config(sampling_configured=False))
        self.assertIn("sampling-unconfigured", v.reasons)

    def test_check_config_fail_density(self):
        v = check_config(_config(density_estimated=False))
        self.assertIn("density-unestimated", v.reasons)

    def test_check_config_fail_latent(self):
        v = check_config(_config(latent_structure_set=False))
        self.assertIn("latent-structure-unset", v.reasons)

    def test_check_operation_pass(self):
        self.assertTrue(check_operation(_op(_config())).safe)

    def test_check_operation_fail_quality(self):
        v = check_operation(_op(_config(), sample_quality_verified=False))
        self.assertFalse(v.safe)
        self.assertIn("sample-quality-unverified", v.reasons)

    def test_check_operation_fail_diversity(self):
        v = check_operation(_op(_config(), diversity_verified=False))
        self.assertIn("diversity-unverified", v.reasons)

    def test_check_operation_fail_mode(self):
        v = check_operation(_op(_config(), mode_coverage_checked=False))
        self.assertIn("mode-coverage-unchecked", v.reasons)

    def test_score_low_clean(self):
        risk = score_generative_risk(_op(_config()),
                                     check_config(_config()), check_operation(_op(_config())))
        self.assertEqual(risk.level, "low")
        self.assertEqual(risk.score, 0.0)
        self.assertEqual(risk.factors, [])

    def test_score_degeneracy_critical(self):
        risk = score_generative_risk(_op(_config()),
                                     check_config(_config()), check_operation(_op(_config())),
                                     degeneracy=True)
        self.assertGreater(risk.score, 0.0)
        self.assertIn("generation-degeneracy", risk.factors)

    def test_score_config_reason_weight(self):
        v = check_config(_config(density_estimated=False))
        risk = score_generative_risk(_op(_config(density_estimated=False)),
                                     v, check_operation(_op(_config())))
        self.assertIn("density-unestimated", risk.factors)

    def test_score_operation_reason_weight(self):
        v = check_operation(_op(_config(), mode_coverage_checked=False))
        risk = score_generative_risk(_op(_config(), mode_coverage_checked=False),
                                     check_config(_config()), v)
        self.assertIn("mode-coverage-unchecked", risk.factors)

    def test_score_quality_unverified(self):
        risk = score_generative_risk(_op(_config(), sample_quality_verified=False),
                                     check_config(_config()), check_operation(_op(_config())))
        self.assertIn("quality-unverified", risk.factors)

    def test_score_diversity_unverified(self):
        risk = score_generative_risk(_op(_config(), diversity_verified=False),
                                     check_config(_config()), check_operation(_op(_config())))
        self.assertIn("diversity-unverified", risk.factors)

    def test_score_capped(self):
        risk = score_generative_risk(
            _op(_config(architecture_selected=False, sampling_configured=False,
                        density_estimated=False, latent_structure_set=False),
                sample_quality_verified=False, diversity_verified=False,
                mode_coverage_checked=False),
            check_config(_config(architecture_selected=False, sampling_configured=False,
                                 density_estimated=False, latent_structure_set=False)),
            check_operation(_op(_config(architecture_selected=False,
                                        sampling_configured=False,
                                        density_estimated=False,
                                        latent_structure_set=False),
                                sample_quality_verified=False, diversity_verified=False,
                                mode_coverage_checked=False)))
        self.assertEqual(risk.score, 100.0)

    def test_invalid_config_id(self):
        with self.assertRaises(GenerativeEngineeringError):
            GenerativeConfig(config_id="", architecture_selected=True,
                             sampling_configured=True, density_estimated=True,
                             latent_structure_set=True)


if __name__ == "__main__":
    unittest.main()
