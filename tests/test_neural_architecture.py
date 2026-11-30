import unittest

from capri_runtime.neural_architecture import (
    ArchitectureSpec, AttentionConfig, LayerConfig,
    NeuralArchitectureError, check_attention, check_layer,
    score_architecture_risk,
)


def _layer(**over):
    base = dict(layer_id="layer-1", dimensions_valid=True, activation_set=True,
                initialization_verified=True, regularization_set=True)
    base.update(over)
    return LayerConfig(**base)


def _attention(**over):
    base = dict(config_id="attn-1", heads_valid=True, head_dim_valid=True,
                masking_configured=True, dropout_set=True)
    base.update(over)
    return AttentionConfig(**base)


def _spec(layer, attention, **over):
    base = dict(spec_id="spec-1", layer=layer, attention=attention,
                depth_bounded=True, param_budget_respected=True)
    base.update(over)
    return ArchitectureSpec(**base)


class TestS228NeuralArchitecture(unittest.TestCase):

    def test_check_layer_pass(self):
        self.assertTrue(check_layer(_layer()).safe)

    def test_check_layer_fail_dimensions(self):
        v = check_layer(_layer(dimensions_valid=False))
        self.assertFalse(v.safe)
        self.assertIn("dimensions-invalid", v.reasons)

    def test_check_layer_fail_activation(self):
        v = check_layer(_layer(activation_set=False))
        self.assertIn("activation-unset", v.reasons)

    def test_check_layer_fail_init(self):
        v = check_layer(_layer(initialization_verified=False))
        self.assertIn("initialization-unverified", v.reasons)

    def test_check_layer_fail_regularization(self):
        v = check_layer(_layer(regularization_set=False))
        self.assertIn("regularization-unset", v.reasons)

    def test_check_attention_pass(self):
        self.assertTrue(check_attention(_attention()).safe)

    def test_check_attention_fail_heads(self):
        v = check_attention(_attention(heads_valid=False))
        self.assertFalse(v.safe)
        self.assertIn("heads-invalid", v.reasons)

    def test_check_attention_fail_head_dim(self):
        v = check_attention(_attention(head_dim_valid=False))
        self.assertIn("head-dim-invalid", v.reasons)

    def test_check_attention_fail_masking(self):
        v = check_attention(_attention(masking_configured=False))
        self.assertIn("masking-unconfigured", v.reasons)

    def test_check_attention_fail_dropout(self):
        v = check_attention(_attention(dropout_set=False))
        self.assertIn("dropout-unset", v.reasons)

    def test_score_low_clean(self):
        risk = score_architecture_risk(_spec(_layer(), _attention()),
                                       check_layer(_layer()),
                                       check_attention(_attention()))
        self.assertEqual(risk.level, "low")
        self.assertEqual(risk.score, 0.0)
        self.assertEqual(risk.factors, [])

    def test_score_instability_critical(self):
        risk = score_architecture_risk(_spec(_layer(), _attention()),
                                       check_layer(_layer()),
                                       check_attention(_attention()),
                                       instability=True)
        self.assertGreater(risk.score, 0.0)
        self.assertIn("training-instability", risk.factors)

    def test_score_layer_reason_weight(self):
        v = check_layer(_layer(regularization_set=False))
        risk = score_architecture_risk(_spec(_layer(regularization_set=False),
                                             _attention()),
                                       v, check_attention(_attention()))
        self.assertIn("regularization-unset", risk.factors)

    def test_score_attention_reason_weight(self):
        v = check_attention(_attention(dropout_set=False))
        risk = score_architecture_risk(_spec(_layer(), _attention(dropout_set=False)),
                                       check_layer(_layer()), v)
        self.assertIn("dropout-unset", risk.factors)

    def test_score_depth_unbounded(self):
        risk = score_architecture_risk(_spec(_layer(), _attention(), depth_bounded=False),
                                       check_layer(_layer()),
                                       check_attention(_attention()))
        self.assertIn("depth-unbounded", risk.factors)

    def test_score_param_budget_exceeded(self):
        risk = score_architecture_risk(_spec(_layer(), _attention(),
                                             param_budget_respected=False),
                                       check_layer(_layer()),
                                       check_attention(_attention()))
        self.assertIn("param-budget-exceeded", risk.factors)

    def test_score_capped(self):
        risk = score_architecture_risk(
            _spec(_layer(dimensions_valid=False, activation_set=False,
                         initialization_verified=False, regularization_set=False),
                  _attention(heads_valid=False, head_dim_valid=False,
                             masking_configured=False, dropout_set=False),
                  depth_bounded=False, param_budget_respected=False),
            check_layer(_layer(dimensions_valid=False, activation_set=False,
                               initialization_verified=False, regularization_set=False)),
            check_attention(_attention(heads_valid=False, head_dim_valid=False,
                                       masking_configured=False, dropout_set=False)))
        self.assertEqual(risk.score, 100.0)

    def test_invalid_layer_id(self):
        with self.assertRaises(NeuralArchitectureError):
            LayerConfig(layer_id="", dimensions_valid=True, activation_set=True,
                        initialization_verified=True, regularization_set=True)


if __name__ == "__main__":
    unittest.main()
