"""Tests for S159 IAM / identity federation security."""

import unittest

from capri_runtime.iam_security import (
    AuthSession,
    FederatedProvider,
    Grant,
    IAMError,
    Identity,
    MFAMethod,
    check_grant,
    check_mfa,
    check_provider,
    check_session,
    score_iam_risk,
)


class TestModel(unittest.TestCase):
    def test_identity(self):
        i = Identity("id1", "user@example.com", "admin")
        self.assertEqual(i.identity_id, "id1")

    def test_identity_requires_fields(self):
        with self.assertRaises(IAMError):
            Identity("", "user@example.com")

    def test_identity_invalid_level(self):
        with self.assertRaises(IAMError):
            Identity("id1", "u", "superuser")

    def test_provider(self):
        p = FederatedProvider("p1", "oidc", True, True, True)
        self.assertEqual(p.protocol, "oidc")

    def test_provider_invalid_protocol(self):
        with self.assertRaises(IAMError):
            FederatedProvider("p1", "cas", True, True, True)

    def test_mfa_method(self):
        m = MFAMethod("webauthn", True)
        self.assertEqual(m.method, "webauthn")

    def test_mfa_invalid(self):
        with self.assertRaises(IAMError):
            MFAMethod("smartcard", True)

    def test_session(self):
        i = Identity("id1", "u")
        s = AuthSession("s1", i, True, True)
        self.assertEqual(s.session_id, "s1")


class TestChecks(unittest.TestCase):
    def test_provider_safe(self):
        p = FederatedProvider("p1", "oidc", True, True, True)
        v = check_provider(p)
        self.assertTrue(v.safe)

    def test_provider_no_https(self):
        p = FederatedProvider("p1", "oidc", True, True, False)
        v = check_provider(p)
        self.assertIn("provider-no-https", v.reasons)

    def test_provider_metadata(self):
        p = FederatedProvider("p1", "oidc", True, False, True)
        v = check_provider(p)
        self.assertIn("metadata-not-validated", v.reasons)

    def test_provider_saml_no_metadata_flag(self):
        p = FederatedProvider("p1", "saml", True, False, True)
        v = check_provider(p)
        self.assertNotIn("metadata-not-validated", v.reasons)

    def test_provider_no_mfa_support(self):
        p = FederatedProvider("p1", "ldap", False, True, True)
        v = check_provider(p)
        self.assertIn("provider-no-mfa-support", v.reasons)

    def test_mfa_ok(self):
        v = check_mfa((MFAMethod("webauthn", True),))
        self.assertTrue(v.enforced)

    def test_mfa_empty(self):
        v = check_mfa(())
        self.assertIn("no-mfa-methods", v.reasons)

    def test_mfa_disabled(self):
        v = check_mfa((MFAMethod("totp", False),))
        self.assertIn("mfa-disabled", v.reasons)

    def test_mfa_not_verified(self):
        v = check_mfa((MFAMethod("totp", True, False),))
        self.assertIn("mfa-not-verified", v.reasons)

    def test_mfa_weak_only(self):
        v = check_mfa((MFAMethod("sms", True),))
        self.assertIn("mfa-only-weak-channels", v.reasons)

    def test_session_safe(self):
        s = AuthSession("s1", Identity("id1", "u"), True, True)
        v = check_session(s)
        self.assertTrue(v.safe)

    def test_session_no_mfa(self):
        s = AuthSession("s1", Identity("id1", "u"), False, True)
        v = check_session(s)
        self.assertIn("session-mfa-missing", v.reasons)

    def test_session_unbound(self):
        s = AuthSession("s1", Identity("id1", "u"), True, False)
        v = check_session(s)
        self.assertIn("session-unbound-device", v.reasons)

    def test_session_too_long(self):
        s = AuthSession("s1", Identity("id1", "u"), True, True,
                        max_lifetime_minutes=480.0)
        v = check_session(s)
        self.assertIn("session-lifetime-too-long", v.reasons)

    def test_grant_ok(self):
        g = Grant("g1", Identity("id1", "u"), "r1", ("read",), True)
        v = check_grant(g, frozenset({"read"}))
        self.assertTrue(v.allowed)

    def test_grant_unapproved(self):
        g = Grant("g1", Identity("id1", "u"), "r1", ("read",), False)
        v = check_grant(g, frozenset({"read"}))
        self.assertIn("grant-unapproved", v.reasons)

    def test_grant_permission_denied(self):
        g = Grant("g1", Identity("id1", "u"), "r1", ("write",), True)
        v = check_grant(g, frozenset({"read"}))
        self.assertIn("grant-permission-not-allowed", v.reasons)

    def test_grant_privileged_unapproved(self):
        g = Grant("g1", Identity("id1", "u", "admin"), "r1", ("read",),
                  False)
        v = check_grant(g, frozenset({"read"}))
        self.assertIn("privileged-grant-unapproved", v.reasons)


class TestRisk(unittest.TestCase):
    def _clean(self):
        i = Identity("id1", "u")
        prov = check_provider(FederatedProvider("p1", "oidc", True,
                                                True, True))
        mfa = check_mfa((MFAMethod("webauthn", True),))
        ses = check_session(AuthSession("s1", i, True, True))
        g = Grant("g1", i, "r1", ("read",), True)
        grant = check_grant(g, frozenset({"read"}))
        return score_iam_risk(i, prov, mfa, ses, (grant,))

    def test_clean(self):
        r = self._clean()
        self.assertLess(r.score, 20.0)
        self.assertEqual(r.level, "low")

    def test_provider_mfa_factors(self):
        i = Identity("id1", "u")
        prov = check_provider(FederatedProvider("p1", "oidc", False,
                                                False, False))
        mfa = check_mfa((MFAMethod("sms", True),))
        ses = check_session(AuthSession("s1", i, True, True))
        r = score_iam_risk(i, prov, mfa, ses, ())
        self.assertIn("provider-no-https", r.factors)
        self.assertIn("mfa-only-weak-channels", r.factors)

    def test_privileged_no_mfa_bonus(self):
        i = Identity("id1", "u", "root")
        prov = check_provider(FederatedProvider("p1", "oidc", True,
                                                True, True))
        mfa = check_mfa((MFAMethod("totp", False),))
        ses = check_session(AuthSession("s1", i, False, True))
        r = score_iam_risk(i, prov, mfa, ses, ())
        self.assertIn("privileged-no-mfa", r.factors)

    def test_critical(self):
        i = Identity("id1", "u", "root")
        prov = check_provider(FederatedProvider("p1", "oidc", False,
                                                False, False))
        mfa = check_mfa(())
        ses = check_session(AuthSession("s1", i, False, False,
                                        max_lifetime_minutes=480.0))
        g = Grant("g1", i, "r1", ("admin",), False)
        grant = check_grant(g, frozenset({"read"}))
        r = score_iam_risk(i, prov, mfa, ses, (grant,))
        self.assertGreaterEqual(r.score, 70.0)
        self.assertEqual(r.level, "critical")


if __name__ == "__main__":
    unittest.main()
