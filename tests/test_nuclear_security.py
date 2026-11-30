"""Tests for S169 nuclear and radiation security."""

import unittest

from capri_runtime.nuclear_security import (
    MaterialRecord,
    NuclearError,
    RadiationMonitor,
    ReactorSystem,
    check_material,
    check_radiation_monitor,
    check_reactor,
    score_nuclear_risk,
)


class TestModel(unittest.TestCase):
    def test_reactor(self):
        r = ReactorSystem("r1", True, True, True, True)
        self.assertEqual(r.reactor_id, "r1")

    def test_reactor_requires_id(self):
        with self.assertRaises(NuclearError):
            ReactorSystem("", True, True, True, True)

    def test_material(self):
        m = MaterialRecord("mat1", "special-nuclear", True, True, True)
        self.assertEqual(m.material_id, "mat1")

    def test_material_invalid_category(self):
        with self.assertRaises(NuclearError):
            MaterialRecord("mat1", "gold", True, True, True)

    def test_monitor(self):
        mon = RadiationMonitor("mon1", True, True, True)
        self.assertEqual(mon.monitor_id, "mon1")


class TestReactor(unittest.TestCase):
    def test_safe(self):
        r = ReactorSystem("r1", True, True, True, True)
        v = check_reactor(r)
        self.assertTrue(v.safe)

    def test_control_unencrypted(self):
        r = ReactorSystem("r1", False, True, True, True)
        v = check_reactor(r)
        self.assertIn("reactor-control-unencrypted", v.reasons)

    def test_control_unauthenticated(self):
        r = ReactorSystem("r1", True, False, True, True)
        v = check_reactor(r)
        self.assertIn("reactor-control-unauthenticated", v.reasons)

    def test_fail_safe_disabled(self):
        r = ReactorSystem("r1", True, True, False, True)
        v = check_reactor(r)
        self.assertIn("fail-safe-disabled", v.reasons)

    def test_not_isolated(self):
        r = ReactorSystem("r1", True, True, True, False)
        v = check_reactor(r)
        self.assertIn("safety-systems-not-isolated", v.reasons)


class TestMaterial(unittest.TestCase):
    def test_safe(self):
        m = MaterialRecord("mat1", "special-nuclear", True, True, True)
        v = check_material(m)
        self.assertTrue(v.safe)

    def test_unaccounted(self):
        v = check_material(MaterialRecord("mat1", "special-nuclear", False,
                                          True, True))
        self.assertIn("material-unaccounted", v.reasons)

    def test_custody_unverified(self):
        v = check_material(MaterialRecord("mat1", "special-nuclear", True,
                                          False, True))
        self.assertIn("custody-chain-unverified", v.reasons)

    def test_inventory_mismatch(self):
        v = check_material(MaterialRecord("mat1", "special-nuclear", True,
                                          True, False))
        self.assertIn("inventory-mismatch", v.reasons)


class TestRadiation(unittest.TestCase):
    def test_safe(self):
        mon = RadiationMonitor("mon1", True, True, True)
        v = check_radiation_monitor(mon)
        self.assertTrue(v.safe)

    def test_uncalibrated(self):
        v = check_radiation_monitor(RadiationMonitor("mon1", False, True,
                                                     True))
        self.assertIn("monitor-uncalibrated", v.reasons)

    def test_unencrypted_reporting(self):
        v = check_radiation_monitor(RadiationMonitor("mon1", True, False,
                                                     True))
        self.assertIn("monitor-reporting-unencrypted", v.reasons)

    def test_alarm_disabled(self):
        v = check_radiation_monitor(RadiationMonitor("mon1", True, True,
                                                     False))
        self.assertIn("monitor-alarm-disabled", v.reasons)

    def test_stale_reading(self):
        v = check_radiation_monitor(RadiationMonitor("mon1", True, True,
                                                     True, reading_stale=True))
        self.assertIn("monitor-reading-stale", v.reasons)


class TestRisk(unittest.TestCase):
    def _clean(self):
        r = check_reactor(ReactorSystem("r1", True, True, True, True))
        m = check_material(MaterialRecord("mat1", "regulated", True, True,
                                          True))
        mon = check_radiation_monitor(RadiationMonitor("mon1", True, True,
                                                       True))
        return score_nuclear_risk(r, m, mon)

    def test_clean(self):
        r = self._clean()
        self.assertLess(r.score, 20.0)
        self.assertEqual(r.level, "low")

    def test_reactor_factor(self):
        r = check_reactor(ReactorSystem("r1", False, False, False, False))
        m = check_material(MaterialRecord("mat1", "regulated", True, True,
                                          True))
        mon = check_radiation_monitor(RadiationMonitor("mon1", True, True,
                                                       True))
        risk = score_nuclear_risk(r, m, mon)
        self.assertIn("reactor-control-unencrypted", risk.factors)
        self.assertIn("fail-safe-disabled", risk.factors)

    def test_material_factor(self):
        r = check_reactor(ReactorSystem("r1", True, True, True, True))
        m = check_material(MaterialRecord("mat1", "special-nuclear", False,
                                          False, False))
        mon = check_radiation_monitor(RadiationMonitor("mon1", True, True,
                                                       True))
        risk = score_nuclear_risk(r, m, mon)
        self.assertIn("material-unaccounted", risk.factors)

    def test_critical(self):
        r = check_reactor(ReactorSystem("r1", False, False, False, False))
        m = check_material(MaterialRecord("mat1", "special-nuclear", False,
                                          False, False))
        mon = check_radiation_monitor(RadiationMonitor("mon1", False, False,
                                                       False,
                                                       reading_stale=True))
        risk = score_nuclear_risk(r, m, mon)
        self.assertGreaterEqual(risk.score, 70.0)
        self.assertEqual(risk.level, "critical")


if __name__ == "__main__":
    unittest.main()
