"""Tests for S98 — network access control."""

from __future__ import annotations

import unittest

from capri_runtime.network_access_control import (
    AccessSession,
    Device,
    DevicePosture,
    NACDecision,
    NACEngine,
    NACError,
    NACSessionManager,
    PostureSignal,
    Segment,
    SegmentPolicy,
)


def make_posture(device: Device, passed: int = 3, total: int = 4
                 ) -> DevicePosture:
    posture = DevicePosture(device)
    for i in range(total):
        posture.add(PostureSignal(f"signal-{i}", passed=i < passed))
    return posture


class TestPosture(unittest.TestCase):
    def test_score(self) -> None:
        posture = make_posture(Device("d1"), passed=3, total=4)
        self.assertEqual(posture.score, 75.0)

    def test_failed_signals(self) -> None:
        posture = make_posture(Device("d1"), passed=2, total=4)
        self.assertEqual(len(posture.failed_signals()), 2)


class TestNACEngine(unittest.TestCase):
    def _engine(self, min_posture: float = 60.0) -> NACEngine:
        engine = NACEngine()
        engine.add_segment(SegmentPolicy(
            Segment("corp"), min_posture=min_posture,
            allowed_types=frozenset({"workstation", "server"})))
        return engine

    def test_allow(self) -> None:
        engine = self._engine()
        decision: NACDecision = engine.evaluate(
            make_posture(Device("d1"), 4, 4), "corp")
        self.assertTrue(decision.allowed)
        self.assertEqual(decision.action, "allow")

    def test_deny_low_posture(self) -> None:
        engine = self._engine(min_posture=80.0)
        decision = engine.evaluate(make_posture(Device("d1"), 1, 4), "corp")
        self.assertFalse(decision.allowed)
        self.assertEqual(decision.action, "deny")

    def test_quarantine_borderline(self) -> None:
        engine = self._engine(min_posture=80.0)
        # Score 62.5 -> within 20 of 80 -> quarantine.
        decision = engine.evaluate(make_posture(Device("d1"), 3, 4), "corp")
        self.assertEqual(decision.action, "quarantine")

    def test_type_blocked(self) -> None:
        engine = self._engine()
        decision = engine.evaluate(
            make_posture(Device("d1", type="iot"), 4, 4), "corp")
        self.assertEqual(decision.action, "deny")

    def test_unknown_segment(self) -> None:
        engine = self._engine()
        decision = engine.evaluate(make_posture(Device("d1"), 4, 4), "nope")
        self.assertEqual(decision.reason, "unknown-segment:nope")


class TestSessions(unittest.TestCase):
    def test_admit_and_revoke(self) -> None:
        manager = NACSessionManager()
        session: AccessSession | None = manager.admit(
            NACDecision(True, "allow", "ok"), Device("d1"), "corp")
        self.assertIsNotNone(session)
        assert session is not None
        self.assertTrue(session.is_active())
        manager.revoke(session.session_id)
        self.assertFalse(session.is_active())

    def test_quarantine_not_admitted(self) -> None:
        manager = NACSessionManager()
        session = manager.admit(
            NACDecision(False, "quarantine", "borderline"),
            Device("d1"), "corp")
        self.assertIsNone(session)

    def test_revoke_device(self) -> None:
        manager = NACSessionManager()
        for _ in range(3):
            manager.admit(NACDecision(True, "allow", "ok"),
                          Device("d1"), "corp")
        self.assertEqual(len(manager.active_sessions()), 3)
        count = manager.revoke_device("d1")
        self.assertEqual(count, 3)
        self.assertEqual(manager.active_sessions(), [])

    def test_revoke_unknown(self) -> None:
        manager = NACSessionManager()
        self.assertFalse(manager.revoke("nope"))


if __name__ == "__main__":
    unittest.main()
