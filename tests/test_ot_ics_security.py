"""Tests for S160 OT/ICS/SCADA security."""

import unittest

from capri_runtime.ot_ics_security import (
    ControlDevice,
    EngineeringWorkstation,
    FieldProtocol,
    OTError,
    check_device,
    check_ot_network,
    check_ot_safety,
    check_protocol,
    score_ot_risk,
)


class TestModel(unittest.TestCase):
    def test_device(self):
        d = ControlDevice("plc1", "plc", "3.1")
        self.assertEqual(d.device_id, "plc1")

    def test_device_requires_id(self):
        with self.assertRaises(OTError):
            ControlDevice("", "plc", "3.1")

    def test_device_invalid_kind(self):
        with self.assertRaises(OTError):
            ControlDevice("d1", "server", "3.1")

    def test_workstation(self):
        w = EngineeringWorkstation("ws1", True, True, True)
        self.assertEqual(w.station_id, "ws1")


class TestProtocol(unittest.TestCase):
    def test_modbus_safe_flags(self):
        p = FieldProtocol("modbus-tcp", True, True)
        v = check_protocol(p)
        self.assertTrue(v.safe)

    def test_modbus_unencrypted(self):
        v = check_protocol(FieldProtocol("modbus-tcp", False, True))
        self.assertIn("modbus-tcp-unencrypted", v.reasons)

    def test_dnp3_no_auth(self):
        v = check_protocol(FieldProtocol("dnp3", True, False))
        self.assertIn("dnp3-no-auth", v.reasons)

    def test_opc_ua_secured(self):
        v = check_protocol(FieldProtocol("opc-ua", True, True))
        self.assertTrue(v.safe)

    def test_opc_ua_signing_disabled(self):
        v = check_protocol(FieldProtocol("opc-ua", True, False))
        self.assertIn("opc-ua-signing-disabled", v.reasons)

    def test_unknown_protocol_generic(self):
        v = check_protocol(FieldProtocol("custom", False, False))
        self.assertIn("protocol-not-encrypted", v.reasons)
        self.assertIn("protocol-not-authenticated", v.reasons)


class TestDevice(unittest.TestCase):
    def test_safe(self):
        d = ControlDevice("plc1", "plc", "3.1")
        prov = check_protocol(FieldProtocol("modbus-tcp", True, True))
        v = check_device(d, True, prov)
        self.assertTrue(v.safe)

    def test_unpatched(self):
        d = ControlDevice("plc1", "plc", "3.1")
        prov = check_protocol(FieldProtocol("modbus-tcp", True, True))
        v = check_device(d, False, prov)
        self.assertIn("device-unpatched", v.reasons)

    def test_safety_critical_unprotected(self):
        d = ControlDevice("plc1", "plc", "3.1", safety_critical=True)
        prov = check_protocol(FieldProtocol("modbus-tcp", False, False))
        v = check_device(d, True, prov)
        self.assertIn("safety-critical-unprotected", v.reasons)


class TestNetwork(unittest.TestCase):
    def test_segmented(self):
        v = check_ot_network(True, False, False)
        self.assertTrue(v.segmented)

    def test_unsegmented(self):
        v = check_ot_network(False, False, False)
        self.assertIn("ot-network-unsegmented", v.reasons)

    def test_bridged_unsegmented(self):
        v = check_ot_network(False, True, False)
        self.assertIn("it-ot-bridged-unsegmented", v.reasons)

    def test_remote_exposed(self):
        v = check_ot_network(True, False, True)
        self.assertIn("remote-access-exposed", v.reasons)


class TestSafety(unittest.TestCase):
    def test_safe(self):
        v = check_ot_safety(True, True, False)
        self.assertTrue(v.safe)

    def test_not_interlocked(self):
        v = check_ot_safety(False, True, False)
        self.assertIn("safety-not-interlocked", v.reasons)

    def test_fail_safe_disabled(self):
        v = check_ot_safety(True, False, False)
        self.assertIn("fail-safe-disabled", v.reasons)

    def test_manual_mode(self):
        v = check_ot_safety(True, True, True)
        self.assertIn("manual-mode-enabled", v.reasons)


class TestRisk(unittest.TestCase):
    def _clean(self):
        d = ControlDevice("plc1", "plc", "3.1")
        prov = check_protocol(FieldProtocol("modbus-tcp", True, True))
        dev = check_device(d, True, prov)
        net = check_ot_network(True, False, False)
        safe = check_ot_safety(True, True, False)
        w = EngineeringWorkstation("ws1", True, True, True)
        return score_ot_risk(dev, prov, net, safe, w)

    def test_clean(self):
        r = self._clean()
        self.assertLess(r.score, 20.0)
        self.assertEqual(r.level, "low")

    def test_unsegmented_weight(self):
        d = ControlDevice("plc1", "plc", "3.1")
        prov = check_protocol(FieldProtocol("modbus-tcp", True, True))
        dev = check_device(d, True, prov)
        net = check_ot_network(False, False, False)
        safe = check_ot_safety(True, True, False)
        w = EngineeringWorkstation("ws1", True, True, True)
        r = score_ot_risk(dev, prov, net, safe, w)
        self.assertIn("ot-network-unsegmented", r.factors)
        self.assertGreaterEqual(r.score, 30.0)

    def test_unpatched_workstation(self):
        d = ControlDevice("plc1", "plc", "3.1")
        prov = check_protocol(FieldProtocol("modbus-tcp", True, True))
        dev = check_device(d, True, prov)
        net = check_ot_network(True, False, False)
        safe = check_ot_safety(True, True, False)
        w = EngineeringWorkstation("ws1", False, True, True)
        r = score_ot_risk(dev, prov, net, safe, w)
        self.assertIn("unpatched-workstation-on-ot", r.factors)

    def test_critical(self):
        d = ControlDevice("plc1", "plc", "3.1", safety_critical=True)
        prov = check_protocol(FieldProtocol("modbus-tcp", False, False))
        dev = check_device(d, False, prov)
        net = check_ot_network(False, True, True)
        safe = check_ot_safety(False, False, True)
        w = EngineeringWorkstation("ws1", False, False, True)
        r = score_ot_risk(dev, prov, net, safe, w)
        self.assertGreaterEqual(r.score, 70.0)
        self.assertEqual(r.level, "critical")


if __name__ == "__main__":
    unittest.main()
