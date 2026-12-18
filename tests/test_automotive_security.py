"""Tests for capri_runtime.automotive_security (S122)."""

import unittest

from capri_runtime.automotive_security import (
    AutomotiveSecurityError,
    CanMessage,
    DiagnosticAccessVerdict,
    DiagnosticService,
    ECU,
    MessageVerdict,
    OtaUpdate,
    UpdateVerdict,
    Vehicle,
    VehicleDomain,
    VehicleRisk,
    check_can_message,
    check_diagnostic_access,
    evaluate_ota_update,
    score_vehicle_risk,
)


class TestArchitecture(unittest.TestCase):

    def test_bad_domain(self):
        with self.assertRaises(AutomotiveSecurityError):
            ECU("ecu1", "lunar")

    def test_vehicle_domains(self):
        vehicle = Vehicle("VIN1")
        domain = VehicleDomain("powertrain")
        domain.add(ECU("ecm", "powertrain", "security-critical"))
        vehicle.add_domain(domain)
        self.assertEqual(len(vehicle.all_ecus()), 1)


class TestCanMessage(unittest.TestCase):

    def test_invalid_can_id(self):
        with self.assertRaises(AutomotiveSecurityError):
            CanMessage(0x800, 8)

    def test_valid_message(self):
        msg = CanMessage(0x123, 2, data=b"\x01\x02")
        verdict: MessageVerdict = check_can_message(
            msg, known_ids={0x123})
        self.assertTrue(verdict.safe)

    def test_unknown_id(self):
        msg = CanMessage(0x456, 1, data=b"\x01")
        verdict = check_can_message(msg, known_ids={0x123})
        self.assertFalse(verdict.safe)
        self.assertIn("unknown-can-id", verdict.reasons)

    def test_dlc_mismatch(self):
        msg = CanMessage(0x123, 4, data=b"\x01")
        verdict = check_can_message(msg, known_ids={0x123})
        self.assertIn("dlc-data-mismatch", verdict.reasons)


class TestDiagnostics(unittest.TestCase):

    def test_no_access_required(self):
        service = DiagnosticService(0x22, "read-data")
        verdict: DiagnosticAccessVerdict = check_diagnostic_access(
            service, granted_level=0)
        self.assertTrue(verdict.allowed)
        self.assertEqual(verdict.reason, "no-access-required")

    def test_access_denied(self):
        service = DiagnosticService(0x27, "security-access",
                                    requires_security_access=True,
                                    security_level=3)
        verdict = check_diagnostic_access(service, granted_level=1)
        self.assertFalse(verdict.allowed)
        self.assertEqual(verdict.reason, "security-access-denied")

    def test_access_granted(self):
        service = DiagnosticService(0x27, "security-access",
                                    requires_security_access=True,
                                    security_level=3)
        verdict = check_diagnostic_access(service, granted_level=3)
        self.assertTrue(verdict.allowed)
        self.assertEqual(verdict.reason, "security-access-granted")


class TestOta(unittest.TestCase):

    def test_valid_update(self):
        update = OtaUpdate("ecm", "2.0.0", "sig1")
        verdict: UpdateVerdict = evaluate_ota_update(
            update, "1.0.0", frozenset({"sig1"}))
        self.assertTrue(verdict.allowed)

    def test_bad_signature(self):
        update = OtaUpdate("ecm", "2.0.0", "bad")
        verdict = evaluate_ota_update(update, "1.0.0",
                                      frozenset({"sig1"}))
        self.assertFalse(verdict.allowed)
        self.assertEqual(verdict.reason, "invalid-signature")

    def test_rollback_blocked(self):
        update = OtaUpdate("ecm", "1.0.0", "sig1")
        verdict = evaluate_ota_update(update, "2.0.0",
                                      frozenset({"sig1"}))
        self.assertEqual(verdict.reason, "rollback-blocked")

    def test_rollout_gate(self):
        update = OtaUpdate("ecm", "2.0.0", "sig1", rollout_percent=25)
        verdict = evaluate_ota_update(update, "1.0.0",
                                      frozenset({"sig1"}),
                                      staged_percent=50)
        self.assertEqual(verdict.reason, "rollout-not-reached")


class TestVehicleRisk(unittest.TestCase):

    def _vehicle(self) -> Vehicle:
        vehicle = Vehicle("VIN1")
        domain = VehicleDomain("powertrain")
        domain.add(ECU("gateway", "powertrain", "gateway"))
        vehicle.add_domain(domain)
        return vehicle

    def test_low_risk(self):
        vehicle = self._vehicle()
        risk: VehicleRisk = score_vehicle_risk(vehicle)
        self.assertIn("gateway-ecu", risk.factors)
        self.assertEqual(risk.level, "low")

    def test_high_risk(self):
        vehicle = self._vehicle()
        verdicts = [MessageVerdict(False, ["unknown-can-id"])]
        risk = score_vehicle_risk(vehicle, verdicts, diag_denied=3,
                                  update_blocked=2)
        self.assertGreaterEqual(risk.score, 50.0)
        self.assertEqual(risk.level, "critical")

    def test_capped(self):
        vehicle = self._vehicle()
        verdicts = [MessageVerdict(False, ["x"]) for _ in range(5)]
        risk = score_vehicle_risk(vehicle, verdicts, diag_denied=5,
                                  update_blocked=5)
        self.assertEqual(risk.score, 100.0)
        self.assertEqual(risk.level, "critical")


if __name__ == "__main__":
    unittest.main()
