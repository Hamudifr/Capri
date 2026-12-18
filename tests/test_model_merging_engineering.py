import unittest

from capri_runtime.model_merging_engineering import (
    MergeConfig, MergeOperation, MergeRun,
    ModelMergingEngineeringError, check_config, check_run, score_merge_risk,
)


def _config(**over):
    base = dict(config_id="cfg-1", members_selected=True,
                merge_strategy_set=True, member_compatibility_checked=True,
                post_merge_finetune_configured=True)
    base.update(over)
    return MergeConfig(**base)


def _run(config, **over):
    base = dict(run_id="run-1", config=config, merge_executed=True,
                merged_model_verified=True, member_contribution_checked=True)
    base.update(over)
    return MergeRun(**base)


def _op(run, **over):
    base = dict(operation_id="op-1", run=run, performance_verified=True,
                degradation_checked=True)
    base.update(over)
    return MergeOperation(**base)


class TestS261ModelMerging(unittest.TestCase):

    def test_check_config_pass(self):
        self.assertTrue(check_config(_config()).safe)

    def test_check_config_fail_members(self):
        v = check_config(_config(members_selected=False))
        self.assertFalse(v.safe)
        self.assertIn("members-unselected", v.reasons)

    def test_check_config_fail_strategy(self):
        v = check_config(_config(merge_strategy_set=False))
        self.assertIn("strategy-unset", v.reasons)

    def test_check_config_fail_compatibility(self):
        v = check_config(_config(member_compatibility_checked=False))
        self.assertIn("compatibility-unchecked", v.reasons)

    def test_check_config_fail_finetune(self):
        v = check_config(_config(post_merge_finetune_configured=False))
        self.assertIn("finetune-unconfigured", v.reasons)

    def test_check_run_pass(self):
        self.assertTrue(check_run(_run(_config())).safe)

    def test_check_run_fail_executed(self):
        v = check_run(_run(_config(), merge_executed=False))
        self.assertFalse(v.safe)
        self.assertIn("merge-unexecuted", v.reasons)

    def test_check_run_fail_verified(self):
        v = check_run(_run(_config(), merged_model_verified=False))
        self.assertIn("merged-unverified", v.reasons)

    def test_check_run_fail_contribution(self):
        v = check_run(_run(_config(), member_contribution_checked=False))
        self.assertIn("contribution-unchecked", v.reasons)

    def test_score_low_clean(self):
        risk = score_merge_risk(_op(_run(_config())),
                                check_config(_config()), check_run(_run(_config())))
        self.assertEqual(risk.level, "low")
        self.assertEqual(risk.score, 0.0)
        self.assertEqual(risk.factors, [])

    def test_score_failure_critical(self):
        risk = score_merge_risk(_op(_run(_config())),
                                check_config(_config()), check_run(_run(_config())),
                                merge_failure=True)
        self.assertGreater(risk.score, 0.0)
        self.assertIn("merge-failure", risk.factors)

    def test_score_config_reason_weight(self):
        v = check_config(_config(merge_strategy_set=False))
        risk = score_merge_risk(_op(_run(_config(merge_strategy_set=False))),
                                v, check_run(_run(_config())))
        self.assertIn("strategy-unset", risk.factors)

    def test_score_run_reason_weight(self):
        v = check_run(_run(_config(), member_contribution_checked=False))
        risk = score_merge_risk(_op(_run(_config(), member_contribution_checked=False)),
                                check_config(_config()), v)
        self.assertIn("contribution-unchecked", risk.factors)

    def test_score_performance_unverified(self):
        risk = score_merge_risk(_op(_run(_config()), performance_verified=False),
                                check_config(_config()), check_run(_run(_config())))
        self.assertIn("performance-unverified", risk.factors)

    def test_score_degradation_unchecked(self):
        risk = score_merge_risk(_op(_run(_config()), degradation_checked=False),
                                check_config(_config()), check_run(_run(_config())))
        self.assertIn("degradation-unchecked", risk.factors)

    def test_score_capped(self):
        risk = score_merge_risk(
            _op(_run(_config(members_selected=False, merge_strategy_set=False,
                             member_compatibility_checked=False,
                             post_merge_finetune_configured=False),
                    merge_executed=False, merged_model_verified=False,
                    member_contribution_checked=False),
                performance_verified=False, degradation_checked=False),
            check_config(_config(members_selected=False, merge_strategy_set=False,
                                 member_compatibility_checked=False,
                                 post_merge_finetune_configured=False)),
            check_run(_run(_config(members_selected=False, merge_strategy_set=False,
                                   member_compatibility_checked=False,
                                   post_merge_finetune_configured=False),
                           merge_executed=False, merged_model_verified=False,
                           member_contribution_checked=False)))
        self.assertEqual(risk.score, 100.0)

    def test_invalid_config_id(self):
        with self.assertRaises(ModelMergingEngineeringError):
            MergeConfig(config_id="", members_selected=True, merge_strategy_set=True,
                        member_compatibility_checked=True,
                        post_merge_finetune_configured=True)


if __name__ == "__main__":
    unittest.main()
