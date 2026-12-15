import unittest

from capri_runtime.federated_learning_engineering import (
    FederatedConfig, FederatedLearningEngineeringError, FederatedOperation,
    FederatedRound, check_config, check_round, score_federated_risk,
)


def _config(**over):
    base = dict(config_id="cfg-1", aggregation_configured=True,
                client_selection_set=True, privacy_protection_set=True,
                communication_budget_set=True)
    base.update(over)
    return FederatedConfig(**base)


def _round(config, **over):
    base = dict(round_id="rnd-1", config=config, clients_participated=True,
                updates_aggregated=True, privacy_verified=True)
    base.update(over)
    return FederatedRound(**base)


def _op(round, **over):
    base = dict(operation_id="op-1", round=round, convergence_tracked=True,
                participation_balanced=True)
    base.update(over)
    return FederatedOperation(**base)


class TestS247FederatedLearning(unittest.TestCase):

    def test_check_config_pass(self):
        self.assertTrue(check_config(_config()).safe)

    def test_check_config_fail_aggregation(self):
        v = check_config(_config(aggregation_configured=False))
        self.assertFalse(v.safe)
        self.assertIn("aggregation-unconfigured", v.reasons)

    def test_check_config_fail_selection(self):
        v = check_config(_config(client_selection_set=False))
        self.assertIn("client-selection-unset", v.reasons)

    def test_check_config_fail_privacy(self):
        v = check_config(_config(privacy_protection_set=False))
        self.assertIn("privacy-protection-unset", v.reasons)

    def test_check_config_fail_budget(self):
        v = check_config(_config(communication_budget_set=False))
        self.assertIn("communication-budget-unset", v.reasons)

    def test_check_round_pass(self):
        self.assertTrue(check_round(_round(_config())).safe)

    def test_check_round_fail_participation(self):
        v = check_round(_round(_config(), clients_participated=False))
        self.assertFalse(v.safe)
        self.assertIn("participation-absent", v.reasons)

    def test_check_round_fail_aggregated(self):
        v = check_round(_round(_config(), updates_aggregated=False))
        self.assertIn("updates-unaggregated", v.reasons)

    def test_check_round_fail_privacy(self):
        v = check_round(_round(_config(), privacy_verified=False))
        self.assertIn("privacy-unverified", v.reasons)

    def test_score_low_clean(self):
        risk = score_federated_risk(_op(_round(_config())),
                                    check_config(_config()), check_round(_round(_config())))
        self.assertEqual(risk.level, "low")
        self.assertEqual(risk.score, 0.0)
        self.assertEqual(risk.factors, [])

    def test_score_divergence_critical(self):
        risk = score_federated_risk(_op(_round(_config())),
                                    check_config(_config()), check_round(_round(_config())),
                                    divergence=True)
        self.assertGreater(risk.score, 0.0)
        self.assertIn("model-divergence", risk.factors)

    def test_score_config_reason_weight(self):
        v = check_config(_config(privacy_protection_set=False))
        risk = score_federated_risk(_op(_round(_config(privacy_protection_set=False))),
                                    v, check_round(_round(_config())))
        self.assertIn("privacy-protection-unset", risk.factors)

    def test_score_round_reason_weight(self):
        v = check_round(_round(_config(), privacy_verified=False))
        risk = score_federated_risk(_op(_round(_config(), privacy_verified=False)),
                                    check_config(_config()), v)
        self.assertIn("privacy-unverified", risk.factors)

    def test_score_convergence_untracked(self):
        risk = score_federated_risk(_op(_round(_config()), convergence_tracked=False),
                                    check_config(_config()), check_round(_round(_config())))
        self.assertIn("convergence-untracked", risk.factors)

    def test_score_participation_unbalanced(self):
        risk = score_federated_risk(_op(_round(_config()), participation_balanced=False),
                                    check_config(_config()), check_round(_round(_config())))
        self.assertIn("participation-unbalanced", risk.factors)

    def test_score_capped(self):
        risk = score_federated_risk(
            _op(_round(_config(aggregation_configured=False, client_selection_set=False,
                               privacy_protection_set=False,
                               communication_budget_set=False),
                       clients_participated=False, updates_aggregated=False,
                       privacy_verified=False),
                convergence_tracked=False, participation_balanced=False),
            check_config(_config(aggregation_configured=False,
                                 client_selection_set=False,
                                 privacy_protection_set=False,
                                 communication_budget_set=False)),
            check_round(_round(_config(aggregation_configured=False,
                                       client_selection_set=False,
                                       privacy_protection_set=False,
                                       communication_budget_set=False),
                               clients_participated=False, updates_aggregated=False,
                               privacy_verified=False)))
        self.assertEqual(risk.score, 100.0)

    def test_invalid_config_id(self):
        with self.assertRaises(FederatedLearningEngineeringError):
            FederatedConfig(config_id="", aggregation_configured=True,
                            client_selection_set=True, privacy_protection_set=True,
                            communication_budget_set=True)


if __name__ == "__main__":
    unittest.main()
