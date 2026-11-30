"""Tests for S145 microarchitectural side-channel security."""

import unittest

from capri_runtime.side_channel_security import (
    AttackSurface,
    DetectionSignal,
    MitigationPosture,
    SideChannelError,
    SideChannelVector,
    assess_exposure,
    detect_side_channel,
    evaluate_mitigations,
    score_side_channel_risk,
)


class TestVector(unittest.TestCase):
    def test_valid_vectors(self):
        for v in ("cache-timing", "speculative", "branch-predictor",
                  "power", "em"):
            vec = SideChannelVector(vector=v)
            self.assertEqual(vec.vector, v)

    def test_invalid_vector(self):
        with self.assertRaises(SideChannelError):
            SideChannelVector(vector="dns-tunnel")

    def test_severity_out_of_range(self):
        with self.assertRaises(SideChannelError):
            SideChannelVector(severity=2.0)


class TestMitigations(unittest.TestCase):
    def test_speculative_protected(self):
        vec = SideChannelVector(vector="speculative")
        posture = MitigationPosture(microcode_updated=True,
                                    retpoline_enabled=True)
        v = evaluate_mitigations(vec, posture)
        self.assertTrue(v.protected)

    def test_speculative_unprotected(self):
        vec = SideChannelVector(vector="speculative")
        posture = MitigationPosture()
        v = evaluate_mitigations(vec, posture)
        self.assertFalse(v.protected)
        self.assertIn("microcode-stale", v.reasons)
        self.assertIn("retpoline-missing", v.reasons)

    def test_cache_timing(self):
        vec = SideChannelVector(vector="cache-timing")
        posture = MitigationPosture(cache_partitioned=True,
                                    constant_time_coding=True)
        v = evaluate_mitigations(vec, posture)
        self.assertTrue(v.protected)

    def test_cache_timing_unprotected(self):
        vec = SideChannelVector(vector="cache-timing")
        v = evaluate_mitigations(vec, MitigationPosture())
        self.assertIn("cache-not-partitioned", v.reasons)
        self.assertIn("constant-time-missing", v.reasons)

    def test_power(self):
        vec = SideChannelVector(vector="power")
        v = evaluate_mitigations(vec, MitigationPosture(
            constant_time_coding=True))
        self.assertTrue(v.protected)

    def test_em(self):
        vec = SideChannelVector(vector="em")
        v = evaluate_mitigations(vec, MitigationPosture(
            cache_partitioned=True))
        self.assertTrue(v.protected)


class TestDetection(unittest.TestCase):
    def test_clean(self):
        s = DetectionSignal(timing_variance_ms=1.0)
        v = detect_side_channel(s)
        self.assertFalse(v.detected)

    def test_timing_variance(self):
        s = DetectionSignal(timing_variance_ms=10.0)
        v = detect_side_channel(s)
        self.assertIn("timing-variance", v.reasons)

    def test_covert_channel(self):
        s = DetectionSignal(covert_channel_detected=True)
        v = detect_side_channel(s)
        self.assertIn("covert-channel", v.reasons)

    def test_flush_anomaly(self):
        s = DetectionSignal(flush_behavior_anomalous=True)
        v = detect_side_channel(s)
        self.assertIn("flush-anomaly", v.reasons)


class TestExposure(unittest.TestCase):
    def test_not_reachable(self):
        vec = SideChannelVector(vector="cache-timing")
        surface = AttackSurface()
        v = assess_exposure(vec, surface)
        self.assertFalse(v.exploitable)
        self.assertIn("surface-not-reachable", v.factors)

    def test_shared_hardware(self):
        vec = SideChannelVector(vector="cache-timing")
        surface = AttackSurface(shared_hardware=True)
        v = assess_exposure(vec, surface)
        self.assertTrue(v.exploitable)

    def test_local_access(self):
        vec = SideChannelVector(vector="speculative")
        surface = AttackSurface(local_access=True)
        v = assess_exposure(vec, surface)
        self.assertTrue(v.exploitable)

    def test_high_severity(self):
        vec = SideChannelVector(vector="cache-timing", severity=0.9)
        surface = AttackSurface(shared_hardware=True)
        v = assess_exposure(vec, surface)
        self.assertIn("high-severity-vector", v.factors)


class TestRisk(unittest.TestCase):
    def _clean(self):
        vec = SideChannelVector(vector="cache-timing", severity=0.3)
        surface = AttackSurface()
        mit = evaluate_mitigations(
            vec, MitigationPosture(cache_partitioned=True,
                                   constant_time_coding=True))
        det = detect_side_channel(DetectionSignal(timing_variance_ms=1.0))
        exp = assess_exposure(vec, surface)
        return vec, surface, mit, det, exp

    def test_clean(self):
        vec, surface, mit, det, exp = self._clean()
        r = score_side_channel_risk(vec, surface, mit, det, exp)
        self.assertLess(r.score, 20.0)
        self.assertEqual(r.level, "low")

    def test_shared_hardware_boost(self):
        vec, surface, mit, det, exp = self._clean()
        surface = AttackSurface(shared_hardware=True)
        exp = assess_exposure(vec, surface)
        r = score_side_channel_risk(vec, surface, mit, det, exp)
        self.assertIn("shared-hardware", r.factors)

    def test_unmitigated(self):
        vec, surface, mit, det, exp = self._clean()
        mit = evaluate_mitigations(vec, MitigationPosture())
        r = score_side_channel_risk(vec, surface, mit, det, exp)
        self.assertIn("cache-not-partitioned", r.factors)

    def test_detected_boost(self):
        vec, surface, mit, det, exp = self._clean()
        det = detect_side_channel(DetectionSignal(timing_variance_ms=20.0,
                                                  covert_channel_detected=True))
        r = score_side_channel_risk(vec, surface, mit, det, exp)
        self.assertIn("timing-variance", r.factors)

    def test_severity_factor(self):
        vec, surface, mit, det, exp = self._clean()
        vec = SideChannelVector(vector="cache-timing", severity=1.0)
        mit = evaluate_mitigations(
            vec, MitigationPosture(cache_partitioned=True,
                                   constant_time_coding=True))
        exp = assess_exposure(vec, surface)
        r = score_side_channel_risk(vec, surface, mit, det, exp)
        self.assertGreaterEqual(r.score, 30.0)

    def test_critical(self):
        vec = SideChannelVector(vector="speculative", severity=1.0)
        surface = AttackSurface(shared_hardware=True, local_access=True,
                                hypervisor_access=True)
        mit = evaluate_mitigations(vec, MitigationPosture())
        det = detect_side_channel(DetectionSignal(timing_variance_ms=50.0))
        exp = assess_exposure(vec, surface)
        r = score_side_channel_risk(vec, surface, mit, det, exp)
        self.assertGreaterEqual(r.score, 70.0)
        self.assertEqual(r.level, "critical")


if __name__ == "__main__":
    unittest.main()
