import unittest

from capri_runtime.context_engineering import (
    ContextAssembly, ContextConfig, ContextEngineeringError,
    ContextOperation, check_assembly, check_config, score_context_risk,
)


def _config(**over):
    base = dict(config_id="cfg-1", window_budget_set=True,
                compression_configured=True, retrieval_augmented=True,
                eviction_policy_set=True)
    base.update(over)
    return ContextConfig(**base)


def _assembly(config, **over):
    base = dict(assembly_id="asm-1", config=config, relevance_ranked=True,
                instruction_prioritized=True, truncated_verified=True,
                recency_applied=True)
    base.update(over)
    return ContextAssembly(**base)


def _op(assembly, **over):
    base = dict(operation_id="op-1", assembly=assembly, relevance_verified=True,
                budget_respected=True)
    base.update(over)
    return ContextOperation(**base)


class TestS243Context(unittest.TestCase):

    def test_check_config_pass(self):
        self.assertTrue(check_config(_config()).safe)

    def test_check_config_fail_budget(self):
        v = check_config(_config(window_budget_set=False))
        self.assertFalse(v.safe)
        self.assertIn("window-budget-unset", v.reasons)

    def test_check_config_fail_compression(self):
        v = check_config(_config(compression_configured=False))
        self.assertIn("compression-unconfigured", v.reasons)

    def test_check_config_fail_retrieval(self):
        v = check_config(_config(retrieval_augmented=False))
        self.assertIn("retrieval-unaugmented", v.reasons)

    def test_check_config_fail_eviction(self):
        v = check_config(_config(eviction_policy_set=False))
        self.assertIn("eviction-policy-unset", v.reasons)

    def test_check_assembly_pass(self):
        self.assertTrue(check_assembly(_assembly(_config())).safe)

    def test_check_assembly_fail_ranked(self):
        v = check_assembly(_assembly(_config(), relevance_ranked=False))
        self.assertFalse(v.safe)
        self.assertIn("relevance-unranked", v.reasons)

    def test_check_assembly_fail_prioritized(self):
        v = check_assembly(_assembly(_config(), instruction_prioritized=False))
        self.assertIn("instruction-unprioritized", v.reasons)

    def test_check_assembly_fail_truncation(self):
        v = check_assembly(_assembly(_config(), truncated_verified=False))
        self.assertIn("truncation-unverified", v.reasons)

    def test_check_assembly_fail_recency(self):
        v = check_assembly(_assembly(_config(), recency_applied=False))
        self.assertIn("recency-unapplied", v.reasons)

    def test_score_low_clean(self):
        risk = score_context_risk(_op(_assembly(_config())),
                                  check_config(_config()),
                                  check_assembly(_assembly(_config())))
        self.assertEqual(risk.level, "low")
        self.assertEqual(risk.score, 0.0)
        self.assertEqual(risk.factors, [])

    def test_score_context_loss_critical(self):
        risk = score_context_risk(_op(_assembly(_config())),
                                  check_config(_config()),
                                  check_assembly(_assembly(_config())),
                                  context_loss=True)
        self.assertGreater(risk.score, 0.0)
        self.assertIn("context-loss", risk.factors)

    def test_score_config_reason_weight(self):
        v = check_config(_config(compression_configured=False))
        risk = score_context_risk(_op(_assembly(_config(compression_configured=False))),
                                  v, check_assembly(_assembly(_config())))
        self.assertIn("compression-unconfigured", risk.factors)

    def test_score_assembly_reason_weight(self):
        v = check_assembly(_assembly(_config(), recency_applied=False))
        risk = score_context_risk(_op(_assembly(_config(), recency_applied=False)),
                                  check_config(_config()), v)
        self.assertIn("recency-unapplied", risk.factors)

    def test_score_relevance_unverified(self):
        risk = score_context_risk(_op(_assembly(_config()), relevance_verified=False),
                                  check_config(_config()), check_assembly(_assembly(_config())))
        self.assertIn("relevance-unverified", risk.factors)

    def test_score_budget_exceeded(self):
        risk = score_context_risk(_op(_assembly(_config()), budget_respected=False),
                                  check_config(_config()), check_assembly(_assembly(_config())))
        self.assertIn("budget-exceeded", risk.factors)

    def test_score_capped(self):
        risk = score_context_risk(
            _op(_assembly(_config(window_budget_set=False, compression_configured=False,
                                  retrieval_augmented=False, eviction_policy_set=False),
                          relevance_ranked=False, instruction_prioritized=False,
                          truncated_verified=False, recency_applied=False),
                relevance_verified=False, budget_respected=False),
            check_config(_config(window_budget_set=False, compression_configured=False,
                                 retrieval_augmented=False, eviction_policy_set=False)),
            check_assembly(_assembly(_config(window_budget_set=False,
                                             compression_configured=False,
                                             retrieval_augmented=False,
                                             eviction_policy_set=False),
                                     relevance_ranked=False,
                                     instruction_prioritized=False,
                                     truncated_verified=False,
                                     recency_applied=False)))
        self.assertEqual(risk.score, 100.0)

    def test_invalid_config_id(self):
        with self.assertRaises(ContextEngineeringError):
            ContextConfig(config_id="", window_budget_set=True,
                          compression_configured=True, retrieval_augmented=True,
                          eviction_policy_set=True)


if __name__ == "__main__":
    unittest.main()
