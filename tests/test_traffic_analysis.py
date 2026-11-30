"""Tests for capri_runtime.traffic_analysis (S114)."""

import unittest

from capri_runtime.traffic_analysis import (
    BeaconingVerdict,
    Flow,
    FlowLog,
    FlowRiskAssessment,
    ProtocolAnomaly,
    TrafficAnalysisError,
    VolumeAnomaly,
    detect_beaconing,
    detect_protocol_anomalies,
    detect_volume_anomalies,
    score_flow_risk,
)


def _beaconing_flows() -> list[Flow]:
    return [Flow("host", "c2.example", "tcp", dst_port=4444,
                 start=100.0 + i * 60.0) for i in range(5)]


class TestFlow(unittest.TestCase):

    def test_protocol_validation(self):
        with self.assertRaises(TrafficAnalysisError):
            Flow("a", "b", protocol="quic")

    def test_flow_log_between(self):
        log = FlowLog()
        log.add(Flow("a", "b", start=1.0))
        log.add(Flow("a", "c", start=2.0))
        self.assertEqual(len(log.flows_between("a", "b")), 1)
        self.assertEqual(len(log.flows_between("a", "d")), 0)


class TestBeaconing(unittest.TestCase):

    def test_beaconing_detected(self):
        verdict: BeaconingVerdict = detect_beaconing(_beaconing_flows())
        self.assertTrue(verdict.beaconing)
        self.assertAlmostEqual(verdict.interval, 60.0)
        self.assertIn("regular-intervals", verdict.reason)

    def test_no_beaconing_with_jitter(self):
        flows = [Flow("host", "c2", start=100.0 + i * 60.0 + i * i * 20.0)
                 for i in range(5)]
        verdict = detect_beaconing(flows)
        self.assertFalse(verdict.beaconing)

    def test_insufficient_flows(self):
        verdict = detect_beaconing([Flow("a", "b", start=1.0)])
        self.assertFalse(verdict.beaconing)
        self.assertEqual(verdict.reason, "insufficient-flows")


class TestVolume(unittest.TestCase):

    def test_volume_anomaly(self):
        flows = [Flow("host", "ext", bytes=5_000_000, start=1.0)]
        anomalies: list[VolumeAnomaly] = detect_volume_anomalies(
            flows, baseline=1_000_000, ratio_threshold=3.0)
        self.assertEqual(len(anomalies), 2)
        self.assertIn("outbound", [a.direction for a in anomalies])
        self.assertIn("inbound", [a.direction for a in anomalies])
        self.assertAlmostEqual(anomalies[0].ratio, 5.0)

    def test_normal_volume(self):
        flows = [Flow("host", "ext", bytes=100_000, start=1.0)]
        anomalies = detect_volume_anomalies(
            flows, baseline=1_000_000, ratio_threshold=3.0)
        self.assertEqual(anomalies, [])


class TestProtocol(unittest.TestCase):

    def test_rdp_exposure(self):
        anomalies: list[ProtocolAnomaly] = detect_protocol_anomalies(
            [Flow("a", "b", "tcp", dst_port=3389)])
        self.assertEqual(len(anomalies), 1)
        self.assertEqual(anomalies[0].detail, "rdp-exposure")

    def test_clean_flow(self):
        anomalies = detect_protocol_anomalies(
            [Flow("a", "b", "tcp", dst_port=443)])
        self.assertEqual(anomalies, [])


class TestFlowRisk(unittest.TestCase):

    def test_beaconing_flow_is_high(self):
        beacon = detect_beaconing(_beaconing_flows())
        assessment: FlowRiskAssessment = score_flow_risk(
            _beaconing_flows()[0], beacon, [], [])
        self.assertIn("beaconing", assessment.factors)
        self.assertGreaterEqual(assessment.score, 40.0)

    def test_clean_flow_low(self):
        beacon = detect_beaconing(_beaconing_flows())
        clean = Flow("a", "b", start=1.0)
        assessment = score_flow_risk(clean, beacon, [], [])
        self.assertEqual(assessment.level, "low")

    def test_capped(self):
        beacon = detect_beaconing(_beaconing_flows())
        flow = _beaconing_flows()[0]
        volume = [VolumeAnomaly("c2.example", "outbound",
                                10_000_000, 20.0)]
        protocol = [ProtocolAnomaly("c2.example", "tcp", 4444,
                                    "rdp-exposure")]
        assessment = score_flow_risk(flow, beacon, volume, protocol)
        self.assertEqual(assessment.score, 100.0)
        self.assertEqual(assessment.level, "critical")


if __name__ == "__main__":
    unittest.main()
