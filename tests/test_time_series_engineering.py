import unittest

from capri_runtime.time_series_engineering import (
    TimeSeriesConfig, TimeSeriesOperation, TimeSeriesRun,
    TimeSeriesEngineeringError, check_config, check_run,
    score_time_series_risk,
)


def _config(**over):
    base = dict(config_id="cfg-1", seasonality_detected=True,
                feature_engineering_configured=True, model_selected=True,
                validation_configured=True)
    base.update(over)
    return TimeSeriesConfig(**base)


def _run(config, **over):
    base = dict(run_id="run-1", config=config, forecast_verified=True,
                backtest_performed=True, drift_checked=True)
    base.update(over)
    return TimeSeriesRun(**base)


def _op(run, **over):
    base = dict(operation_id="op-1", run=run, horizon_validated=True,
                uncertainty_evaluated=True)
    base.update(over)
    return TimeSeriesOperation(**base)


class TestS255TimeSeries(unittest.TestCase):

    def test_check_config_pass(self):
        self.assertTrue(check_config(_config()).safe)

    def test_check_config_fail_seasonality(self):
        v = check_config(_config(seasonality_detected=False))
        self.assertFalse(v.safe)
        self.assertIn("seasonality-undetected", v.reasons)

    def test_check_config_fail_features(self):
        v = check_config(_config(feature_engineering_configured=False))
        self.assertIn("features-unconfigured", v.reasons)

    def test_check_config_fail_model(self):
        v = check_config(_config(model_selected=False))
        self.assertIn("model-unselected", v.reasons)

    def test_check_config_fail_validation(self):
        v = check_config(_config(validation_configured=False))
        self.assertIn("validation-unconfigured", v.reasons)

    def test_check_run_pass(self):
        self.assertTrue(check_run(_run(_config())).safe)

    def test_check_run_fail_forecast(self):
        v = check_run(_run(_config(), forecast_verified=False))
        self.assertFalse(v.safe)
        self.assertIn("forecast-unverified", v.reasons)

    def test_check_run_fail_backtest(self):
        v = check_run(_run(_config(), backtest_performed=False))
        self.assertIn("backtest-not-performed", v.reasons)

    def test_check_run_fail_drift(self):
        v = check_run(_run(_config(), drift_checked=False))
        self.assertIn("drift-unchecked", v.reasons)

    def test_score_low_clean(self):
        risk = score_time_series_risk(_op(_run(_config())),
                                      check_config(_config()), check_run(_run(_config())))
        self.assertEqual(risk.level, "low")
        self.assertEqual(risk.score, 0.0)
        self.assertEqual(risk.factors, [])

    def test_score_failure_critical(self):
        risk = score_time_series_risk(_op(_run(_config())),
                                      check_config(_config()), check_run(_run(_config())),
                                      forecast_failure=True)
        self.assertGreater(risk.score, 0.0)
        self.assertIn("forecast-failure", risk.factors)

    def test_score_config_reason_weight(self):
        v = check_config(_config(validation_configured=False))
        risk = score_time_series_risk(_op(_run(_config(validation_configured=False))),
                                      v, check_run(_run(_config())))
        self.assertIn("validation-unconfigured", risk.factors)

    def test_score_run_reason_weight(self):
        v = check_run(_run(_config(), drift_checked=False))
        risk = score_time_series_risk(_op(_run(_config(), drift_checked=False)),
                                      check_config(_config()), v)
        self.assertIn("drift-unchecked", risk.factors)

    def test_score_horizon_unvalidated(self):
        risk = score_time_series_risk(_op(_run(_config()), horizon_validated=False),
                                      check_config(_config()), check_run(_run(_config())))
        self.assertIn("horizon-unvalidated", risk.factors)

    def test_score_uncertainty_unevaluated(self):
        risk = score_time_series_risk(_op(_run(_config()), uncertainty_evaluated=False),
                                      check_config(_config()), check_run(_run(_config())))
        self.assertIn("uncertainty-unevaluated", risk.factors)

    def test_score_capped(self):
        risk = score_time_series_risk(
            _op(_run(_config(seasonality_detected=False,
                             feature_engineering_configured=False, model_selected=False,
                             validation_configured=False),
                    forecast_verified=False, backtest_performed=False, drift_checked=False),
                horizon_validated=False, uncertainty_evaluated=False),
            check_config(_config(seasonality_detected=False,
                                 feature_engineering_configured=False, model_selected=False,
                                 validation_configured=False)),
            check_run(_run(_config(seasonality_detected=False,
                                   feature_engineering_configured=False, model_selected=False,
                                   validation_configured=False),
                           forecast_verified=False, backtest_performed=False,
                           drift_checked=False)))
        self.assertEqual(risk.score, 100.0)

    def test_invalid_config_id(self):
        with self.assertRaises(TimeSeriesEngineeringError):
            TimeSeriesConfig(config_id="", seasonality_detected=True,
                             feature_engineering_configured=True, model_selected=True,
                             validation_configured=True)


if __name__ == "__main__":
    unittest.main()
