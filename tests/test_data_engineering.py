import unittest

from capri_runtime.data_engineering import (
    DataEngineeringError, DataPipeline, DatasetQuality, LabelingConfig,
    check_dataset, check_labeling, score_data_engineering_risk,
)


def _dataset(**over):
    base = dict(dataset_id="ds-1", coverage_verified=True,
                balance_verified=True, integrity_verified=True,
                drift_checked=True)
    base.update(over)
    return DatasetQuality(**base)


def _labeling(**over):
    base = dict(config_id="lab-1", schema_defined=True,
                inter_annotator_verified=True, label_distribution_checked=True,
                label_budget_set=True)
    base.update(over)
    return LabelingConfig(**base)


def _pipeline(dataset, labeling, **over):
    base = dict(pipeline_id="pipe-1", dataset=dataset, labeling=labeling,
                validation_configured=True, drift_monitoring_active=True)
    base.update(over)
    return DataPipeline(**base)


class TestS233DataEngineering(unittest.TestCase):

    def test_check_dataset_pass(self):
        self.assertTrue(check_dataset(_dataset()).safe)

    def test_check_dataset_fail_coverage(self):
        v = check_dataset(_dataset(coverage_verified=False))
        self.assertFalse(v.safe)
        self.assertIn("coverage-unverified", v.reasons)

    def test_check_dataset_fail_balance(self):
        v = check_dataset(_dataset(balance_verified=False))
        self.assertIn("balance-unverified", v.reasons)

    def test_check_dataset_fail_integrity(self):
        v = check_dataset(_dataset(integrity_verified=False))
        self.assertIn("integrity-unverified", v.reasons)

    def test_check_dataset_fail_drift(self):
        v = check_dataset(_dataset(drift_checked=False))
        self.assertIn("drift-unchecked", v.reasons)

    def test_check_labeling_pass(self):
        self.assertTrue(check_labeling(_labeling()).safe)

    def test_check_labeling_fail_schema(self):
        v = check_labeling(_labeling(schema_defined=False))
        self.assertFalse(v.safe)
        self.assertIn("label-schema-undefined", v.reasons)

    def test_check_labeling_fail_annotation(self):
        v = check_labeling(_labeling(inter_annotator_verified=False))
        self.assertIn("annotation-unverified", v.reasons)

    def test_check_labeling_fail_distribution(self):
        v = check_labeling(_labeling(label_distribution_checked=False))
        self.assertIn("label-distribution-unchecked", v.reasons)

    def test_check_labeling_fail_budget(self):
        v = check_labeling(_labeling(label_budget_set=False))
        self.assertIn("label-budget-unset", v.reasons)

    def test_score_low_clean(self):
        risk = score_data_engineering_risk(
            _pipeline(_dataset(), _labeling()),
            check_dataset(_dataset()), check_labeling(_labeling()))
        self.assertEqual(risk.level, "low")
        self.assertEqual(risk.score, 0.0)
        self.assertEqual(risk.factors, [])

    def test_score_corruption_critical(self):
        risk = score_data_engineering_risk(
            _pipeline(_dataset(), _labeling()),
            check_dataset(_dataset()), check_labeling(_labeling()),
            data_corruption=True)
        self.assertGreater(risk.score, 0.0)
        self.assertIn("data-corruption", risk.factors)

    def test_score_dataset_reason_weight(self):
        v = check_dataset(_dataset(balance_verified=False))
        risk = score_data_engineering_risk(
            _pipeline(_dataset(balance_verified=False), _labeling()),
            v, check_labeling(_labeling()))
        self.assertIn("balance-unverified", risk.factors)

    def test_score_labeling_reason_weight(self):
        v = check_labeling(_labeling(schema_defined=False))
        risk = score_data_engineering_risk(
            _pipeline(_dataset(), _labeling(schema_defined=False)),
            check_dataset(_dataset()), v)
        self.assertIn("label-schema-undefined", risk.factors)

    def test_score_validation_unconfigured(self):
        risk = score_data_engineering_risk(
            _pipeline(_dataset(), _labeling(), validation_configured=False),
            check_dataset(_dataset()), check_labeling(_labeling()))
        self.assertIn("validation-unconfigured", risk.factors)

    def test_score_drift_monitoring_inactive(self):
        risk = score_data_engineering_risk(
            _pipeline(_dataset(), _labeling(), drift_monitoring_active=False),
            check_dataset(_dataset()), check_labeling(_labeling()))
        self.assertIn("drift-monitoring-inactive", risk.factors)

    def test_score_capped(self):
        risk = score_data_engineering_risk(
            _pipeline(_dataset(coverage_verified=False, balance_verified=False,
                               integrity_verified=False, drift_checked=False),
                      _labeling(schema_defined=False, inter_annotator_verified=False,
                                label_distribution_checked=False,
                                label_budget_set=False),
                      validation_configured=False, drift_monitoring_active=False),
            check_dataset(_dataset(coverage_verified=False, balance_verified=False,
                                   integrity_verified=False, drift_checked=False)),
            check_labeling(_labeling(schema_defined=False,
                                     inter_annotator_verified=False,
                                     label_distribution_checked=False,
                                     label_budget_set=False)))
        self.assertEqual(risk.score, 100.0)

    def test_invalid_dataset_id(self):
        with self.assertRaises(DataEngineeringError):
            DatasetQuality(dataset_id="", coverage_verified=True,
                           balance_verified=True, integrity_verified=True,
                           drift_checked=True)


if __name__ == "__main__":
    unittest.main()
