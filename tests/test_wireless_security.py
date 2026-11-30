"""Tests for S73 — wireless security."""

from __future__ import annotations

import unittest

from capri_runtime.wireless_security import (
    AccessPoint,
    HandshakeMessage,
    HandshakeTrace,
    ManagementFrame,
    NetworkInventory,
    RogueDetector,
    WirelessSecurityError,
    detect_deauth_storm,
    ssid_sanitize,
)


class TestAccessPoints(unittest.TestCase):
    def test_security_modes(self) -> None:
        self.assertTrue(AccessPoint("aa:bb", "net", "WPA2", "CCMP").secured)
        self.assertFalse(AccessPoint("aa:bb", "net", "open").secured)

    def test_strong_encryption(self) -> None:
        ap = AccessPoint("aa:bb", "net", "WPA2", "CCMP")
        self.assertTrue(ap.strong_encryption)
        self.assertFalse(AccessPoint("aa:bb", "net", "WPA", "TKIP").strong_encryption)

    def test_invalid_mode(self) -> None:
        with self.assertRaises(WirelessSecurityError):
            AccessPoint("aa:bb", "net", "WPA4")


class TestHandshake(unittest.TestCase):
    def test_complete_handshake(self) -> None:
        trace = HandshakeTrace()
        for phase in ("EAPOL_1", "EAPOL_2", "EAPOL_3", "EAPOL_4"):
            trace.add(HandshakeMessage(phase, "client", "ap"))
        self.assertTrue(trace.complete)

    def test_incomplete_handshake(self) -> None:
        trace = HandshakeTrace()
        trace.add(HandshakeMessage("EAPOL_1", "client", "ap"))
        trace.add(HandshakeMessage("EAPOL_3", "client", "ap"))
        self.assertFalse(trace.complete)

    def test_invalid_phase(self) -> None:
        with self.assertRaises(WirelessSecurityError):
            HandshakeMessage("EAPOL_9", "a", "b")


class TestRogueDetection(unittest.TestCase):
    def test_rogue_detected(self) -> None:
        inventory = NetworkInventory()
        inventory.add(AccessPoint("aa:bb", "corp", "WPA2", "CCMP"))
        detector = RogueDetector(inventory)
        detector.observe(AccessPoint("aa:bb", "corp", "WPA2", "CCMP"))
        detector.observe(AccessPoint("cc:dd", "free-wifi", "open"))
        rogue = detector.rogue_aps()
        self.assertEqual([ap.bssid for ap in rogue], ["cc:dd"])

    def test_open_rogue(self) -> None:
        inventory = NetworkInventory()
        inventory.add(AccessPoint("aa:bb", "corp", "WPA2", "CCMP"))
        detector = RogueDetector(inventory)
        detector.observe(AccessPoint("cc:dd", "free-wifi", "open"))
        self.assertEqual(len(detector.open_rogue_aps()), 1)


class TestDoS(unittest.TestCase):
    def test_storm_detected(self) -> None:
        frames = [
            ManagementFrame(1.0 + i * 0.5, "deauth", "aa:bb")
            for i in range(15)
        ]
        report = detect_deauth_storm(frames, threshold=10, window=10.0)
        self.assertTrue(report.storm)
        self.assertEqual(report.target, "aa:bb")

    def test_no_storm(self) -> None:
        frames = [ManagementFrame(1.0 + i * 30, "deauth", "aa:bb")
                  for i in range(3)]
        report = detect_deauth_storm(frames, threshold=10, window=10.0)
        self.assertFalse(report.storm)


class TestSSID(unittest.TestCase):
    def test_sanitize(self) -> None:
        self.assertEqual(ssid_sanitize("net\x00name"), "netname")


if __name__ == "__main__":
    unittest.main()
