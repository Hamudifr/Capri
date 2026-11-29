"""Tests for S44 — incident response and digital forensics."""

from __future__ import annotations

import unittest

from capri_runtime.incident_response import (
    INCIDENT_STATES,
    ContainmentAction,
    ContainmentLog,
    ForensicTimeline,
    Incident,
    IncidentError,
    PLAYBOOKS,
    playbook_for,
    severity_rank,
    severity_sla,
)


class TestSeverity(unittest.TestCase):
    def test_sla_hours(self) -> None:
        self.assertEqual(severity_sla("P1"), 1.0)
        self.assertEqual(severity_sla("P2"), 4.0)
        self.assertEqual(severity_sla("P3"), 24.0)

    def test_rank_ordering(self) -> None:
        self.assertLess(severity_rank("P1"), severity_rank("P4"))

    def test_unknown_severity(self) -> None:
        with self.assertRaises(IncidentError):
            severity_sla("P9")


class TestIncidentLifecycle(unittest.TestCase):
    def test_happy_path(self) -> None:
        incident = Incident("INC-1", "data breach", "P1", created_at=100.0)
        for state in ("TRIAGED", "CONTAINED", "ERADICATED", "RECOVERED", "CLOSED"):
            incident.advance(state, at=200.0)
            self.assertEqual(incident.state, state)
        self.assertEqual(incident.sla_hours, 1.0)

    def test_illegal_transition(self) -> None:
        incident = Incident("INC-1", "x", "P2", created_at=100.0)
        with self.assertRaises(IncidentError):
            incident.advance("RECOVERED", at=200.0)  # NEW -> RECOVERED illegal

    def test_lessons_learned_terminal(self) -> None:
        incident = Incident("INC-1", "x", "P2", state="CLOSED")
        incident.advance("LESSONS_LEARNED", at=200.0)
        with self.assertRaises(IncidentError):
            incident.advance("NEW", at=300.0)

    def test_state_set_complete(self) -> None:
        self.assertEqual(len(INCIDENT_STATES), 7)

    def test_notes(self) -> None:
        incident = Incident("INC-1", "x", "P2")
        incident.add_note("contained at 14:00")
        self.assertEqual(incident.notes, ["contained at 14:00"])


class TestPlaybooks(unittest.TestCase):
    def test_playbooks_exist(self) -> None:
        for kind in ("data_breach", "phishing", "intrusion", "ddos", "insider_threat"):
            self.assertIn(kind, PLAYBOOKS)

    def test_playbook_steps_ordered(self) -> None:
        steps = playbook_for("data_breach")
        self.assertEqual(steps[0], "confirm scope and affected data")
        self.assertIn("contain", steps[1])

    def test_unknown_type(self) -> None:
        with self.assertRaises(IncidentError):
            playbook_for("alien_attack")


class TestForensicTimeline(unittest.TestCase):
    def test_chain_valid_after_appends(self) -> None:
        timeline = ForensicTimeline()
        timeline.append(1000.0, "attacker", "connect", "from 203.0.113.5")
        timeline.append(1001.0, "attacker", "exfiltrate", "10GB")
        timeline.append(1002.0, "defender", "quarantine", "host web-1")
        self.assertTrue(timeline.chain_valid())

    def test_tamper_detected(self) -> None:
        timeline = ForensicTimeline()
        timeline.append(1000.0, "attacker", "connect")
        timeline.append(1001.0, "attacker", "exfiltrate")
        # tamper with the middle event
        timeline.events[0] = type(timeline.events[0])(
            timestamp=999.0, actor="attacker", action="connect", detail="modified"
        )
        self.assertFalse(timeline.chain_valid())

    def test_find_events(self) -> None:
        timeline = ForensicTimeline()
        timeline.append(1000.0, "alice", "login")
        timeline.append(1001.0, "bob", "login")
        timeline.append(1002.0, "alice", "logout")
        self.assertEqual(len(timeline.find_events(actor="alice")), 2)
        self.assertEqual(len(timeline.find_events(action="login")), 2)
        self.assertEqual(len(timeline.find_events(actor="alice", action="logout")), 1)

    def test_empty_timeline_valid(self) -> None:
        self.assertTrue(ForensicTimeline().chain_valid())


class TestContainment(unittest.TestCase):
    def test_record_and_query(self) -> None:
        log = ContainmentLog()
        log.record(ContainmentAction("quarantine_host", "web-1", "intrusion"))
        log.record(ContainmentAction("revoke_tokens", "alice"))
        self.assertTrue(log.has_action("quarantine_host", "web-1"))
        self.assertFalse(log.has_action("quarantine_host", "db-1"))
        self.assertIn("revoke_tokens", log.applied_kinds())


if __name__ == "__main__":
    unittest.main()
