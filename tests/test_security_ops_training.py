"""S47 — security operations training corpus (LL-15).

Executable encoding of the second-wave cybersecurity meta-learning, in the
same form as the LL-13/LL-14 training corpora: each principle class exercises
the real primitives end-to-end, so the capability survives as tested form.

Principles (LL-15):
1. **Identity is a lifecycle** — authentication is a flow (lockout -> password
   -> second factor -> session), not a single check.
2. **Crypto must be used as a protocol** — handshakes, key exchange, and
   certificate chains have order and structure; skipping a phase breaks them.
3. **Detection is a pipeline** — events -> correlation -> alert -> response,
   with dedupe and prioritization.
4. **Response is a lifecycle** — incidents advance through ordered phases
   with evidence preserved (tamper-evident timelines).
"""

from __future__ import annotations

import unittest

from capri_runtime.auth_session import (
    BruteForceGuard,
    CredentialStore,
    PasswordPolicy,
    SessionManager,
    evaluate_password,
    login,
    totp_code,
)
from capri_runtime.crypto_protocols import (
    handshake_complete,
    dh_shared_secret,
    make_diffie_hellman,
    negotiate_cipher_suite,
)
from capri_runtime.incident_response import (
    ContainmentAction,
    ContainmentLog,
    ForensicTimeline,
    Incident,
)
from capri_runtime.security_ops import (
    AlertPipeline,
    BruteForceRule,
    LogEvent,
)
from capri_runtime.web_security import detect_injection


class Principle1IdentityIsALifecycle(unittest.TestCase):
    """Authentication is a flow: lockout -> password -> 2FA -> session."""

    def test_full_login_flow_order(self) -> None:
        store = CredentialStore()
        store.register("alice", "Str0ng-Pass-2026!")
        guard = BruteForceGuard(max_attempts=3)
        sessions = SessionManager()
        secret = bytes.fromhex("00112233445566778899aabbccddeeff")
        code = totp_code(secret, 1000.0)

        # 1. wrong password -> rejected, failure recorded
        d1 = login(store, guard, sessions, "alice", "wrong", now=1000.0)
        self.assertFalse(d1.allowed)
        # 2. wrong TOTP -> rejected even with correct password
        d2 = login(store, guard, sessions, "alice", "Str0ng-Pass-2026!",
                   totp_secret=secret, submitted_totp="000000", now=1000.0)
        self.assertFalse(d2.allowed)
        # 3. everything correct -> session issued
        d3 = login(store, guard, sessions, "alice", "Str0ng-Pass-2026!",
                   totp_secret=secret, submitted_totp=code, now=1000.0)
        self.assertTrue(d3.allowed)
        self.assertIsNotNone(d3.session)
        self.assertTrue(sessions.validate(d3.session.token, now=1000.0))

    def test_lockout_precedes_all_work(self) -> None:
        """A locked account is rejected before any credential check."""
        store = CredentialStore()
        store.register("alice", "Str0ng-Pass-2026!")
        guard = BruteForceGuard(max_attempts=2, lockout_seconds=900)
        sessions = SessionManager()
        login(store, guard, sessions, "alice", "wrong", now=1000.0)
        login(store, guard, sessions, "alice", "wrong", now=1000.0)
        decision = login(store, guard, sessions, "alice", "Str0ng-Pass-2026!", now=1000.0)
        self.assertFalse(decision.allowed)
        self.assertEqual(decision.reason, "account locked out")

    def test_weak_password_policy_blocks_registration(self) -> None:
        policy = PasswordPolicy(min_length=12, breach_words=frozenset({"qwerty"}))
        self.assertFalse(evaluate_password("qwerty-123", policy).passed)
        self.assertTrue(evaluate_password("Str0ng-Pass-2026!", policy).passed)


class Principle2CryptoIsAProtocol(unittest.TestCase):
    """Handshakes, key exchange, and chains have order — skipping breaks them."""

    def test_handshake_order_matters(self) -> None:
        complete = ["CLIENT_HELLO", "SERVER_HELLO", "CERTIFICATE",
                    "SERVER_KEY_EXCHANGE", "CLIENT_KEY_EXCHANGE",
                    "CHANGE_CIPHER_SPEC", "FINISHED"]
        self.assertTrue(handshake_complete(complete))
        # jumping from CLIENT_HELLO straight to FINISHED is illegal
        broken = ["CLIENT_HELLO", "FINISHED"]
        self.assertFalse(handshake_complete(broken))

    def test_key_exchange_both_sides_agree(self) -> None:
        """DH is only valid when both parties derive the same secret."""
        a = make_diffie_hellman(0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2F, 2)
        b = make_diffie_hellman(0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2F, 2)
        self.assertEqual(dh_shared_secret(a, b), a.shared_secret(b.public))

    def test_negotiation_picks_strongest_common(self) -> None:
        client = ["TLS_AES_128_GCM_SHA256", "RC4-SHA"]
        server = ["RC4-SHA", "TLS_AES_128_GCM_SHA256"]
        self.assertEqual(negotiate_cipher_suite(client, server), "TLS_AES_128_GCM_SHA256")


class Principle3DetectionIsAPipeline(unittest.TestCase):
    """Events -> correlation -> alert -> response, deduped and prioritized."""

    def test_brute_force_pipeline_end_to_end(self) -> None:
        pipeline = AlertPipeline(rules=[BruteForceRule(threshold=3)])
        # a real attack: repeated failed logins from one source
        for i in range(3):
            pipeline.add_event(LogEvent(
                timestamp=1000.0 + i, source="203.0.113.5",
                severity="WARNING", message="login_failed",
            ))
        alerts = pipeline.process(now=1003.0)
        self.assertEqual(len(alerts), 1)
        self.assertEqual(alerts[0].rule_name, "brute_force")
        self.assertEqual(alerts[0].severity, "CRITICAL")

    def test_alert_dedupe_same_window(self) -> None:
        pipeline = AlertPipeline(rules=[BruteForceRule(threshold=2)])
        pipeline.add_event(LogEvent(1000.0, "h", "WARNING", "login_failed"))
        pipeline.add_event(LogEvent(1001.0, "h", "WARNING", "login_failed"))
        first = pipeline.process(now=1002.0)
        second = pipeline.process(now=1002.0)  # same window
        self.assertEqual(len(first), 1)
        self.assertEqual(second, [])

    def test_injection_guard_is_first_line(self) -> None:
        """The web layer's injection guard is the first pipeline stage."""
        self.assertIn("sql_union", detect_injection("1 UNION SELECT * FROM users"))


class Principle4ResponseIsALifecycle(unittest.TestCase):
    """Incidents advance through ordered phases; evidence stays tamper-evident."""

    def test_incident_advances_and_evidence_survives(self) -> None:
        incident = Incident("INC-7", "intrusion", "P1", created_at=100.0)
        log = ContainmentLog()
        timeline = ForensicTimeline()

        # detect and record evidence before containing
        timeline.append(100.0, "attacker", "connect", "from 203.0.113.5")
        timeline.append(101.0, "attacker", "exfiltrate", "10GB")
        self.assertTrue(timeline.chain_valid())

        # containment actions, then lifecycle advances
        log.record(ContainmentAction("quarantine_host", "web-1"))
        incident.advance("TRIAGED", at=102.0)
        incident.advance("CONTAINED", at=103.0)
        timeline.append(103.0, "defender", "quarantine", "host web-1")

        self.assertEqual(incident.state, "CONTAINED")
        self.assertTrue(log.has_action("quarantine_host", "web-1"))
        self.assertTrue(timeline.chain_valid())  # evidence intact

    def test_evidence_tamper_breaks_chain(self) -> None:
        timeline = ForensicTimeline()
        timeline.append(100.0, "attacker", "connect")
        timeline.append(101.0, "attacker", "exfiltrate")
        timeline.events[0] = type(timeline.events[0])(
            timestamp=999.0, actor="attacker", action="connect", detail="edited"
        )
        self.assertFalse(timeline.chain_valid())

    def test_illegal_incident_skip(self) -> None:
        incident = Incident("INC-8", "ddos", "P2", created_at=100.0)
        with self.assertRaises(Exception):
            incident.advance("RECOVERED", at=101.0)  # NEW -> RECOVERED illegal


if __name__ == "__main__":
    unittest.main()
