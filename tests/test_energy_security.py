"""Tests for S164 energy and smart-grid / EV-charging security."""

import unittest

from capri_runtime.energy_security import (
    EVChargingStation,
    EnergyError,
    GridSubstation,
    SmartMeter,
    check_charger,
    check_meter,
    check_substation,
    score_energy_risk,
)


class TestModel(unittest.TestCase):
    def test_substation(self):
        s = GridSubstation("sub1", False, True, True)
        self.assertEqual(s.station_id, "sub1")

    def test_substation_requires_id(self):
        with self.assertRaises(EnergyError):
            GridSubstation("", False, True, True)

    def test_meter(self):
        m = SmartMeter("m1", True, True, True)
        self.assertEqual(m.meter_id, "m1")

    def test_charger(self):
        c = EVChargingStation("c1", True, True, True, False)
        self.assertEqual(c.charger_id, "c1")


class TestSubstation(unittest.TestCase):
    def test_remote_disabled_safe(self):
        s = GridSubstation("sub1", False, False, False)
        v = check_substation(s)
        self.assertTrue(v.safe)

    def test_remote_unencrypted(self):
        s = GridSubstation("sub1", True, False, True)
        v = check_substation(s)
        self.assertIn("substation-command-unencrypted", v.reasons)

    def test_remote_unauthenticated(self):
        s = GridSubstation("sub1", True, True, False)
        v = check_substation(s)
        self.assertIn("substation-command-unauthenticated", v.reasons)

    def test_patch_low(self):
        s = GridSubstation("sub1", False, True, True, patch_level=1)
        v = check_substation(s)
        self.assertIn("substation-patch-low", v.reasons)


class TestMeter(unittest.TestCase):
    def test_safe(self):
        m = SmartMeter("m1", True, True, True)
        v = check_meter(m)
        self.assertTrue(v.safe)

    def test_unpatched(self):
        v = check_meter(SmartMeter("m1", False, True, True))
        self.assertIn("meter-firmware-unpatched", v.reasons)

    def test_unsigned_firmware(self):
        v = check_meter(SmartMeter("m1", True, True, False))
        self.assertIn("meter-firmware-unsigned", v.reasons)

    def test_unencrypted_data(self):
        v = check_meter(SmartMeter("m1", True, False, True))
        self.assertIn("meter-data-unencrypted", v.reasons)

    def test_stale_read(self):
        v = check_meter(SmartMeter("m1", True, True, True,
                                    last_read_days=120.0))
        self.assertIn("meter-read-stale", v.reasons)


class TestCharger(unittest.TestCase):
    def test_safe(self):
        c = EVChargingStation("c1", True, True, True)
        v = check_charger(c)
        self.assertTrue(v.safe)

    def test_no_auth(self):
        v = check_charger(EVChargingStation("c1", True, False, True))
        self.assertIn("charger-no-auth", v.reasons)

    def test_ocpp_unsecured(self):
        v = check_charger(EVChargingStation("c1", True, True, False))
        self.assertIn("charger-ocpp-unsecured", v.reasons)

    def test_unpatched(self):
        v = check_charger(EVChargingStation("c1", False, True, True))
        self.assertIn("charger-firmware-unpatched", v.reasons)


class TestRisk(unittest.TestCase):
    def _clean(self):
        sub = check_substation(GridSubstation("sub1", False, True, True))
        meter = check_meter(SmartMeter("m1", True, True, True))
        charger = check_charger(EVChargingStation("c1", True, True, True))
        return score_energy_risk(sub, meter, charger, False)

    def test_clean(self):
        r = self._clean()
        self.assertLess(r.score, 20.0)
        self.assertEqual(r.level, "low")

    def test_compromised_meter(self):
        sub = check_substation(GridSubstation("sub1", False, True, True))
        meter = check_meter(SmartMeter("m1", True, True, True))
        charger = check_charger(EVChargingStation("c1", True, True, True))
        r = score_energy_risk(sub, meter, charger, True)
        self.assertIn("meter-compromised", r.factors)

    def test_bad_substation(self):
        sub = check_substation(GridSubstation("sub1", True, False, False))
        meter = check_meter(SmartMeter("m1", True, True, True))
        charger = check_charger(EVChargingStation("c1", True, True, True))
        r = score_energy_risk(sub, meter, charger, False)
        self.assertIn("substation-command-unencrypted", r.factors)

    def test_critical(self):
        sub = check_substation(GridSubstation("sub1", True, False, False))
        meter = check_meter(SmartMeter("m1", False, False, False,
                                        last_read_days=200.0))
        charger = check_charger(EVChargingStation("c1", False, False,
                                                  False))
        r = score_energy_risk(sub, meter, charger, True)
        self.assertGreaterEqual(r.score, 70.0)
        self.assertEqual(r.level, "critical")


if __name__ == "__main__":
    unittest.main()
