"""Tests for S142 message-queue / event-stream security."""

import unittest

from capri_runtime.message_queue_security import (
    AccessVerdict,
    MessageBroker,
    PoisonMessage,
    StreamSecurityError,
    StreamTopic,
    Subscription,
    check_dead_letter,
    check_subscription_access,
    detect_poison_message,
    score_stream_risk,
)


class TestBroker(unittest.TestCase):
    def test_create(self):
        b = MessageBroker("b1")
        self.assertEqual(b.name, "b1")

    def test_requires_name(self):
        with self.assertRaises(StreamSecurityError):
            MessageBroker("")


class TestTopic(unittest.TestCase):
    def test_valid_sensitivity(self):
        for s in ("public", "internal", "confidential"):
            t = StreamTopic("t1", sensitivity=s)
            self.assertEqual(t.sensitivity, s)

    def test_invalid_sensitivity(self):
        with self.assertRaises(StreamSecurityError):
            StreamTopic("t1", sensitivity="topsecret")


class TestSubscription(unittest.TestCase):
    def test_valid_access(self):
        for a in ("read", "write", "admin"):
            s = Subscription("c1", "t1", access_level=a)
            self.assertEqual(s.access_level, a)

    def test_invalid_access(self):
        with self.assertRaises(StreamSecurityError):
            Subscription("c1", "t1", access_level="root")


class TestAccess(unittest.TestCase):
    def test_allowed(self):
        sub = Subscription("c1", "t1")
        topic = StreamTopic("t1")
        v = check_subscription_access(sub, topic)
        self.assertTrue(v.allowed)

    def test_topic_mismatch(self):
        sub = Subscription("c1", "t2")
        topic = StreamTopic("t1")
        v = check_subscription_access(sub, topic)
        self.assertFalse(v.allowed)
        self.assertEqual(v.reason, "topic-mismatch")


class TestPoison(unittest.TestCase):
    def test_poisoned(self):
        m = PoisonMessage("m1", "t1", attempts=5, max_attempts=3)
        v = detect_poison_message(m)
        self.assertTrue(v.poisoned)
        self.assertIn("retry-limit-exceeded", v.reasons)

    def test_ok(self):
        m = PoisonMessage("m1", "t1", attempts=2, max_attempts=3)
        v = detect_poison_message(m)
        self.assertFalse(v.poisoned)


class TestDeadLetter(unittest.TestCase):
    def test_healthy(self):
        v = check_dead_letter(StreamTopic("t1"), dead_letter_size=0)
        self.assertTrue(v.resolvable)

    def test_backlog(self):
        v = check_dead_letter(StreamTopic("t1"), dead_letter_size=150)
        self.assertFalse(v.resolvable)
        self.assertIn("dead-letter-backlog", v.reasons)

    def test_uninspected(self):
        v = check_dead_letter(StreamTopic("t1"), dead_letter_size=10)
        self.assertIn("dead-letter-uninspected", v.reasons)


class TestRisk(unittest.TestCase):
    def _clean(self):
        broker = MessageBroker("b1", encrypted_at_rest=True,
                               encrypted_in_transit=True,
                               acl_enforced=True)
        topic = StreamTopic("t1")
        sub = Subscription("c1", "t1")
        access = check_subscription_access(sub, topic)
        poison = detect_poison_message(PoisonMessage("m1", "t1", 1, 3))
        dl = check_dead_letter(topic)
        return broker, access, poison, dl, topic

    def test_clean(self):
        broker, access, poison, dl, topic = self._clean()
        r = score_stream_risk(broker, access, poison, dl, topic)
        self.assertLess(r.score, 20.0)
        self.assertEqual(r.level, "low")

    def test_broker_posture(self):
        broker, access, poison, dl, topic = self._clean()
        broker.encrypted_at_rest = False
        broker.encrypted_in_transit = False
        broker.acl_enforced = False
        r = score_stream_risk(broker, access, poison, dl, topic)
        self.assertIn("broker-not-encrypted-at-rest", r.factors)
        self.assertIn("broker-acl-not-enforced", r.factors)

    def test_access_denied(self):
        broker, access, poison, dl, topic = self._clean()
        access = AccessVerdict(False, "topic-mismatch")
        r = score_stream_risk(broker, access, poison, dl, topic)
        self.assertIn("access:topic-mismatch", r.factors)

    def test_poison_boost(self):
        broker, access, poison, dl, topic = self._clean()
        poison = detect_poison_message(PoisonMessage("m1", "t1", 5, 3))
        r = score_stream_risk(broker, access, poison, dl, topic)
        self.assertIn("retry-limit-exceeded", r.factors)

    def test_confidential_retention(self):
        broker, access, poison, dl, topic = self._clean()
        topic = StreamTopic("t1", sensitivity="confidential",
                            retention_hours=1000.0)
        access = check_subscription_access(Subscription("c1", "t1"), topic)
        r = score_stream_risk(broker, access, poison, dl, topic)
        self.assertIn("confidential-retention-excessive", r.factors)

    def test_critical(self):
        broker = MessageBroker("b1", encrypted_at_rest=False,
                               encrypted_in_transit=False,
                               acl_enforced=False)
        topic = StreamTopic("t1")
        access = AccessVerdict(False, "access-below-requirement")
        poison = detect_poison_message(PoisonMessage("m1", "t1", 9, 3))
        dl = check_dead_letter(topic, dead_letter_size=200)
        r = score_stream_risk(broker, access, poison, dl, topic)
        self.assertGreaterEqual(r.score, 70.0)
        self.assertEqual(r.level, "critical")


if __name__ == "__main__":
    unittest.main()
