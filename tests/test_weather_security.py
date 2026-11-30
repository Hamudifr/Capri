"""Tests for S180 weather/meteorological-data security."""

import unittest

from capri_runtime.weather_security import (
    ForecastRecord,
    WeatherError,
    WeatherObservation,
    WeatherOperation,
    check_forecast,
    check_observation,
    score_weather_risk,
)


class TestModel(unittest.TestCase):
    def test_observation(self):
        o = WeatherObservation("o1", True, True, True, True)
        self.assertEqual(o.observation_id, "o1")

    def test_observation_requires_id(self):
        with self.assertRaises(WeatherError):
            WeatherObservation("", True, True, True, True)

    def test_forecast(self):
        f = ForecastRecord("f1", True, True, True, True)
        self.assertEqual(f.forecast_id, "f1")

    def test_operation(self):
        o = WeatherObservation("o1", True, True, True, True)
        f = ForecastRecord("f1", True, True, True, True)
        op = WeatherOperation("op1", o, f, True, True)
        self.assertEqual(op.operation_id, "op1")


class TestObservation(unittest.TestCase):
    def test_safe(self):
        v = check_observation(WeatherObservation("o1", True, True, True,
                                                 True))
        self.assertTrue(v.safe)

    def test_station_unverified(self):
        v = check_observation(WeatherObservation("o1", False, True, True,
                                                 True))
        self.assertIn("station-unverified", v.reasons)

    def test_sensor_uncalibrated(self):
        v = check_observation(WeatherObservation("o1", True, False, True,
                                                 True))
        self.assertIn("sensor-uncalibrated", v.reasons)

    def test_reading_unencrypted(self):
        v = check_observation(WeatherObservation("o1", True, True, False,
                                                 True))
        self.assertIn("reading-unencrypted", v.reasons)

    def test_reading_unauthenticated(self):
        v = check_observation(WeatherObservation("o1", True, True, True,
                                                 False))
        self.assertIn("reading-unauthenticated", v.reasons)


class TestForecast(unittest.TestCase):
    def test_safe(self):
        v = check_forecast(ForecastRecord("f1", True, True, True, True))
        self.assertTrue(v.safe)

    def test_model_unverified(self):
        v = check_forecast(ForecastRecord("f1", False, True, True, True))
        self.assertIn("forecast-model-unverified", v.reasons)

    def test_inputs_unverified(self):
        v = check_forecast(ForecastRecord("f1", True, False, True, True))
        self.assertIn("forecast-inputs-unverified", v.reasons)

    def test_integrity_unchecked(self):
        v = check_forecast(ForecastRecord("f1", True, True, False, True))
        self.assertIn("forecast-integrity-unchecked", v.reasons)

    def test_distribution_unauthenticated(self):
        v = check_forecast(ForecastRecord("f1", True, True, True, False))
        self.assertIn("forecast-distribution-unauthenticated", v.reasons)


class TestRisk(unittest.TestCase):
    def _clean(self):
        o = WeatherObservation("o1", True, True, True, True)
        f = ForecastRecord("f1", True, True, True, True)
        op = WeatherOperation("op1", o, f, True, True)
        return score_weather_risk(op, check_observation(o),
                                  check_forecast(f))

    def test_clean(self):
        r = self._clean()
        self.assertLess(r.score, 20.0)
        self.assertEqual(r.level, "low")

    def test_data_tampering(self):
        o = WeatherObservation("o1", True, True, True, True)
        f = ForecastRecord("f1", True, True, True, True)
        op = WeatherOperation("op1", o, f, True, True)
        r = score_weather_risk(op, check_observation(o), check_forecast(f),
                               True)
        self.assertIn("data-tampering", r.factors)

    def test_bad_observation_forecast(self):
        o = WeatherObservation("o1", False, False, False, False)
        f = ForecastRecord("f1", False, False, False, False)
        op = WeatherOperation("op1", o, f, False, False)
        r = score_weather_risk(op, check_observation(o),
                               check_forecast(f))
        self.assertIn("station-unverified", r.factors)
        self.assertIn("forecast-model-unverified", r.factors)
        self.assertIn("time-synchronization-unverified", r.factors)
        self.assertIn("archive-integrity-unchecked", r.factors)

    def test_critical(self):
        o = WeatherObservation("o1", False, False, False, False)
        f = ForecastRecord("f1", False, False, False, False)
        op = WeatherOperation("op1", o, f, False, False)
        r = score_weather_risk(op, check_observation(o), check_forecast(f),
                               True)
        self.assertGreaterEqual(r.score, 70.0)
        self.assertEqual(r.level, "critical")


if __name__ == "__main__":
    unittest.main()
