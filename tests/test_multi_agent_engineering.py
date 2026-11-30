import unittest

from capri_runtime.multi_agent_engineering import (
    AgentTeam, CoordinationProtocol, MultiAgentError, MultiAgentOperation,
    check_protocol, check_team, score_multi_agent_risk,
)


def _team(**over):
    base = dict(team_id="team-1", roles_assigned=True,
                capabilities_verified=True, dependencies_mapped=True,
                redundancy_configured=True)
    base.update(over)
    return AgentTeam(**base)


def _protocol(**over):
    base = dict(protocol_id="proto-1", communication_configured=True,
                consensus_mechanism_set=True, conflict_resolution_set=True,
                termination_defined=True)
    base.update(over)
    return CoordinationProtocol(**base)


def _op(team, protocol, **over):
    base = dict(operation_id="op-1", team=team, protocol=protocol,
                shared_state_synced=True, escalation_configured=True)
    base.update(over)
    return MultiAgentOperation(**base)


class TestS237MultiAgent(unittest.TestCase):

    def test_check_team_pass(self):
        self.assertTrue(check_team(_team()).safe)

    def test_check_team_fail_roles(self):
        v = check_team(_team(roles_assigned=False))
        self.assertFalse(v.safe)
        self.assertIn("roles-unassigned", v.reasons)

    def test_check_team_fail_capabilities(self):
        v = check_team(_team(capabilities_verified=False))
        self.assertIn("capabilities-unverified", v.reasons)

    def test_check_team_fail_dependencies(self):
        v = check_team(_team(dependencies_mapped=False))
        self.assertIn("dependencies-unmapped", v.reasons)

    def test_check_team_fail_redundancy(self):
        v = check_team(_team(redundancy_configured=False))
        self.assertIn("redundancy-unconfigured", v.reasons)

    def test_check_protocol_pass(self):
        self.assertTrue(check_protocol(_protocol()).safe)

    def test_check_protocol_fail_communication(self):
        v = check_protocol(_protocol(communication_configured=False))
        self.assertFalse(v.safe)
        self.assertIn("communication-unconfigured", v.reasons)

    def test_check_protocol_fail_consensus(self):
        v = check_protocol(_protocol(consensus_mechanism_set=False))
        self.assertIn("consensus-unset", v.reasons)

    def test_check_protocol_fail_conflict(self):
        v = check_protocol(_protocol(conflict_resolution_set=False))
        self.assertIn("conflict-resolution-unset", v.reasons)

    def test_check_protocol_fail_termination(self):
        v = check_protocol(_protocol(termination_defined=False))
        self.assertIn("termination-undefined", v.reasons)

    def test_score_low_clean(self):
        risk = score_multi_agent_risk(_op(_team(), _protocol()),
                                      check_team(_team()), check_protocol(_protocol()))
        self.assertEqual(risk.level, "low")
        self.assertEqual(risk.score, 0.0)
        self.assertEqual(risk.factors, [])

    def test_score_deadlock_critical(self):
        risk = score_multi_agent_risk(_op(_team(), _protocol()),
                                      check_team(_team()), check_protocol(_protocol()),
                                      deadlock=True)
        self.assertGreater(risk.score, 0.0)
        self.assertIn("agent-deadlock", risk.factors)

    def test_score_team_reason_weight(self):
        v = check_team(_team(capabilities_verified=False))
        risk = score_multi_agent_risk(_op(_team(capabilities_verified=False), _protocol()),
                                      v, check_protocol(_protocol()))
        self.assertIn("capabilities-unverified", risk.factors)

    def test_score_protocol_reason_weight(self):
        v = check_protocol(_protocol(consensus_mechanism_set=False))
        risk = score_multi_agent_risk(_op(_team(), _protocol(consensus_mechanism_set=False)),
                                      check_team(_team()), v)
        self.assertIn("consensus-unset", risk.factors)

    def test_score_state_unsynced(self):
        risk = score_multi_agent_risk(_op(_team(), _protocol(), shared_state_synced=False),
                                      check_team(_team()), check_protocol(_protocol()))
        self.assertIn("state-unsynced", risk.factors)

    def test_score_escalation_unconfigured(self):
        risk = score_multi_agent_risk(_op(_team(), _protocol(), escalation_configured=False),
                                      check_team(_team()), check_protocol(_protocol()))
        self.assertIn("escalation-unconfigured", risk.factors)

    def test_score_capped(self):
        risk = score_multi_agent_risk(
            _op(_team(roles_assigned=False, capabilities_verified=False,
                      dependencies_mapped=False, redundancy_configured=False),
                _protocol(communication_configured=False,
                          consensus_mechanism_set=False,
                          conflict_resolution_set=False,
                          termination_defined=False),
                shared_state_synced=False, escalation_configured=False),
            check_team(_team(roles_assigned=False, capabilities_verified=False,
                             dependencies_mapped=False, redundancy_configured=False)),
            check_protocol(_protocol(communication_configured=False,
                                     consensus_mechanism_set=False,
                                     conflict_resolution_set=False,
                                     termination_defined=False)))
        self.assertEqual(risk.score, 100.0)

    def test_invalid_team_id(self):
        with self.assertRaises(MultiAgentError):
            AgentTeam(team_id="", roles_assigned=True, capabilities_verified=True,
                      dependencies_mapped=True, redundancy_configured=True)


if __name__ == "__main__":
    unittest.main()
