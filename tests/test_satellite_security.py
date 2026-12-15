"""Tests for capri_runtime.satellite_security (S126)."""

import unittest

from capri_runtime.satellite_security import (
    AccessVerdict,
    CommandVerdict,
    GroundAccess,
    LinkProfile,
    LinkVerdict,
    SatelliteSecurityError,
    Spacecraft,
    SpacecraftRisk,
    Telecommand,
    check_ground_access,
    check_link,
    check_telecommand,
    score_spacecraft_risk,
)


class TestSpacecraft(unittest.TestCase):

    def test_requires_name(self):
        with self.assertRaises(SatelliteSecurityError):
            Spacecraft("")

    def test_posture(self):
        spacecraft = Spacecraft("Sat-A", uplink_encrypted=True,
                                downlink_encrypted=True,
                                command_authenticated=True)
        self.assertTrue(spacecraft.uplink_encrypted)


class TestLink(unittest.TestCase):

    def test_protected_uplink(self):
        profile = LinkProfile("lk1", "uplink", encrypted=True,
                              authenticated=True)
        verdict: LinkVerdict = check_link(profile)
        self.assertTrue(verdict.safe)

    def test_unencrypted(self):
        profile = LinkProfile("lk1", "downlink", encrypted=False)
        verdict = check_link(profile)
        self.assertFalse(verdict.safe)
        self.assertIn("no-encryption", verdict.reasons)

    def test_uplink_requires_auth(self):
        profile = LinkProfile("lk1", "uplink", encrypted=True,
                              authenticated=False)
        verdict = check_link(profile)
        self.assertIn("uplink-not-authenticated", verdict.reasons)


class TestTelecommand(unittest.TestCase):

    def test_accepted(self):
        cmd = Telecommand("c1", 10, "hash1", authenticated=True)
        verdict: CommandVerdict = check_telecommand(
            cmd, expected_sequence=5, valid_hashes=frozenset({"hash1"}))
        self.assertTrue(verdict.accepted)
        self.assertEqual(verdict.reason, "accepted")

    def test_replay(self):
        cmd = Telecommand("c1", 5, "hash1", authenticated=True)
        verdict = check_telecommand(cmd, expected_sequence=5,
                                    valid_hashes=frozenset({"hash1"}))
        self.assertFalse(verdict.accepted)
        self.assertEqual(verdict.reason, "replay-or-stale-sequence")

    def test_unauthenticated(self):
        cmd = Telecommand("c1", 10, "hash1", authenticated=False)
        verdict = check_telecommand(cmd, expected_sequence=5,
                                    valid_hashes=frozenset({"hash1"}))
        self.assertEqual(verdict.reason, "not-authenticated")

    def test_bad_hash(self):
        cmd = Telecommand("c1", 10, "bad", authenticated=True)
        verdict = check_telecommand(cmd, expected_sequence=5,
                                    valid_hashes=frozenset({"hash1"}))
        self.assertEqual(verdict.reason, "invalid-payload-hash")


class TestGroundAccess(unittest.TestCase):

    def test_denied(self):
        access = GroundAccess("gs1", "op1", authorized=False)
        verdict: AccessVerdict = check_ground_access(access)
        self.assertFalse(verdict.allowed)
        self.assertEqual(verdict.reason, "station-not-authorized")

    def test_granted(self):
        access = GroundAccess("gs1", "op1", authorized=True)
        verdict = check_ground_access(access)
        self.assertTrue(verdict.allowed)
        self.assertEqual(verdict.reason, "access-granted")


class TestRisk(unittest.TestCase):

    def test_low_risk_hardened(self):
        spacecraft = Spacecraft(
            "Sat-A", uplink_encrypted=True, downlink_encrypted=True,
            command_authenticated=True)
        risk: SpacecraftRisk = score_spacecraft_risk(spacecraft)
        self.assertEqual(risk.level, "low")

    def test_unprotected_high(self):
        spacecraft = Spacecraft("Sat-A")
        risk = score_spacecraft_risk(spacecraft)
        self.assertGreaterEqual(risk.score, 40.0)
        self.assertEqual(risk.level, "high")

    def test_capped(self):
        spacecraft = Spacecraft("Sat-A")
        link = LinkProfile("lk1", "uplink", encrypted=False)
        risk = score_spacecraft_risk(spacecraft, link,
                                     denied_commands=5, denied_access=5)
        self.assertEqual(risk.score, 100.0)
        self.assertEqual(risk.level, "critical")


if __name__ == "__main__":
    unittest.main()
