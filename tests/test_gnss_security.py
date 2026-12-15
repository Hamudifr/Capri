"""Tests for capri_runtime.gnss_security (S131)."""

import unittest

from capri_runtime.gnss_security import (
    GNSSSecurityError,
    GnssRisk,
    GnssSignal,
    JammingVerdict,
    SpoofingVerdict,
    TimeSource,
    TimeSyncVerdict,
    check_time_sync,
    detect_jamming,
    detect_spoofing,
    score_gnss_risk,
)


class TestTimeSource(unittest.TestCase):

    def test_bad_stratum(self):
        with self.assertRaises(GNSSSecurityError):
            TimeSource("ntp1", stratum=20)

    def test_synced(self):
        source = TimeSource("ntp1", stratum=2, authenticated=True,
                            offset_ms=1.0)
        verdict: TimeSyncVerdict = check_time_sync(source)
        self.assertTrue(verdict.synced)

    def test_unauthenticated(self):
        source = TimeSource("ntp1", stratum=2, authenticated=False)
        verdict = check_time_sync(source)
        self.assertFalse(verdict.synced)
        self.assertIn("unauthenticated-source", verdict.reasons)

    def test_stratum_too_deep(self):
        source = TimeSource("ntp1", stratum=8, authenticated=True)
        verdict = check_time_sync(source)
        self.assertIn("stratum-too-deep", verdict.reasons)

    def test_offset_too_large(self):
        source = TimeSource("ntp1", stratum=2, authenticated=True,
                            offset_ms=50.0)
        verdict = check_time_sync(source)
        self.assertIn("offset-too-large", verdict.reasons)


class TestSpoofing(unittest.TestCase):

    def test_position_jump(self):
        signals = [
            GnssSignal(1.0, (10.0, 50.0)),
            GnssSignal(2.0, (20.0, 60.0)),
        ]
        verdict: SpoofingVerdict = detect_spoofing(signals)
        self.assertTrue(verdict.spoofing)
        self.assertIn("position-jump", verdict.reasons)

    def test_clean(self):
        signals = [
            GnssSignal(1.0, (10.0, 50.0)),
            GnssSignal(2.0, (10.005, 50.0)),
        ]
        verdict = detect_spoofing(signals)
        self.assertFalse(verdict.spoofing)

    def test_insufficient(self):
        verdict = detect_spoofing([GnssSignal(1.0, (1.0, 1.0))])
        self.assertFalse(verdict.spoofing)
        self.assertEqual(verdict.reasons, ["insufficient-signals"])


class TestJamming(unittest.TestCase):

    def test_low_quality(self):
        signals = [GnssSignal(1.0, (1.0, 1.0), signal_quality=0.1)]
        verdict: JammingVerdict = detect_jamming(signals)
        self.assertTrue(verdict.jamming)
        self.assertIn("low-signal-quality", verdict.reasons)

    def test_sudden_drop(self):
        signals = [
            GnssSignal(1.0, (1.0, 1.0), signal_quality=0.9),
            GnssSignal(2.0, (1.1, 1.0), signal_quality=0.1),
        ]
        verdict = detect_jamming(signals)
        self.assertIn("sudden-quality-drop", verdict.reasons)

    def test_healthy(self):
        signals = [
            GnssSignal(1.0, (1.0, 1.0), signal_quality=0.9),
            GnssSignal(2.0, (1.1, 1.0), signal_quality=0.8),
        ]
        verdict = detect_jamming(signals)
        self.assertFalse(verdict.jamming)


class TestRisk(unittest.TestCase):

    def test_clean(self):
        source = TimeSource("ntp1", stratum=1, authenticated=True)
        risk: GnssRisk = score_gnss_risk(source,
                                         detect_spoofing([]),
                                         detect_jamming([]))
        self.assertEqual(risk.level, "low")

    def test_combined(self):
        source = TimeSource("ntp1", stratum=2, authenticated=False)
        spoof = detect_spoofing([
            GnssSignal(1.0, (10.0, 50.0)),
            GnssSignal(2.0, (20.0, 60.0)),
        ])
        jam = detect_jamming([GnssSignal(1.0, (1.0, 1.0),
                                        signal_quality=0.1)])
        risk = score_gnss_risk(source, spoof, jam)
        self.assertEqual(risk.score, 100.0)
        self.assertEqual(risk.level, "critical")


if __name__ == "__main__":
    unittest.main()
