import unittest

from capri_runtime.diffusion_engineering import (
    DiffusionConfig, DiffusionOperation, DiffusionRun,
    DiffusionEngineeringError, check_config, check_run, score_diffusion_risk,
)


def _config(**over):
    base = dict(config_id="cfg-1", noise_schedule_set=True,
                denoising_steps_configured=True, sampling_strategy_set=True,
                guidance_configured=True)
    base.update(over)
    return DiffusionConfig(**base)


def _run(config, **over):
    base = dict(run_id="run-1", config=config, denoising_executed=True,
                sampling_verified=True, generation_checked=True)
    base.update(over)
    return DiffusionRun(**base)


def _op(run, **over):
    base = dict(operation_id="op-1", run=run, guidance_verified=True,
                quality_evaluated=True)
    base.update(over)
    return DiffusionOperation(**base)


class TestS253Diffusion(unittest.TestCase):

    def test_check_config_pass(self):
        self.assertTrue(check_config(_config()).safe)

    def test_check_config_fail_noise(self):
        v = check_config(_config(noise_schedule_set=False))
        self.assertFalse(v.safe)
        self.assertIn("noise-schedule-unset", v.reasons)

    def test_check_config_fail_steps(self):
        v = check_config(_config(denoising_steps_configured=False))
        self.assertIn("steps-unconfigured", v.reasons)

    def test_check_config_fail_sampling(self):
        v = check_config(_config(sampling_strategy_set=False))
        self.assertIn("sampling-unset", v.reasons)

    def test_check_config_fail_guidance(self):
        v = check_config(_config(guidance_configured=False))
        self.assertIn("guidance-unconfigured", v.reasons)

    def test_check_run_pass(self):
        self.assertTrue(check_run(_run(_config())).safe)

    def test_check_run_fail_denoising(self):
        v = check_run(_run(_config(), denoising_executed=False))
        self.assertFalse(v.safe)
        self.assertIn("denoising-unexecuted", v.reasons)

    def test_check_run_fail_sampling(self):
        v = check_run(_run(_config(), sampling_verified=False))
        self.assertIn("sampling-unverified", v.reasons)

    def test_check_run_fail_generation(self):
        v = check_run(_run(_config(), generation_checked=False))
        self.assertIn("generation-unchecked", v.reasons)

    def test_score_low_clean(self):
        risk = score_diffusion_risk(_op(_run(_config())),
                                    check_config(_config()), check_run(_run(_config())))
        self.assertEqual(risk.level, "low")
        self.assertEqual(risk.score, 0.0)
        self.assertEqual(risk.factors, [])

    def test_score_failure_critical(self):
        risk = score_diffusion_risk(_op(_run(_config())),
                                    check_config(_config()), check_run(_run(_config())),
                                    generation_failure=True)
        self.assertGreater(risk.score, 0.0)
        self.assertIn("generation-failure", risk.factors)

    def test_score_config_reason_weight(self):
        v = check_config(_config(guidance_configured=False))
        risk = score_diffusion_risk(_op(_run(_config(guidance_configured=False))),
                                    v, check_run(_run(_config())))
        self.assertIn("guidance-unconfigured", risk.factors)

    def test_score_run_reason_weight(self):
        v = check_run(_run(_config(), generation_checked=False))
        risk = score_diffusion_risk(_op(_run(_config(), generation_checked=False)),
                                    check_config(_config()), v)
        self.assertIn("generation-unchecked", risk.factors)

    def test_score_guidance_unverified(self):
        risk = score_diffusion_risk(_op(_run(_config()), guidance_verified=False),
                                    check_config(_config()), check_run(_run(_config())))
        self.assertIn("guidance-unverified", risk.factors)

    def test_score_quality_unevaluated(self):
        risk = score_diffusion_risk(_op(_run(_config()), quality_evaluated=False),
                                    check_config(_config()), check_run(_run(_config())))
        self.assertIn("quality-unevaluated", risk.factors)

    def test_score_capped(self):
        risk = score_diffusion_risk(
            _op(_run(_config(noise_schedule_set=False, denoising_steps_configured=False,
                             sampling_strategy_set=False, guidance_configured=False),
                    denoising_executed=False, sampling_verified=False,
                    generation_checked=False),
                guidance_verified=False, quality_evaluated=False),
            check_config(_config(noise_schedule_set=False, denoising_steps_configured=False,
                                 sampling_strategy_set=False, guidance_configured=False)),
            check_run(_run(_config(noise_schedule_set=False, denoising_steps_configured=False,
                                   sampling_strategy_set=False, guidance_configured=False),
                           denoising_executed=False, sampling_verified=False,
                           generation_checked=False)))
        self.assertEqual(risk.score, 100.0)

    def test_invalid_config_id(self):
        with self.assertRaises(DiffusionEngineeringError):
            DiffusionConfig(config_id="", noise_schedule_set=True,
                            denoising_steps_configured=True, sampling_strategy_set=True,
                            guidance_configured=True)


if __name__ == "__main__":
    unittest.main()
