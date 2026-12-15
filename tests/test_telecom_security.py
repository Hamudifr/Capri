"""Tests for capri_runtime.telecom_security (S123)."""

import unittest

from capri_runtime.telecom_security import (
    NetworkElement,
    NetworkRisk,
    PrivacyVerdict,
    RoamingPartner,
    RoamingVerdict,
    SignalingMessage,
    SignalingVerdict,
    SubscriberIdentifier,
    TelecomNetwork,
    TelecomSecurityError,
    check_roaming,
    check_signaling,
    check_subscriber_privacy,
    score_network_risk,
)


class TestNetwork(unittest.TestCase):

    def test_bad_kind(self):
        with self.assertRaises(TelecomSecurityError):
            NetworkElement("x", "satellite")

    def test_network(self):
        network = TelecomNetwork("core1")
        network.add(NetworkElement("amf", "core"))
        self.assertEqual(len(network.elements), 1)


class TestSignaling(unittest.TestCase):

    def test_protected_message(self):
        msg = SignalingMessage("amf", "smf", authenticated=True,
                               integrity_protected=True)
        verdict: SignalingVerdict = check_signaling(
            msg, trusted_sources=frozenset({"amf"}))
        self.assertTrue(verdict.safe)

    def test_unprotected(self):
        msg = SignalingMessage("amf", "smf")
        verdict = check_signaling(msg, trusted_sources=frozenset({"amf"}))
        self.assertFalse(verdict.safe)
        self.assertIn("no-authentication", verdict.reasons)
        self.assertIn("no-integrity", verdict.reasons)

    def test_untrusted_source(self):
        msg = SignalingMessage("rogue", "smf", authenticated=True,
                               integrity_protected=True)
        verdict = check_signaling(msg, trusted_sources=frozenset({"amf"}))
        self.assertIn("untrusted-source", verdict.reasons)


class TestPrivacy(unittest.TestCase):

    def test_exposed_imsi(self):
        identifiers = [SubscriberIdentifier("1234567890", "imsi",
                                            exposed=True)]
        verdict: PrivacyVerdict = check_subscriber_privacy(identifiers)
        self.assertFalse(verdict.safe)
        self.assertIn("exposed:imsi", verdict.reasons)

    def test_clean(self):
        identifiers = [SubscriberIdentifier("1234567890", "imsi"),
                       SubscriberIdentifier("1010", "ip")]
        verdict = check_subscriber_privacy(identifiers)
        self.assertTrue(verdict.safe)

    def test_bad_kind(self):
        with self.assertRaises(TelecomSecurityError):
            SubscriberIdentifier("x", "mac")


class TestRoaming(unittest.TestCase):

    def test_untrusted(self):
        partner = RoamingPartner("partner-x", trusted=False)
        verdict: RoamingVerdict = check_roaming(partner)
        self.assertFalse(verdict.allowed)
        self.assertEqual(verdict.reason, "untrusted-partner")

    def test_fraud_history(self):
        partner = RoamingPartner("partner-x", trusted=True,
                                 has_fraud_incidents=True)
        verdict = check_roaming(partner)
        self.assertEqual(verdict.reason, "fraud-history")

    def test_ok(self):
        partner = RoamingPartner("partner-x", trusted=True)
        verdict = check_roaming(partner)
        self.assertTrue(verdict.allowed)
        self.assertEqual(verdict.reason, "partner-ok")


class TestNetworkRisk(unittest.TestCase):

    def test_clean_network(self):
        msg = SignalingMessage("amf", "smf", authenticated=True,
                               integrity_protected=True)
        risk: NetworkRisk = score_network_risk(
            [check_signaling(msg, frozenset({"amf"}))],
            check_subscriber_privacy([]), [RoamingPartner("p", True)])
        self.assertEqual(risk.level, "low")

    def test_risky_network(self):
        msgs = [SignalingMessage("rogue", "smf") for _ in range(3)]
        verdicts = [check_signaling(m, frozenset({"amf"}))
                    for m in msgs]
        privacy = check_subscriber_privacy(
            [SubscriberIdentifier("1", "imsi", exposed=True)])
        risk = score_network_risk(verdicts, privacy,
                                  [RoamingPartner("p", False),
                                   RoamingPartner("q", False)])
        self.assertEqual(risk.score, 100.0)
        self.assertEqual(risk.level, "critical")


if __name__ == "__main__":
    unittest.main()
