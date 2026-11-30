import unittest

from capri_runtime.multimodal_engineering import (
    FusionRun, MultimodalConfig, MultimodalEngineeringError,
    MultimodalOperation, check_config, check_run, score_multimodal_risk,
)


def _config(**over):
    base = dict(config_id="cfg-1", modalities_enumerated=True,
                encoders_selected=True, fusion_strategy_set=True,
                cross_modal_alignment_set=True)
    base.update(over)
    return MultimodalConfig(**base)


def _run(config, **over):
    base = dict(run_id="run-1", config=config, fusion_verified=True,
                alignment_verified=True, modality_dropout_checked=True)
    base.update(over)
    return FusionRun(**base)


def _op(run, **over):
    base = dict(operation_id="op-1", run=run, alignment_evaluated=True,
                modality_coverage_checked=True)
    base.update(over)
    return MultimodalOperation(**base)


class TestS249Multimodal(unittest.TestCase):

    def test_check_config_pass(self):
        self.assertTrue(check_config(_config()).safe)

    def test_check_config_fail_modalities(self):
        v = check_config(_config(modalities_enumerated=False))
        self.assertFalse(v.safe)
        self.assertIn("modalities-unenumerated", v.reasons)

    def test_check_config_fail_encoders(self):
        v = check_config(_config(encoders_selected=False))
        self.assertIn("encoders-unselected", v.reasons)

    def test_check_config_fail_fusion(self):
        v = check_config(_config(fusion_strategy_set=False))
        self.assertIn("fusion-unset", v.reasons)

    def test_check_config_fail_alignment(self):
        v = check_config(_config(cross_modal_alignment_set=False))
        self.assertIn("alignment-unset", v.reasons)

    def test_check_run_pass(self):
        self.assertTrue(check_run(_run(_config())).safe)

    def test_check_run_fail_fusion(self):
        v = check_run(_run(_config(), fusion_verified=False))
        self.assertFalse(v.safe)
        self.assertIn("fusion-unverified", v.reasons)

    def test_check_run_fail_alignment(self):
        v = check_run(_run(_config(), alignment_verified=False))
        self.assertIn("alignment-unverified", v.reasons)

    def test_check_run_fail_dropout(self):
        v = check_run(_run(_config(), modality_dropout_checked=False))
        self.assertIn("modality-dropout-unchecked", v.reasons)

    def test_score_low_clean(self):
        risk = score_multimodal_risk(_op(_run(_config())),
                                     check_config(_config()), check_run(_run(_config())))
        self.assertEqual(risk.level, "low")
        self.assertEqual(risk.score, 0.0)
        self.assertEqual(risk.factors, [])

    def test_score_misalignment_critical(self):
        risk = score_multimodal_risk(_op(_run(_config())),
                                     check_config(_config()), check_run(_run(_config())),
                                     misalignment=True)
        self.assertGreater(risk.score, 0.0)
        self.assertIn("cross-modal-misalignment", risk.factors)

    def test_score_config_reason_weight(self):
        v = check_config(_config(fusion_strategy_set=False))
        risk = score_multimodal_risk(_op(_run(_config(fusion_strategy_set=False))),
                                     v, check_run(_run(_config())))
        self.assertIn("fusion-unset", risk.factors)

    def test_score_run_reason_weight(self):
        v = check_run(_run(_config(), alignment_verified=False))
        risk = score_multimodal_risk(_op(_run(_config(), alignment_verified=False)),
                                     check_config(_config()), v)
        self.assertIn("alignment-unverified", risk.factors)

    def test_score_alignment_unevaluated(self):
        risk = score_multimodal_risk(_op(_run(_config()), alignment_evaluated=False),
                                     check_config(_config()), check_run(_run(_config())))
        self.assertIn("alignment-unevaluated", risk.factors)

    def test_score_coverage_unchecked(self):
        risk = score_multimodal_risk(_op(_run(_config()), modality_coverage_checked=False),
                                     check_config(_config()), check_run(_run(_config())))
        self.assertIn("coverage-unchecked", risk.factors)

    def test_score_capped(self):
        risk = score_multimodal_risk(
            _op(_run(_config(modalities_enumerated=False, encoders_selected=False,
                             fusion_strategy_set=False,
                             cross_modal_alignment_set=False),
                    fusion_verified=False, alignment_verified=False,
                    modality_dropout_checked=False),
                alignment_evaluated=False, modality_coverage_checked=False),
            check_config(_config(modalities_enumerated=False, encoders_selected=False,
                                 fusion_strategy_set=False,
                                 cross_modal_alignment_set=False)),
            check_run(_run(_config(modalities_enumerated=False, encoders_selected=False,
                                   fusion_strategy_set=False,
                                   cross_modal_alignment_set=False),
                           fusion_verified=False, alignment_verified=False,
                           modality_dropout_checked=False)))
        self.assertEqual(risk.score, 100.0)

    def test_invalid_config_id(self):
        with self.assertRaises(MultimodalEngineeringError):
            MultimodalConfig(config_id="", modalities_enumerated=True,
                             encoders_selected=True, fusion_strategy_set=True,
                             cross_modal_alignment_set=True)


if __name__ == "__main__":
    unittest.main()
