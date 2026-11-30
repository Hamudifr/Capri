"""Tests for S76 — OT/ICS security."""

from __future__ import annotations

import unittest

from capri_runtime.ot_security import (
    Conduit,
    OTDevice,
    OTMessage,
    OTPolicy,
    OTSecurityError,
    SegmentationModel,
    Zone,
    analyze_ot_traffic,
    enforce_command,
)


class TestDevices(unittest.TestCase):
    def test_unknown_kind(self) -> None:
        with self.assertRaises(OTSecurityError):
            OTDevice("x", "router")

    def test_message_validation(self) -> None:
        with self.assertRaises(OTSecurityError):
            OTMessage(1.0, "modbus", "nonexistent", "a", "b")


class TestSegmentation(unittest.TestCase):
    def _model(self) -> SegmentationModel:
        model = SegmentationModel()
        model.add_zone(Zone("Zone 1", level=2, devices=["plc1"]))
        model.add_zone(Zone("Zone 3", level=3, devices=["eng1"]))
        model.add_conduit(Conduit("Zone 3", "Zone 1"))
        return model

    def test_zone_lookup(self) -> None:
        model = self._model()
        self.assertEqual(model.zone_of("plc1").name, "Zone 1")
        self.assertIsNone(model.zone_of("ghost"))

    def test_cross_zone_blocked(self) -> None:
        model = self._model()
        message = OTMessage(1.0, "modbus", "write_single_coil",
                            "plc1", "plc1")  # same zone: allowed
        problems = model.violations(message)
        self.assertEqual(problems, [])

        message2 = OTMessage(1.0, "modbus", "read_holding_registers",
                             "plc1", "eng1")  # Zone 1 -> Zone 3: no conduit
        self.assertTrue(model.violations(message2))

    def test_unknown_device(self) -> None:
        model = self._model()
        message = OTMessage(1.0, "modbus", "read_coils", "ghost", "plc1")
        self.assertIn("unknown-device", model.violations(message))


class TestPolicy(unittest.TestCase):
    def test_read_always_allowed(self) -> None:
        policy = OTPolicy()
        message = OTMessage(1.0, "modbus", "read_holding_registers", "a", "b")
        verdict = enforce_command(policy, message,
                                  OTDevice("b", "plc", read_only=True))
        self.assertTrue(verdict.allowed)

    def test_write_to_read_only(self) -> None:
        policy = OTPolicy()
        message = OTMessage(1.0, "modbus", "write_single_coil", "a", "b")
        verdict = enforce_command(policy, message,
                                  OTDevice("b", "plc", read_only=True))
        self.assertFalse(verdict.allowed)
        self.assertEqual(verdict.reason, "device-read-only")

    def test_allowlist(self) -> None:
        policy = OTPolicy(allowlist={
            "plc1": frozenset({"write_single_coil"}),
        })
        ok = enforce_command(policy,
                             OTMessage(1.0, "modbus", "write_single_coil", "a", "plc1"),
                             OTDevice("plc1", "plc"))
        self.assertTrue(ok.allowed)
        denied = enforce_command(policy,
                                 OTMessage(1.0, "modbus", "write_multiple_registers",
                                           "a", "plc1"),
                                 OTDevice("plc1", "plc"))
        self.assertFalse(denied.allowed)
        self.assertIn("function-not-allowed", denied.reason)

    def test_rate_limit(self) -> None:
        policy = OTPolicy(rate_limit=2, window=10.0)
        device = OTDevice("plc1", "plc")
        results = [
            enforce_command(policy,
                            OTMessage(1.0, "modbus", "write_single_coil", "a", "plc1"),
                            device).allowed
            for _ in range(3)
        ]
        self.assertEqual(results, [True, True, False])


class TestTrafficAnalysis(unittest.TestCase):
    def test_write_burst(self) -> None:
        messages = [
            OTMessage(float(i), "modbus", "write_single_coil", "eng1", "plc1")
            for i in range(6)
        ]
        report = analyze_ot_traffic(messages)
        self.assertFalse(report.clean)
        self.assertTrue(any(a.kind == "write-burst" for a in report.anomalies))

    def test_clean_traffic(self) -> None:
        messages = [
            OTMessage(float(i), "modbus", "read_holding_registers", "plc1", "hmi1")
            for i in range(3)
        ]
        report = analyze_ot_traffic(messages)
        self.assertTrue(report.clean)
        self.assertIn("3 messages", report.summary())


if __name__ == "__main__":
    unittest.main()
