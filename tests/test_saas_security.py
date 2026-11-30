"""Tests for capri_runtime.saas_security (S129)."""

import unittest

from capri_runtime.saas_security import (
    AppPosture,
    SaaSApp,
    SaaSInventory,
    SaaSRisk,
    SaaSSecurityError,
    ShadowSaaSVerdict,
    TenantVerdict,
    check_residency,
    check_tenant_isolation,
    detect_shadow_saas,
    evaluate_app_posture,
    score_saas_risk,
)


class TestApps(unittest.TestCase):

    def test_bad_data_class(self):
        with self.assertRaises(SaaSSecurityError):
            SaaSApp("x", data_class="top-secret")

    def test_inventory(self):
        inventory = SaaSInventory()
        inventory.add(SaaSApp("crm"))
        self.assertEqual(inventory.get("crm").name, "crm")


class TestIsolation(unittest.TestCase):

    def test_same_tenant(self):
        verdict: TenantVerdict = check_tenant_isolation("t1", "t1")
        self.assertTrue(verdict.isolated)
        self.assertEqual(verdict.reason, "same-tenant")

    def test_cross_tenant(self):
        verdict = check_tenant_isolation("t1", "t2")
        self.assertEqual(verdict.reason, "cross-tenant-isolated")


class TestPosture(unittest.TestCase):

    def test_weak_app(self):
        app = SaaSApp("app1")
        posture: AppPosture = evaluate_app_posture(app)
        self.assertEqual(posture.level, "critical")
        self.assertIn("no-mfa", posture.factors)

    def test_strong_app(self):
        app = SaaSApp("app1", mfa_enabled=True, encrypted_at_rest=True,
                      certified=True)
        posture = evaluate_app_posture(app)
        self.assertEqual(posture.score, 0.0)
        self.assertEqual(posture.level, "low")


class TestResidency(unittest.TestCase):

    def test_compliant(self):
        app = SaaSApp("app1", region="eu")
        from capri_runtime.saas_security import ResidencyVerdict
        verdict: ResidencyVerdict = check_residency(
            app, frozenset({"eu", "us"}))
        self.assertTrue(verdict.compliant)

    def test_violation(self):
        app = SaaSApp("app1", region="cn")
        verdict = check_residency(app, frozenset({"eu", "us"}))
        self.assertFalse(verdict.compliant)
        self.assertEqual(verdict.reason, "residency-violation")


class TestShadow(unittest.TestCase):

    def test_shadow(self):
        app = SaaSApp("slack")
        verdict: ShadowSaaSVerdict = detect_shadow_saas(
            app, frozenset({"crm"}))
        self.assertTrue(verdict.shadow)
        self.assertEqual(verdict.reason, "unauthorized-app")

    def test_authorized(self):
        app = SaaSApp("crm")
        verdict = detect_shadow_saas(app, frozenset({"crm"}))
        self.assertFalse(verdict.shadow)


class TestRisk(unittest.TestCase):

    def test_clean(self):
        inventory = SaaSInventory()
        inventory.add(SaaSApp("app1", mfa_enabled=True,
                              encrypted_at_rest=True, certified=True))
        risk: SaaSRisk = score_saas_risk(
            inventory, frozenset(), frozenset({"app1"}))
        self.assertEqual(risk.level, "low")

    def test_shadow_raises(self):
        inventory = SaaSInventory()
        inventory.add(SaaSApp("app1"))
        risk = score_saas_risk(inventory, frozenset(), frozenset())
        self.assertIn("shadow:app1", risk.factors)
        self.assertGreaterEqual(risk.score, 40.0)


if __name__ == "__main__":
    unittest.main()
