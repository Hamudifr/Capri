"""Tests for S149 smart city security."""

import unittest

from capri_runtime.smart_city_security import (
    CitySubsystem,
    CitySensor,
    CommandVerdict,
    OpsPosture,
    SensorNetwork,
    SmartCitySecurityError,
    check_ops_posture,
    check_sensor_network,
    score_smart_city_risk,
    validate_subsystem_command,
)


class TestSubsystem(unittest.TestCase):
    def test_create(self):
        s = CitySubsystem("traffic-1", subsystem_type="traffic")
        self.assertEqual(s.name, "traffic-1")

    def test_invalid_type(self):
        with self.assertRaises(SmartCitySecurityError):
            CitySubsystem("x", subsystem_type="teleport")

    def test_invalid_criticality(self):
        with self.assertRaises(SmartCitySecurityError):
            CitySubsystem("x", criticality="extreme")


class TestSensor(unittest.TestCase):
    def test_create(self):
        s = CitySensor("s1")
        self.assertEqual(s.sensor_id, "s1")


class TestNetwork(unittest.TestCase):
    def test_safe(self):
        n = SensorNetwork("net1", join_policy="certificate",
                          encrypted=True, mesh_mode=True)
        v = check_sensor_network(n)
        self.assertTrue(v.safe)

    def test_open_join(self):
        v = check_sensor_network(SensorNetwork("net1"))
        self.assertIn("open-join-policy", v.reasons)

    def test_not_encrypted(self):
        n = SensorNetwork("net1", join_policy="approved", encrypted=False)
        v = check_sensor_network(n)
        self.assertIn("network-not-encrypted", v.reasons)


class TestCommand(unittest.TestCase):
    def test_authorized(self):
        sub = CitySubsystem("traffic-1", criticality="low")
        cmd = _cmd("c1", "traffic-1", "control", "ops")
        v = validate_subsystem_command(cmd, sub, frozenset({"ops"}))
        self.assertTrue(v.allowed)

    def test_subsystem_mismatch(self):
        sub = CitySubsystem("traffic-1")
        cmd = _cmd("c1", "lighting-1", "control", "ops")
        v = validate_subsystem_command(cmd, sub, frozenset({"ops"}))
        self.assertFalse(v.allowed)
        self.assertEqual(v.reason, "subsystem-mismatch")

    def test_critical_override(self):
        sub = CitySubsystem("traffic-1", criticality="high")
        cmd = _cmd("c1", "traffic-1", "override", "ops")
        v = validate_subsystem_command(cmd, sub, frozenset({"ops"}))
        self.assertFalse(v.allowed)
        self.assertEqual(v.reason, "critical-override-blocked")

    def test_unauthorized_caller(self):
        sub = CitySubsystem("traffic-1")
        cmd = _cmd("c1", "traffic-1", "control", "attacker")
        v = validate_subsystem_command(cmd, sub, frozenset({"ops"}))
        self.assertFalse(v.allowed)
        self.assertEqual(v.reason, "caller-not-authorized")


def _cmd(cid, sub, action, caller):
    from capri_runtime.smart_city_security import SubsystemCommand
    return SubsystemCommand(cid, sub, action=action, caller=caller)


class TestOps(unittest.TestCase):
    def test_healthy(self):
        p = OpsPosture(monitoring_active=True, failover_tested=True)
        v = check_ops_posture(p)
        self.assertTrue(v.healthy)

    def test_monitoring_off(self):
        v = check_ops_posture(OpsPosture())
        self.assertIn("monitoring-inactive", v.reasons)

    def test_failover_untested(self):
        v = check_ops_posture(
            OpsPosture(monitoring_active=True))
        self.assertIn("failover-untested", v.reasons)


class TestRisk(unittest.TestCase):
    def test_clean(self):
        sub = CitySubsystem("traffic-1", criticality="low",
                            command_port_open=False)
        net = check_sensor_network(
            SensorNetwork("net1", join_policy="certificate",
                          encrypted=True, mesh_mode=True))
        cmd = validate_subsystem_command(
            _cmd("c1", "traffic-1", "read", "ops"), sub, frozenset({"ops"}))
        ops = check_ops_posture(
            OpsPosture(monitoring_active=True, failover_tested=True))
        r = score_smart_city_risk(sub, net, cmd, ops)
        self.assertLess(r.score, 20.0)
        self.assertEqual(r.level, "low")

    def test_open_network(self):
        sub = CitySubsystem("traffic-1")
        net = check_sensor_network(SensorNetwork("net1"))
        cmd = CommandVerdict(True, "command-authorized")
        ops = check_ops_posture(
            OpsPosture(monitoring_active=True, failover_tested=True))
        r = score_smart_city_risk(sub, net, cmd, ops)
        self.assertIn("open-join-policy", r.factors)

    def test_command_denied(self):
        sub = CitySubsystem("traffic-1", criticality="high",
                            command_port_open=True)
        net = check_sensor_network(
            SensorNetwork("net1", join_policy="approved", encrypted=True))
        cmd = CommandVerdict(False, "caller-not-authorized")
        ops = check_ops_posture(
            OpsPosture(monitoring_active=True, failover_tested=True))
        r = score_smart_city_risk(sub, net, cmd, ops)
        self.assertIn("command:caller-not-authorized", r.factors)
        self.assertIn("critical-subsystem-exposed", r.factors)

    def test_ops_down(self):
        sub = CitySubsystem("traffic-1")
        net = check_sensor_network(
            SensorNetwork("net1", join_policy="approved", encrypted=True))
        cmd = CommandVerdict(True, "command-authorized")
        ops = check_ops_posture(OpsPosture())
        r = score_smart_city_risk(sub, net, cmd, ops)
        self.assertIn("monitoring-inactive", r.factors)

    def test_critical(self):
        sub = CitySubsystem("traffic-1", criticality="high",
                            command_port_open=True)
        net = check_sensor_network(SensorNetwork("net1"))
        cmd = CommandVerdict(False, "caller-not-authorized")
        ops = check_ops_posture(OpsPosture())
        r = score_smart_city_risk(sub, net, cmd, ops)
        self.assertGreaterEqual(r.score, 70.0)
        self.assertEqual(r.level, "critical")


if __name__ == "__main__":
    unittest.main()
