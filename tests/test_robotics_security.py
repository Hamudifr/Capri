"""Tests for S148 robotics security."""

import unittest

from capri_runtime.robotics_security import (
    ControlLink,
    Robot,
    RobotCommand,
    RoboticsSecurityError,
    SafetyPosture,
    check_control_link,
    check_firmware,
    check_safety_posture,
    score_robotics_risk,
    validate_command,
)


class TestRobot(unittest.TestCase):
    def test_create(self):
        r = Robot("r1")
        self.assertEqual(r.robot_id, "r1")

    def test_requires_id(self):
        with self.assertRaises(RoboticsSecurityError):
            Robot("")

    def test_invalid_kind(self):
        with self.assertRaises(RoboticsSecurityError):
            Robot("r1", kind="humanoid-2099")


class TestCommand(unittest.TestCase):
    def test_valid(self):
        r = Robot("r1")
        c = RobotCommand("c1", "r1", command="move")
        v = validate_command(c, r)
        self.assertTrue(v.valid)

    def test_robot_mismatch(self):
        r = Robot("r1")
        c = RobotCommand("c1", "r2")
        v = validate_command(c, r)
        self.assertIn("robot-mismatch", v.reasons)

    def test_unauthorized(self):
        r = Robot("r1", authorized=False)
        c = RobotCommand("c1", "r1")
        v = validate_command(c, r)
        self.assertIn("robot-unauthorized", v.reasons)

    def test_invalid_command(self):
        with self.assertRaises(RoboticsSecurityError):
            RobotCommand("c1", "r1", command="self-destruct")


class TestLink(unittest.TestCase):
    def test_safe(self):
        l = ControlLink("l1", "r1", encrypted=True, authenticated=True,
                        latency_ms=10.0)
        v = check_control_link(l)
        self.assertTrue(v.safe)

    def test_unencrypted(self):
        v = check_control_link(ControlLink("l1", "r1"))
        self.assertIn("link-not-encrypted", v.reasons)

    def test_unauth(self):
        v = check_control_link(ControlLink("l1", "r1", encrypted=True))
        self.assertIn("link-not-authenticated", v.reasons)

    def test_high_latency(self):
        v = check_control_link(ControlLink("l1", "r1", encrypted=True,
                                           authenticated=True,
                                           latency_ms=900.0))
        self.assertIn("link-high-latency", v.reasons)


class TestSafety(unittest.TestCase):
    def test_safe(self):
        s = SafetyPosture(interlocks_enabled=True, safe_stop_available=True,
                          estop_verified=True)
        v = check_safety_posture(s)
        self.assertTrue(v.safe)

    def test_interlocks_off(self):
        v = check_safety_posture(SafetyPosture())
        self.assertIn("interlocks-disabled", v.reasons)

    def test_no_safe_stop(self):
        v = check_safety_posture(
            SafetyPosture(interlocks_enabled=True, estop_verified=True))
        self.assertIn("safe-stop-unavailable", v.reasons)


class TestFirmware(unittest.TestCase):
    def test_current(self):
        r = Robot("r1", firmware_version="1.2")
        v = check_firmware(r, min_version="1.1")
        self.assertTrue(v.current)

    def test_outdated(self):
        r = Robot("r1", firmware_version="1.0")
        v = check_firmware(r, min_version="1.1")
        self.assertFalse(v.current)
        self.assertIn("firmware-outdated", v.reasons)

    def test_invalid_version(self):
        r = Robot("r1", firmware_version="beta")
        v = check_firmware(r, min_version="1.1")
        self.assertFalse(v.current)


class TestRisk(unittest.TestCase):
    def test_clean(self):
        r = Robot("r1", firmware_version="2.0")
        cmd = validate_command(RobotCommand("c1", "r1"), r)
        link = check_control_link(
            ControlLink("l1", "r1", encrypted=True, authenticated=True,
                        latency_ms=10.0))
        safety = check_safety_posture(
            SafetyPosture(interlocks_enabled=True, safe_stop_available=True,
                          estop_verified=True))
        firmware = check_firmware(r, min_version="1.1")
        score = score_robotics_risk(r, cmd, link, safety, firmware)
        self.assertLess(score.score, 20.0)
        self.assertEqual(score.level, "low")

    def test_bad_command(self):
        r = Robot("r1", firmware_version="2.0")
        cmd = validate_command(RobotCommand("c1", "r2"), r)
        link = check_control_link(
            ControlLink("l1", "r1", encrypted=True, authenticated=True,
                        latency_ms=10.0))
        safety = check_safety_posture(
            SafetyPosture(interlocks_enabled=True, safe_stop_available=True,
                          estop_verified=True))
        firmware = check_firmware(r, min_version="1.1")
        score = score_robotics_risk(r, cmd, link, safety, firmware)
        self.assertIn("robot-mismatch", score.factors)

    def test_bad_link(self):
        r = Robot("r1", firmware_version="2.0")
        cmd = validate_command(RobotCommand("c1", "r1"), r)
        link = check_control_link(ControlLink("l1", "r1"))
        safety = check_safety_posture(
            SafetyPosture(interlocks_enabled=True, safe_stop_available=True,
                          estop_verified=True))
        firmware = check_firmware(r, min_version="1.1")
        score = score_robotics_risk(r, cmd, link, safety, firmware)
        self.assertIn("link-not-encrypted", score.factors)

    def test_outdated_firmware(self):
        r = Robot("r1", firmware_version="1.0")
        cmd = validate_command(RobotCommand("c1", "r1"), r)
        link = check_control_link(
            ControlLink("l1", "r1", encrypted=True, authenticated=True,
                        latency_ms=10.0))
        safety = check_safety_posture(
            SafetyPosture(interlocks_enabled=True, safe_stop_available=True,
                          estop_verified=True))
        firmware = check_firmware(r, min_version="2.0")
        score = score_robotics_risk(r, cmd, link, safety, firmware)
        self.assertIn("firmware-outdated", score.factors)

    def test_critical(self):
        r = Robot("r1", firmware_version="1.0")
        cmd = validate_command(RobotCommand("c1", "r1"), r)
        link = check_control_link(ControlLink("l1", "r1"))
        safety = check_safety_posture(SafetyPosture())
        firmware = check_firmware(r, min_version="2.0")
        score = score_robotics_risk(r, cmd, link, safety, firmware)
        self.assertGreaterEqual(score.score, 70.0)
        self.assertEqual(score.level, "critical")


if __name__ == "__main__":
    unittest.main()
