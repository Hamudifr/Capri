"""Tests for S203 natural-hazard/disaster-response security."""

import unittest

from capri_runtime.disaster_security import (
    DisasterError,
    DisasterOperation,
    HazardAlert,
    ResponseResource,
    check_alert,
    check_resource,
    score_disaster_risk,
)


class TestModel(unittest.TestCase):
    def test_alert(self):
        a = HazardAlert("a1", True, True, True, True)
        self.assertEqual(a.alert_id, "a1")

    def test_alert_requires_id(self):
        with self.assertRaises(DisasterError):
            HazardAlert("", True, True, True, True)

    def test_resource(self):
        r = ResponseResource("r1", True, True, True, True)
        self.assertEqual(r.resource_id, "r1")

    def test_operation(self):
        a = HazardAlert("a1", True, True, True, True)
        r = ResponseResource("r1", True, True, True, True)
        o = DisasterOperation("o1", a, r, True, True)
        self.assertEqual(o.operation_id, "o1")


class TestAlert(unittest.TestCase):
    def test_safe(self):
        v = check_alert(HazardAlert("a1", True, True, True, True))
        self.assertTrue(v.safe)

    def test_detection_unverified(self):
        v = check_alert(HazardAlert("a1", False, True, True, True))
        self.assertIn("hazard-detection-unverified", v.reasons)

    def test_unauthenticated(self):
        v = check_alert(HazardAlert("a1", True, False, True, True))
        self.assertIn("alert-unauthenticated", v.reasons)

    def test_distribution_unverified(self):
        v = check_alert(HazardAlert("a1", True, True, False, True))
        self.assertIn("alert-distribution-unverified", v.reasons)

    def test_communication_unsecured(self):
        v = check_alert(HazardAlert("a1", True, True, True, False))
        self.assertIn("public-communication-unsecured", v.reasons)


class TestResource(unittest.TestCase):
    def test_safe(self):
        v = check_resource(ResponseResource("r1", True, True, True, True))
        self.assertTrue(v.safe)

    def test_dispatch_unverified(self):
        v = check_resource(ResponseResource("r1", False, True, True,
                                            True))
        self.assertIn("resource-dispatch-unverified", v.reasons)

    def test_integrity_unchecked(self):
        v = check_resource(ResponseResource("r1", True, False, True,
                                            True))
        self.assertIn("resource-integrity-unchecked", v.reasons)

    def test_communications_unsecured(self):
        v = check_resource(ResponseResource("r1", True, True, False,
                                            True))
        self.assertIn("resource-communications-unsecured", v.reasons)

    def test_redeployment_unaudited(self):
        v = check_resource(ResponseResource("r1", True, True, True,
                                            False))
        self.assertIn("resource-redeployment-unaudited", v.reasons)


class TestRisk(unittest.TestCase):
    def _clean(self):
        a = HazardAlert("a1", True, True, True, True)
        r = ResponseResource("r1", True, True, True, True)
        op = DisasterOperation("o1", a, r, True, True)
        return score_disaster_risk(op, check_alert(a), check_resource(r))

    def test_clean(self):
        r = self._clean()
        self.assertLess(r.score, 20.0)
        self.assertEqual(r.level, "low")

    def test_spoofing(self):
        a = HazardAlert("a1", True, True, True, True)
        r = ResponseResource("r1", True, True, True, True)
        op = DisasterOperation("o1", a, r, True, True)
        risk = score_disaster_risk(op, check_alert(a), check_resource(r),
                                   True)
        self.assertIn("alert-spoofing", risk.factors)

    def test_bad_alert_resource(self):
        a = HazardAlert("a1", False, False, False, False)
        r = ResponseResource("r1", False, False, False, False)
        op = DisasterOperation("o1", a, r, False, False)
        risk = score_disaster_risk(op, check_alert(a), check_resource(r))
        self.assertIn("hazard-detection-unverified", risk.factors)
        self.assertIn("resource-dispatch-unverified", risk.factors)
        self.assertIn("evacuation-system-unsecured", risk.factors)
        self.assertIn("situational-awareness-unverified", risk.factors)

    def test_critical(self):
        a = HazardAlert("a1", False, False, False, False)
        r = ResponseResource("r1", False, False, False, False)
        op = DisasterOperation("o1", a, r, False, False)
        risk = score_disaster_risk(op, check_alert(a), check_resource(r),
                                   True)
        self.assertGreaterEqual(risk.score, 70.0)
        self.assertEqual(risk.level, "critical")


if __name__ == "__main__":
    unittest.main()
