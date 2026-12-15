"""Tests for capri_runtime.conformal_calibration - risk-controlled trust.

Covers the conformal procedure: calibration, the trust/abstain decision, the
coverage guarantee, and input validation.
"""
from __future__ import annotations

import unittest

from capri_runtime.conformal_calibration import (
    ABSTAIN,
    TRUST,
    CalibrationPoint,
    CalibrationReport,
    ConformalCalibrator,
    ConformalCalibrationError,
)


def _point(confidence, correct):
    return CalibrationPoint(confidence=confidence, correct=correct)


class ConformalCalibratorCalibrationTests(unittest.TestCase):

    def test_calibrate_produces_threshold(self) -> None:
        points = [
            _point(0.9, True), _point(0.8, True), _point(0.7, True),
            _point(0.2, False), _point(0.1, False),
        ]
        cal = ConformalCalibrator(risk_level=0.10)
        report = cal.calibrate(points)
        self.assertIsNotNone(cal.threshold)
        self.assertEqual(report.sample_size, 5)
        self.assertEqual(report.coverage, 0.9)
        self.assertEqual(report.risk_level, 0.10)

    def test_uncalibrated_query_raises(self) -> None:
        cal = ConformalCalibrator(risk_level=0.10)
        with self.assertRaises(ConformalCalibrationError):
            cal.trust(0.9)

    def test_empty_calibration_rejected(self) -> None:
        cal = ConformalCalibrator(risk_level=0.10)
        with self.assertRaises(ConformalCalibrationError):
            cal.calibrate([])

    def test_invalid_calibration_points_rejected(self) -> None:
        cal = ConformalCalibrator(risk_level=0.10)
        with self.assertRaises(ConformalCalibrationError):
            cal.calibrate([(0.9, True)])  # not CalibrationPoint

    def test_invalid_risk_level_rejected(self) -> None:
        with self.assertRaises(ConformalCalibrationError):
            ConformalCalibrator(risk_level=0.0)
        with self.assertRaises(ConformalCalibrationError):
            ConformalCalibrator(risk_level=1.0)


class ConformalCalibratorTrustTests(unittest.TestCase):

    def test_overconfident_scores_abstain(self) -> None:
        # Confidence 0.9 but only 70% correct: the calibrator must abstain on
        # 0.9 (it is not trustworthy at the calibrated level).
        points = [_point(0.9, True)] * 70 + [_point(0.9, False)] * 30
        cal = ConformalCalibrator(risk_level=0.10)
        cal.calibrate(points)
        self.assertEqual(cal.trust(0.9), ABSTAIN)

    def test_well_calibrated_high_confidence_trusted(self) -> None:
        # Confidence 0.9 on correct claims, low confidence on wrong claims.
        points = [_point(0.9, True)] * 90 + [_point(0.1, False)] * 10
        cal = ConformalCalibrator(risk_level=0.10)
        cal.calibrate(points)
        self.assertEqual(cal.trust(0.9), TRUST)

    def test_low_confidence_abstains(self) -> None:
        points = [_point(0.9, True)] * 90 + [_point(0.1, False)] * 10
        cal = ConformalCalibrator(risk_level=0.10)
        cal.calibrate(points)
        self.assertEqual(cal.trust(0.1), ABSTAIN)

    def test_is_trusted_boolean(self) -> None:
        points = [_point(0.9, True)] * 90 + [_point(0.1, False)] * 10
        cal = ConformalCalibrator(risk_level=0.10)
        cal.calibrate(points)
        self.assertTrue(cal.is_trusted(0.95))
        self.assertFalse(cal.is_trusted(0.05))

    def test_invalid_confidence_rejected(self) -> None:
        points = [_point(0.9, True)] * 10
        cal = ConformalCalibrator(risk_level=0.10)
        cal.calibrate(points)
        with self.assertRaises(ConformalCalibrationError):
            cal.trust(1.5)
        with self.assertRaises(ConformalCalibrationError):
            cal.trust(-0.1)


class ConformalCoverageGuaranteeTests(unittest.TestCase):

    def test_coverage_guarantee_holds_on_synthetic_set(self) -> None:
        # Build a calibration + test set where confidence correlates with
        # correctness. The empirical coverage P(true label in prediction set)
        # must be >= 1 - alpha.
        alpha = 0.10
        calib_pts = []
        for i in range(300):
            correct = (i % 4) != 0  # 75% correct
            c = 0.9 if correct else 0.2
            calib_pts.append(_point(c, correct))
        cal = ConformalCalibrator(risk_level=alpha)
        cal.calibrate(calib_pts)

        # Test set: deterministic, exchangeable with the calibration set.
        covered = 0
        total = 400
        for i in range(total):
            correct = (i % 4) != 0
            c = 0.9 if correct else 0.2
            q = cal.threshold
            cover_correct = (1.0 - c) <= q
            cover_wrong = (1.0 + c) <= q
            label_covered = (correct and cover_correct) or ((not correct) and cover_wrong)
            if label_covered:
                covered += 1
        coverage = covered / total
        self.assertGreaterEqual(coverage, 1.0 - alpha - 1e-9)

    def test_all_correct_calibration(self) -> None:
        # If every calibration point is correct, the threshold is low and
        # high confidence is trusted.
        points = [_point(0.9, True)] * 20
        cal = ConformalCalibrator(risk_level=0.10)
        cal.calibrate(points)
        self.assertEqual(cal.trust(0.99), TRUST)

    def test_all_wrong_calibration(self) -> None:
        # If every calibration point is wrong, the calibrator abstains broadly.
        points = [_point(0.9, False)] * 20
        cal = ConformalCalibrator(risk_level=0.10)
        cal.calibrate(points)
        self.assertEqual(cal.trust(0.9), ABSTAIN)


class CalibrationPointValidationTests(unittest.TestCase):

    def test_invalid_confidence_rejected(self) -> None:
        with self.assertRaises(ConformalCalibrationError):
            _point(1.5, True)
        with self.assertRaises(ConformalCalibrationError):
            _point(-0.1, True)

    def test_invalid_correct_rejected(self) -> None:
        with self.assertRaises(ConformalCalibrationError):
            CalibrationPoint(confidence=0.9, correct="yes")

    def test_nonconformity_score(self) -> None:
        self.assertAlmostEqual(_point(0.9, True).nonconformity, 0.1)
        self.assertAlmostEqual(_point(0.9, False).nonconformity, 1.9)


class CalibrationReportValidationTests(unittest.TestCase):

    def test_invalid_report_rejected(self) -> None:
        with self.assertRaises(ConformalCalibrationError):
            CalibrationReport(
                risk_level=0.1, threshold=1.0, coverage=0.9,
                sample_size=0, empirical_false_trust_rate=0.0,
            )


if __name__ == "__main__":
    unittest.main()
