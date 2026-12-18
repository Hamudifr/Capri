"""Tests for S42 — authentication and session security."""

from __future__ import annotations

import unittest

from capri_runtime.auth_session import (
    AuthSecurityError,
    BruteForceGuard,
    CredentialStore,
    PasswordPolicy,
    SessionManager,
    evaluate_password,
    login,
    totp_code,
    verify_totp,
)


class TestPasswordPolicy(unittest.TestCase):
    def test_strong_password_passes(self) -> None:
        policy = PasswordPolicy(min_length=12, breach_words=frozenset({"password"}))
        report = evaluate_password("Correct-Pass-2026!", policy)
        self.assertTrue(report.passed)
        self.assertEqual(report.failures, [])
        self.assertGreater(report.score, 0)

    def test_short_password_fails(self) -> None:
        policy = PasswordPolicy(min_length=12)
        report = evaluate_password("Ab1!", policy)
        self.assertFalse(report.passed)
        self.assertIn("length < 12", report.failures)

    def test_complexity_failures(self) -> None:
        policy = PasswordPolicy(min_length=8, require_digit=True, require_symbol=True)
        report = evaluate_password("alllowercase", policy)
        self.assertFalse(report.passed)
        self.assertIn("missing digit", report.failures)
        self.assertIn("missing symbol", report.failures)

    def test_breach_word_detected(self) -> None:
        policy = PasswordPolicy(min_length=8, breach_words=frozenset({"qwerty"}))
        report = evaluate_password("Xqwerty-2026!", policy)
        self.assertFalse(report.passed)
        self.assertTrue(any("breach word" in f for f in report.failures))


class TestBruteForceGuard(unittest.TestCase):
    def test_lockout_after_threshold(self) -> None:
        guard = BruteForceGuard(max_attempts=3, window_seconds=300, lockout_seconds=900)
        for _ in range(3):
            guard.record_failure("alice", now=1000.0)
        self.assertTrue(guard.is_locked("alice", now=1000.0))

    def test_success_clears_history(self) -> None:
        guard = BruteForceGuard(max_attempts=3)
        guard.record_failure("alice", now=1000.0)
        guard.record_success("alice")
        guard.record_failure("alice", now=1000.0)
        guard.record_failure("alice", now=1000.0)
        self.assertFalse(guard.is_locked("alice", now=1000.0))  # only 2 recent

    def test_lockout_expires(self) -> None:
        guard = BruteForceGuard(max_attempts=2, lockout_seconds=100)
        guard.record_failure("alice", now=1000.0)
        guard.record_failure("alice", now=1000.0)
        self.assertTrue(guard.is_locked("alice", now=1000.0))
        self.assertFalse(guard.is_locked("alice", now=1101.0))

    def test_remaining_attempts(self) -> None:
        guard = BruteForceGuard(max_attempts=5)
        guard.record_failure("alice", now=1000.0)
        self.assertEqual(guard.remaining_attempts("alice", now=1000.0), 4)

    def test_old_failures_fall_out_of_window(self) -> None:
        guard = BruteForceGuard(max_attempts=3, window_seconds=300)
        guard.record_failure("alice", now=1000.0)
        self.assertFalse(guard.is_locked("alice", now=1400.0))  # outside window


class TestSessions(unittest.TestCase):
    def test_create_and_validate(self) -> None:
        sessions = SessionManager(ttl_seconds=3600)
        token = sessions.create_session("alice", now=1000.0)
        self.assertTrue(sessions.validate(token.token, now=1000.0))
        self.assertFalse(sessions.validate("bogus", now=1000.0))

    def test_expiry(self) -> None:
        sessions = SessionManager(ttl_seconds=3600)
        token = sessions.create_session("alice", now=1000.0)
        self.assertFalse(sessions.validate(token.token, now=4601.0))

    def test_revoke(self) -> None:
        sessions = SessionManager()
        token = sessions.create_session("alice", now=1000.0)
        self.assertTrue(sessions.revoke(token.token))
        self.assertFalse(sessions.validate(token.token, now=1000.0))
        self.assertFalse(sessions.revoke(token.token))  # already revoked

    def test_regeneration_anti_fixation(self) -> None:
        sessions = SessionManager()
        token = sessions.create_session("alice", now=1000.0)
        fresh = sessions.regenerate(token.token, now=1000.0)
        self.assertNotEqual(fresh.token, token.token)
        self.assertFalse(sessions.validate(token.token, now=1000.0))  # old dead
        self.assertTrue(sessions.validate(fresh.token, now=1000.0))

    def test_session_limit(self) -> None:
        sessions = SessionManager(max_sessions=2)
        first = sessions.create_session("alice", now=1000.0)
        sessions.create_session("alice", now=1001.0)
        third = sessions.create_session("alice", now=1002.0)
        # oldest evicted
        self.assertFalse(sessions.validate(first.token, now=1002.0))
        self.assertTrue(sessions.validate(third.token, now=1002.0))
        self.assertEqual(len(sessions.active_sessions("alice", now=1002.0)), 2)

    def test_regenerate_unknown_token(self) -> None:
        sessions = SessionManager()
        with self.assertRaises(AuthSecurityError):
            sessions.regenerate("nope")


class TestTOTP(unittest.TestCase):
    SECRET = bytes.fromhex("1234567890abcdef1234567890abcdef")

    def test_code_is_six_digits(self) -> None:
        code = totp_code(self.SECRET, 1000.0)
        self.assertEqual(len(code), 6)
        self.assertTrue(code.isdigit())

    def test_code_stable_within_step(self) -> None:
        self.assertEqual(totp_code(self.SECRET, 1000.0), totp_code(self.SECRET, 1010.0))
        # different step
        self.assertNotEqual(totp_code(self.SECRET, 1000.0), totp_code(self.SECRET, 1035.0))

    def test_verify_with_window(self) -> None:
        code = totp_code(self.SECRET, 1000.0)
        self.assertTrue(verify_totp(self.SECRET, code, timestamp=1000.0, window=1))
        # skew of one step still verifies
        self.assertTrue(verify_totp(self.SECRET, code, timestamp=1030.0, window=1))
        # way off fails
        self.assertFalse(verify_totp(self.SECRET, code, timestamp=2000.0, window=1))


class TestLoginFlow(unittest.TestCase):
    def _store(self) -> CredentialStore:
        store = CredentialStore()
        store.register("alice", "Str0ng-Pass-2026!")
        return store

    def test_successful_login(self) -> None:
        store = self._store()
        guard = BruteForceGuard()
        sessions = SessionManager()
        decision = login(store, guard, sessions, "alice", "Str0ng-Pass-2026!")
        self.assertTrue(decision.allowed)
        self.assertIsNotNone(decision.session)

    def test_wrong_password_fails_and_records(self) -> None:
        store = self._store()
        guard = BruteForceGuard()
        sessions = SessionManager()
        decision = login(store, guard, sessions, "alice", "wrong")
        self.assertFalse(decision.allowed)
        self.assertEqual(decision.reason, "invalid credentials")

    def test_lockout_blocks_login(self) -> None:
        store = self._store()
        guard = BruteForceGuard(max_attempts=2, lockout_seconds=900)
        sessions = SessionManager()
        login(store, guard, sessions, "alice", "wrong")
        login(store, guard, sessions, "alice", "wrong")
        decision = login(store, guard, sessions, "alice", "Str0ng-Pass-2026!")
        self.assertFalse(decision.allowed)
        self.assertEqual(decision.reason, "account locked out")

    def test_totp_required_flow(self) -> None:
        store = self._store()
        guard = BruteForceGuard()
        sessions = SessionManager()
        secret = bytes.fromhex("00112233445566778899aabbccddeeff")
        code = totp_code(secret, 1000.0)
        # wrong TOTP -> fails
        decision = login(store, guard, sessions, "alice", "Str0ng-Pass-2026!",
                         totp_secret=secret, submitted_totp="000000", now=1000.0)
        self.assertFalse(decision.allowed)
        self.assertEqual(decision.reason, "invalid TOTP")
        # missing TOTP -> fails
        decision = login(store, guard, sessions, "alice", "Str0ng-Pass-2026!",
                         totp_secret=secret, now=1000.0)
        self.assertFalse(decision.allowed)
        # correct TOTP -> succeeds
        decision = login(store, guard, sessions, "alice", "Str0ng-Pass-2026!",
                         totp_secret=secret, submitted_totp=code, now=1000.0)
        self.assertTrue(decision.allowed)
        self.assertIsNotNone(decision.session)


if __name__ == "__main__":
    unittest.main()
