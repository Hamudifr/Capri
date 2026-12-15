"""Tests for capri_runtime.iot_security (S117)."""

import unittest

from capri_runtime.iot_security import (
    DeviceRisk,
    DeviceTelemetry,
    DeviceRegistry,
    FirmwareImage,
    IoTDevice,
    IoTSecurityError,
    ProtocolProfile,
    ProtocolVerdict,
    UpdatePolicy,
    UpdateVerdict,
    check_protocol,
    evaluate_update,
    score_device_risk,
)


class TestDevices(unittest.TestCase):

    def test_bad_kind(self):
        with self.assertRaises(IoTSecurityError):
            IoTDevice("d1", kind="toaster")

    def test_registry(self):
        registry = DeviceRegistry()
        registry.register(IoTDevice("d1", "sensor"))
        self.assertEqual(registry.device("d1").kind, "sensor")
        self.assertIsNone(registry.device("d9"))


class TestUpdates(unittest.TestCase):

    def test_valid_update(self):
        image = FirmwareImage("fw", "2.0.0", "sig-abc")
        verdict: UpdateVerdict = evaluate_update(
            image, "1.0.0", UpdatePolicy(),
            valid_signatures=frozenset({"sig-abc"}))
        self.assertTrue(verdict.allowed)

    def test_invalid_signature(self):
        image = FirmwareImage("fw", "2.0.0", "bad-sig")
        verdict = evaluate_update(image, "1.0.0", UpdatePolicy(),
                                  valid_signatures=frozenset({"good"}))
        self.assertFalse(verdict.allowed)
        self.assertEqual(verdict.reason, "invalid-signature")

    def test_downgrade_blocked(self):
        image = FirmwareImage("fw", "1.0.0", "sig-abc")
        verdict = evaluate_update(image, "2.0.0", UpdatePolicy(),
                                  valid_signatures=frozenset({"sig-abc"}))
        self.assertFalse(verdict.allowed)
        self.assertEqual(verdict.reason, "downgrade-not-allowed")

    def test_min_version(self):
        image = FirmwareImage("fw", "0.5.0", "sig-abc")
        policy = UpdatePolicy(min_version="1.0.0")
        verdict = evaluate_update(image, "1.0.0", policy,
                                  valid_signatures=frozenset({"sig-abc"}))
        self.assertEqual(verdict.reason, "below-minimum-version")


class TestProtocol(unittest.TestCase):

    def test_plaintext_flagged(self):
        profile = ProtocolProfile("d1", "http", tls=False)
        verdict: ProtocolVerdict = check_protocol(profile)
        self.assertFalse(verdict.safe)
        self.assertIn("plaintext-protocol", verdict.reasons)

    def test_tls_clean(self):
        profile = ProtocolProfile("d1", "mqtt", tls=True)
        verdict = check_protocol(profile)
        self.assertTrue(verdict.safe)

    def test_topic_allowlist(self):
        profile = ProtocolProfile("d1", "mqtt", tls=True,
                                  topic_allowlist=frozenset({"a/b"}))
        verdict = check_protocol(profile, topic="a/c")
        self.assertIn("topic-not-allowed", verdict.reasons)


class TestDeviceRisk(unittest.TestCase):

    def test_low_risk_enrolled_tls(self):
        device = IoTDevice("d1", "sensor", enrolled=True)
        profile = ProtocolProfile("d1", "mqtt", tls=True)
        risk: DeviceRisk = score_device_risk(device, profile)
        self.assertEqual(risk.level, "low")

    def test_high_risk(self):
        device = IoTDevice("d1", "camera")
        telemetry = DeviceTelemetry("d1", unexpected_connections=5,
                                    failed_auth_attempts=3,
                                    open_ports=2)
        risk = score_device_risk(device, None, telemetry)
        self.assertIn("not-enrolled", risk.factors)
        self.assertGreaterEqual(risk.score, 40.0)

    def test_capped(self):
        device = IoTDevice("d1", "camera")
        telemetry = DeviceTelemetry("d1", unexpected_connections=20,
                                    failed_auth_attempts=20,
                                    open_ports=20)
        risk = score_device_risk(device, None, telemetry)
        self.assertEqual(risk.score, 100.0)
        self.assertEqual(risk.level, "critical")


if __name__ == "__main__":
    unittest.main()
