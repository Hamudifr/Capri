"""Tests for S168 voting and election security."""

import unittest

from capri_runtime.voting_security import (
    Ballot,
    RegistrationRecord,
    VotingError,
    VotingSystem,
    check_ballot,
    check_registration,
    check_system,
    score_election_risk,
)


class TestModel(unittest.TestCase):
    def test_ballot(self):
        b = Ballot("b1", "v1", True, True, True)
        self.assertEqual(b.ballot_id, "b1")

    def test_ballot_requires_id(self):
        with self.assertRaises(VotingError):
            Ballot("", "v1", True, True, True)

    def test_system(self):
        s = VotingSystem("sys1", "paper", True, True, True)
        self.assertEqual(s.system_id, "sys1")

    def test_system_invalid_kind(self):
        with self.assertRaises(VotingError):
            VotingSystem("sys1", "blockchain", True, True, True)

    def test_registration(self):
        r = RegistrationRecord("v1", True, True, False)
        self.assertEqual(r.voter_id, "v1")


class TestBallot(unittest.TestCase):
    def test_uncast_safe(self):
        v = check_ballot(Ballot("b1", "v1", False, False, False))
        self.assertTrue(v.safe)

    def test_cast_safe(self):
        v = check_ballot(Ballot("b1", "v1", True, True, True))
        self.assertTrue(v.safe)

    def test_unencrypted(self):
        v = check_ballot(Ballot("b1", "v1", True, False, True))
        self.assertIn("ballot-unencrypted", v.reasons)

    def test_not_verifiable(self):
        v = check_ballot(Ballot("b1", "v1", True, True, False))
        self.assertIn("ballot-not-verifiable", v.reasons)


class TestSystem(unittest.TestCase):
    def test_safe(self):
        v = check_system(VotingSystem("sys1", "paper", True, True, True))
        self.assertTrue(v.safe)

    def test_not_auditable(self):
        v = check_system(VotingSystem("sys1", "evm", False, True, True))
        self.assertIn("system-not-auditable", v.reasons)

    def test_network_connected(self):
        v = check_system(VotingSystem("sys1", "evm", True, False, True))
        self.assertIn("system-network-connected", v.reasons)

    def test_unsigned(self):
        v = check_system(VotingSystem("sys1", "evm", True, True, False))
        self.assertIn("system-software-unsigned", v.reasons)

    def test_online_voting_flagged(self):
        v = check_system(VotingSystem("sys1", "online-voting", True, True,
                                      True))
        self.assertIn("online-voting-insecure", v.reasons)


class TestRegistration(unittest.TestCase):
    def test_safe(self):
        v = check_registration(RegistrationRecord("v1", True, True, False))
        self.assertTrue(v.safe)

    def test_unverified(self):
        v = check_registration(RegistrationRecord("v1", False, True, False))
        self.assertIn("registration-unverified", v.reasons)

    def test_duplicate(self):
        v = check_registration(RegistrationRecord("v1", True, False, False))
        self.assertIn("duplicate-ballot", v.reasons)


class TestRisk(unittest.TestCase):
    def _clean(self):
        sys_v = check_system(VotingSystem("sys1", "paper", True, True, True))
        reg = check_registration(RegistrationRecord("v1", True, True,
                                                    False))
        b = check_ballot(Ballot("b1", "v1", True, True, True))
        return score_election_risk(sys_v, reg, (b,), False)

    def test_clean(self):
        r = self._clean()
        self.assertLess(r.score, 20.0)
        self.assertEqual(r.level, "low")

    def test_tamper_evidence(self):
        sys_v = check_system(VotingSystem("sys1", "paper", True, True, True))
        reg = check_registration(RegistrationRecord("v1", True, True,
                                                    False))
        b = check_ballot(Ballot("b1", "v1", True, True, True))
        r = score_election_risk(sys_v, reg, (b,), True)
        self.assertIn("results-tamper-evidence", r.factors)

    def test_bad_system(self):
        sys_v = check_system(VotingSystem("sys1", "online-voting", False,
                                          False, False))
        reg = check_registration(RegistrationRecord("v1", True, True,
                                                    False))
        b = check_ballot(Ballot("b1", "v1", True, True, True))
        r = score_election_risk(sys_v, reg, (b,), False)
        self.assertIn("online-voting-insecure", r.factors)
        self.assertIn("system-not-auditable", r.factors)

    def test_bad_registration(self):
        sys_v = check_system(VotingSystem("sys1", "paper", True, True, True))
        reg = check_registration(RegistrationRecord("v1", False, False,
                                                    False))
        b = check_ballot(Ballot("b1", "v1", True, True, True))
        r = score_election_risk(sys_v, reg, (b,), False)
        self.assertIn("registration-unverified", r.factors)
        self.assertIn("duplicate-ballot", r.factors)

    def test_critical(self):
        sys_v = check_system(VotingSystem("sys1", "online-voting", False,
                                          False, False))
        reg = check_registration(RegistrationRecord("v1", False, False,
                                                    False))
        b = check_ballot(Ballot("b1", "v1", True, False, False))
        r = score_election_risk(sys_v, reg, (b,), True)
        self.assertGreaterEqual(r.score, 70.0)
        self.assertEqual(r.level, "critical")


if __name__ == "__main__":
    unittest.main()
