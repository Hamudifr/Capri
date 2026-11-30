"""Tests for S146 VoIP / SIP security."""

import unittest

from capri_runtime.voip_security import (
    SIPIdentity,
    SIPMessage,
    VoIPSecurityError,
    check_media_posture,
    check_registration,
    score_voip_risk,
    validate_call,
    validate_sip_message,
)


class TestSIPIdentity(unittest.TestCase):
    def test_create(self):
        s = SIPIdentity("sip:alice@example.com")
        self.assertEqual(s.domain, "example.com")

    def test_invalid_uri(self):
        with self.assertRaises(VoIPSecurityError):
            SIPIdentity("alice@example.com")


class TestMessage(unittest.TestCase):
    def test_valid(self):
        m = SIPMessage(method="INVITE", call_id="c1",
                       from_uri="sip:a@x", to_uri="sip:b@x")
        v = validate_sip_message(m)
        self.assertTrue(v.valid)

    def test_unknown_method(self):
        m = SIPMessage(method="OPTIONS")
        v = validate_sip_message(m)
        self.assertIn("unknown-method", v.reasons)

    def test_missing_call_id(self):
        m = SIPMessage(call_id="")
        v = validate_sip_message(m)
        self.assertIn("missing-call-id", v.reasons)

    def test_missing_from(self):
        m = SIPMessage(from_uri="")
        v = validate_sip_message(m)
        self.assertIn("missing-from", v.reasons)


class TestRegistration(unittest.TestCase):
    def test_authenticated(self):
        s = SIPIdentity("sip:a@x", password_hash="h")
        v = check_registration(s)
        self.assertTrue(v.authenticated)

    def test_no_credentials(self):
        s = SIPIdentity("sip:a@x")
        v = check_registration(s, auth_required=True)
        self.assertFalse(v.authenticated)
        self.assertIn("no-registration-credentials", v.reasons)

    def test_hijack(self):
        s = SIPIdentity("sip:a@x", password_hash="h")
        v = check_registration(s, registered_by="sip:evil@x")
        self.assertTrue(v.hijacked)
        self.assertIn("registration-hijack", v.reasons)


class TestCall(unittest.TestCase):
    def test_valid_call(self):
        invite = SIPMessage(method="INVITE", call_id="c1",
                            from_uri="sip:a@x", to_uri="sip:b@x")
        bye = SIPMessage(method="BYE", call_id="c1",
                         from_uri="sip:b@x", to_uri="sip:a@x")
        v = validate_call(invite, bye)
        self.assertTrue(v.valid)

    def test_call_id_mismatch(self):
        invite = SIPMessage(method="INVITE", call_id="c1",
                            from_uri="sip:a@x", to_uri="sip:b@x")
        bye = SIPMessage(method="BYE", call_id="c2",
                         from_uri="sip:b@x", to_uri="sip:a@x")
        v = validate_call(invite, bye)
        self.assertIn("call-id-mismatch", v.reasons)

    def test_no_bye(self):
        invite = SIPMessage(method="INVITE", call_id="c1",
                            from_uri="sip:a@x", to_uri="sip:b@x")
        v = validate_call(invite, None)
        self.assertTrue(v.valid)


class TestMedia(unittest.TestCase):
    def test_safe(self):
        v = check_media_posture(srtp_enabled=True, dtls_enabled=True)
        self.assertTrue(v.safe)

    def test_unencrypted(self):
        v = check_media_posture()
        self.assertIn("media-not-encrypted", v.reasons)

    def test_no_dtls(self):
        v = check_media_posture(srtp_enabled=True)
        self.assertIn("media-no-dtls", v.reasons)


class TestRisk(unittest.TestCase):
    def test_clean(self):
        msg = validate_sip_message(SIPMessage(call_id="c1",
                                              from_uri="sip:a@x",
                                              to_uri="sip:b@x"))
        reg = check_registration(
            SIPIdentity("sip:a@x", password_hash="h"))
        call = validate_call(
            SIPMessage(method="INVITE", call_id="c1",
                       from_uri="sip:a@x", to_uri="sip:b@x"), None)
        media = check_media_posture(srtp_enabled=True, dtls_enabled=True)
        r = score_voip_risk(msg, reg, call, media)
        self.assertLess(r.score, 20.0)
        self.assertEqual(r.level, "low")

    def test_bad_message(self):
        msg = validate_sip_message(SIPMessage(method="OPTIONS"))
        reg = check_registration(
            SIPIdentity("sip:a@x", password_hash="h"))
        call = validate_call(
            SIPMessage(call_id="c1", from_uri="sip:a@x",
                       to_uri="sip:b@x"), None)
        media = check_media_posture(srtp_enabled=True, dtls_enabled=True)
        r = score_voip_risk(msg, reg, call, media)
        self.assertIn("unknown-method", r.factors)

    def test_hijack_critical(self):
        msg = validate_sip_message(SIPMessage(call_id="c1",
                                              from_uri="sip:a@x",
                                              to_uri="sip:b@x"))
        reg = check_registration(SIPIdentity("sip:a@x"),
                                 registered_by="sip:evil@x")
        call = validate_call(
            SIPMessage(call_id="c1", from_uri="sip:a@x",
                       to_uri="sip:b@x"), None)
        media = check_media_posture()
        r = score_voip_risk(msg, reg, call, media)
        self.assertGreaterEqual(r.score, 70.0)
        self.assertEqual(r.level, "critical")


if __name__ == "__main__":
    unittest.main()
