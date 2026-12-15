"""Tests for S70 — network forensics."""

from __future__ import annotations

import unittest

from capri_runtime.network_forensics import (
    Packet,
    PacketCapture,
    decode_packet,
    analyze_traffic,
    build_flow_stats,
    reconstruct_flows,
)


def pkt(ts: float, src: str, dst: str, proto: str, sport: int = 0,
        dport: int = 0, length: int = 60, payload: bytes = b"") -> Packet:
    return Packet(ts, src, dst, proto, sport, dport, length, payload)


class TestPacketCapture(unittest.TestCase):
    def test_by_protocol_and_payloads(self) -> None:
        capture = PacketCapture()
        capture.add(pkt(1.0, "a", "b", "TCP", 1000, 80))
        capture.add(pkt(2.0, "a", "b", "UDP", 53, 5353, payload=b"query"))
        self.assertEqual(len(capture.by_protocol("TCP")), 1)
        self.assertEqual(capture.payloads(), [b"query"])

    def test_flow_key_bidirectional(self) -> None:
        capture = PacketCapture()
        capture.add(pkt(1.0, "a", "b", "TCP", 1000, 80))
        capture.add(pkt(2.0, "b", "a", "TCP", 80, 1000))
        stats = build_flow_stats(capture)
        self.assertEqual(len(stats), 1)


class TestDecode(unittest.TestCase):
    def test_layered_decode(self) -> None:
        packet = pkt(1.0, "10.0.0.1", "10.0.0.2", "TCP", 443, 50000, 100)
        layers = decode_packet(packet)
        names = [layer.name for layer in layers]
        self.assertEqual(names, ["link", "network", "transport"])

    def test_dns_layer(self) -> None:
        packet = pkt(1.0, "10.0.0.1", "8.8.8.8", "DNS", 5353, 53,
                     payload=b"\x00\x01example.com\x00")
        layers = decode_packet(packet)
        app = [l for l in layers if l.name == "application"]
        self.assertTrue(any("example.com" in l.detail for l in app))


class TestTrafficAnalysis(unittest.TestCase):
    def test_beaconing_detected(self) -> None:
        capture = PacketCapture()
        # A beacon: one packet every ~5s.
        for i in range(6):
            capture.add(pkt(i * 5.0, "10.0.0.9", "evil.example", "TCP",
                            4444, 80, 60))
        report = analyze_traffic(capture, beacon_interval=10.0)
        self.assertFalse(report.clean)
        self.assertTrue(any("beacon" in f for f in report.findings))

    def test_scan_detected(self) -> None:
        capture = PacketCapture()
        for port in (22, 25, 80, 443, 8080, 3306):
            capture.add(pkt(1.0 + port * 0.01, "10.0.0.5", "10.0.0.1", "TCP",
                            40000, port))
        report = analyze_traffic(capture)
        self.assertTrue(any("scan" in f for f in report.findings))

    def test_clean_traffic(self) -> None:
        capture = PacketCapture()
        capture.add(pkt(1.0, "a", "b", "TCP", 1000, 80))
        capture.add(pkt(2.0, "b", "a", "TCP", 80, 1000))
        report = analyze_traffic(capture)
        self.assertTrue(report.clean)


class TestReconstruction(unittest.TestCase):
    def test_flow_timeline(self) -> None:
        capture = PacketCapture()
        capture.add(pkt(2.0, "a", "b", "TCP", 1, 2))
        capture.add(pkt(1.0, "a", "b", "TCP", 1, 2))
        timelines = reconstruct_flows(capture)
        timeline = next(iter(timelines.values()))
        self.assertEqual([p.timestamp for p in timeline.packets], [1.0, 2.0])
        self.assertIn("flow", timeline.summary())


if __name__ == "__main__":
    unittest.main()
