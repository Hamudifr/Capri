"""Tests for S200 faith/charity/nonprofit security."""

import unittest

from capri_runtime.faith_security import (
    CommunityRecord,
    DonationRecord,
    FaithError,
    FaithOperation,
    check_community,
    check_donation,
    score_faith_risk,
)


class TestModel(unittest.TestCase):
    def test_donation(self):
        d = DonationRecord("d1", True, True, True, True)
        self.assertEqual(d.donation_id, "d1")

    def test_donation_requires_id(self):
        with self.assertRaises(FaithError):
            DonationRecord("", True, True, True, True)

    def test_community(self):
        c = CommunityRecord("c1", True, True, True, True)
        self.assertEqual(c.record_id, "c1")

    def test_operation(self):
        d = DonationRecord("d1", True, True, True, True)
        c = CommunityRecord("c1", True, True, True, True)
        o = FaithOperation("o1", d, c, True, True)
        self.assertEqual(o.operation_id, "o1")


class TestDonation(unittest.TestCase):
    def test_safe(self):
        v = check_donation(DonationRecord("d1", True, True, True, True))
        self.assertTrue(v.safe)

    def test_amount_unverified(self):
        v = check_donation(DonationRecord("d1", False, True, True, True))
        self.assertIn("donation-amount-unverified", v.reasons)

    def test_donor_data_unencrypted(self):
        v = check_donation(DonationRecord("d1", True, False, True, True))
        self.assertIn("donor-data-unencrypted", v.reasons)

    def test_receipt_unverified(self):
        v = check_donation(DonationRecord("d1", True, True, False, True))
        self.assertIn("receipt-integrity-unverified", v.reasons)

    def test_not_audited(self):
        v = check_donation(DonationRecord("d1", True, True, True, False))
        self.assertIn("donation-not-audited", v.reasons)


class TestCommunity(unittest.TestCase):
    def test_safe(self):
        v = check_community(CommunityRecord("c1", True, True, True, True))
        self.assertTrue(v.safe)

    def test_data_unencrypted(self):
        v = check_community(CommunityRecord("c1", False, True, True, True))
        self.assertIn("community-data-unencrypted", v.reasons)

    def test_access_unrestricted(self):
        v = check_community(CommunityRecord("c1", True, False, True, True))
        self.assertIn("community-access-unrestricted", v.reasons)

    def test_integrity_unverified(self):
        v = check_community(CommunityRecord("c1", True, True, False, True))
        self.assertIn("community-integrity-unverified", v.reasons)

    def test_not_audited(self):
        v = check_community(CommunityRecord("c1", True, True, True, False))
        self.assertIn("community-not-audited", v.reasons)


class TestRisk(unittest.TestCase):
    def _clean(self):
        d = DonationRecord("d1", True, True, True, True)
        c = CommunityRecord("c1", True, True, True, True)
        op = FaithOperation("o1", d, c, True, True)
        return score_faith_risk(op, check_donation(d), check_community(c))

    def test_clean(self):
        r = self._clean()
        self.assertLess(r.score, 20.0)
        self.assertEqual(r.level, "low")

    def test_misappropriation(self):
        d = DonationRecord("d1", True, True, True, True)
        c = CommunityRecord("c1", True, True, True, True)
        op = FaithOperation("o1", d, c, True, True)
        risk = score_faith_risk(op, check_donation(d),
                                check_community(c), True)
        self.assertIn("funds-misappropriation", risk.factors)

    def test_bad_donation_community(self):
        d = DonationRecord("d1", False, False, False, False)
        c = CommunityRecord("c1", False, False, False, False)
        op = FaithOperation("o1", d, c, False, False)
        risk = score_faith_risk(op, check_donation(d), check_community(c))
        self.assertIn("donation-amount-unverified", risk.factors)
        self.assertIn("community-data-unencrypted", risk.factors)
        self.assertIn("facility-access-uncontrolled", risk.factors)
        self.assertIn("governance-unaudited", risk.factors)

    def test_critical(self):
        d = DonationRecord("d1", False, False, False, False)
        c = CommunityRecord("c1", False, False, False, False)
        op = FaithOperation("o1", d, c, False, False)
        risk = score_faith_risk(op, check_donation(d),
                                check_community(c), True)
        self.assertGreaterEqual(risk.score, 70.0)
        self.assertEqual(risk.level, "critical")


if __name__ == "__main__":
    unittest.main()
