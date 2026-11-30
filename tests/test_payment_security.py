"""Tests for capri_runtime.payment_security (S125)."""

import unittest

from capri_runtime.payment_security import (
    AuthorizationVerdict,
    CardDataCheck,
    FraudVerdict,
    PaymentEnvironment,
    PaymentInstrument,
    PaymentSecurityError,
    PaymentToken,
    PaymentTokenVault,
    PaymentTransaction,
    PciControlArea,
    PciPosture,
    authorize_transaction,
    check_card_data,
    detect_fraud,
    evaluate_pci_posture,
)

# Valid Luhn-checksummed test PANs (fictitious).
_VALID_PAN = "4111111111111111"


class TestInstruments(unittest.TestCase):

    def test_invalid_pan(self):
        with self.assertRaises(PaymentSecurityError):
            PaymentInstrument("1234567890123456")

    def test_valid_pan(self):
        instrument = PaymentInstrument(_VALID_PAN, holder="A")
        self.assertEqual(instrument.pan, _VALID_PAN)


class TestCardData(unittest.TestCase):

    def test_plaintext_detected(self):
        environment = PaymentEnvironment()
        environment.add(PaymentInstrument(_VALID_PAN,
                                          stored_plaintext=True))
        check: CardDataCheck = check_card_data(environment)
        self.assertFalse(check.compliant)
        self.assertIn("plaintext-pan:1111", check.reasons)

    def test_compliant(self):
        environment = PaymentEnvironment()
        environment.add(PaymentInstrument(_VALID_PAN))
        check = check_card_data(environment)
        self.assertTrue(check.compliant)


class TestPci(unittest.TestCase):

    def test_full_compliance(self):
        posture: PciPosture = evaluate_pci_posture([
            PciControlArea("network", compliant=True),
            PciControlArea("encryption", compliant=True),
        ])
        self.assertEqual(posture.score, 100.0)
        self.assertEqual(posture.level, "compliant")

    def test_partial(self):
        posture = evaluate_pci_posture([
            PciControlArea("network", compliant=True),
            PciControlArea("encryption", compliant=False, weight=3.0),
        ])
        self.assertEqual(posture.compliant_areas, 1)
        self.assertEqual(posture.failing_areas, 1)
        self.assertLess(posture.score, 100.0)

    def test_empty(self):
        posture = evaluate_pci_posture([])
        self.assertEqual(posture.level, "compliant")


class TestAuthorization(unittest.TestCase):

    def test_approved(self):
        txn = PaymentTransaction("t1", _VALID_PAN, 50.0)
        verdict: AuthorizationVerdict = authorize_transaction(txn)
        self.assertTrue(verdict.approved)
        self.assertEqual(verdict.reason, "approved")

    def test_over_limit(self):
        txn = PaymentTransaction("t1", _VALID_PAN, 6000.0)
        verdict = authorize_transaction(txn, daily_limit=5000.0)
        self.assertFalse(verdict.approved)
        self.assertEqual(verdict.reason, "amount-over-limit")

    def test_velocity(self):
        txn = PaymentTransaction("t1", _VALID_PAN, 10.0,
                                 prior_transactions=5)
        verdict = authorize_transaction(txn, max_velocity=5)
        self.assertEqual(verdict.reason, "velocity-exceeded")


class TestTokenization(unittest.TestCase):

    def test_issue_and_resolve(self):
        vault = PaymentTokenVault()
        token: PaymentToken = vault.issue(_VALID_PAN)
        self.assertTrue(vault.resolve(token.token, _VALID_PAN))
        self.assertFalse(vault.resolve(token.token, "9999999999999995"))


class TestFraud(unittest.TestCase):

    def test_clean(self):
        txn = PaymentTransaction("t1", _VALID_PAN, 40.0,
                                 prior_transactions=1)
        verdict: FraudVerdict = detect_fraud(txn)
        self.assertFalse(verdict.fraudulent)

    def test_velocity_spike(self):
        txn = PaymentTransaction("t1", _VALID_PAN, 100.0,
                                 prior_transactions=10)
        verdict = detect_fraud(txn)
        self.assertTrue(verdict.fraudulent)
        self.assertIn("velocity-spike", verdict.reasons)

    def test_risky_mcc(self):
        txn = PaymentTransaction("t1", _VALID_PAN, 200.0, mcc="7995")
        verdict = detect_fraud(txn)
        self.assertIn("risky-mcc", verdict.reasons)


if __name__ == "__main__":
    unittest.main()
