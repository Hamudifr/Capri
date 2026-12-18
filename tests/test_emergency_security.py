"""Tests for S176 emergency-services/PSAP security."""

import unittest

from capri_runtime.emergency_security import (
    DispatchRecord,
    EmergencyCall,
    EmergencyError,
    EmergencyOperation,
    check_call,
    check_dispatch,
    score_emergency_risk,
)


class TestModel(unittest.TestCase):
    def test_call(self):
        c = EmergencyCall("c1", True, True, True, True)
        self.assertEqual(c.call_id, "c1")

    def test_call_requires_id(self):
        with self.assertRaises(EmergencyError):
            EmergencyCall("", True, True, True, True)

    def test_dispatch(self):
        d = DispatchRecord("d1", True, True, True, True)
        self.assertEqual(d.dispatch_id, "d1")

    def test_operation(self):
        call = EmergencyCall("c1", True, True, True, True)
        d = DispatchRecord("d1", True, True, True, True)
        o = EmergencyOperation("o1", call, d, True, True)
        self.assertEqual(o.operation_id, "o1")


class TestCall(unittest.TestCase):
    def test_safe(self):
        v = check_call(EmergencyCall("c1", True, True, True, True))
        self.assertTrue(v.safe)

    def test_unauthenticated(self):
        v = check_call(EmergencyCall("c1", False, True, True, True))
        self.assertIn("caller-unauthenticated", v.reasons)

    def test_unrecorded(self):
        v = check_call(EmergencyCall("c1", True, False, True, True))
        self.assertIn("call-not-recorded", v.reasons)

    def test_location_unverified(self):
        v = check_call(EmergencyCall("c1", True, True, False, True))
        self.assertIn("location-unverified", v.reasons)

    def test_manual_prioritization(self):
        v = check_call(EmergencyCall("c1", True, True, True, False))
        self.assertIn("prioritization-manual", v.reasons)


class TestDispatch(unittest.TestCase):
    def test_safe(self):
        v = check_dispatch(DispatchRecord("d1", True, True, True, True))
        self.assertTrue(v.safe)

    def test_unlinked_call(self):
        v = check_dispatch(DispatchRecord("d1", False, True, True, True))
        self.assertIn("dispatch-unlinked-call", v.reasons)

    def test_uncredentialed(self):
        v = check_dispatch(DispatchRecord("d1", True, False, True, True))
        self.assertIn("responder-uncredentialed", v.reasons)

    def test_not_audited(self):
        v = check_dispatch(DispatchRecord("d1", True, True, False, True))
        self.assertIn("dispatch-not-audited", v.reasons)

    def test_unacknowledged(self):
        v = check_dispatch(DispatchRecord("d1", True, True, True, False))
        self.assertIn("dispatch-unacknowledged", v.reasons)


class TestRisk(unittest.TestCase):
    def _clean(self):
        call = EmergencyCall("c1", True, True, True, True)
        d = DispatchRecord("d1", True, True, True, True)
        op = EmergencyOperation("o1", call, d, True, True)
        return score_emergency_risk(op, check_call(call),
                                    check_dispatch(d))

    def test_clean(self):
        r = self._clean()
        self.assertLess(r.score, 20.0)
        self.assertEqual(r.level, "low")

    def test_dispatch_compromised(self):
        call = EmergencyCall("c1", True, True, True, True)
        d = DispatchRecord("d1", True, True, True, True)
        op = EmergencyOperation("o1", call, d, True, True)
        r = score_emergency_risk(op, check_call(call),
                                 check_dispatch(d), True)
        self.assertIn("dispatch-compromised", r.factors)

    def test_bad_call_dispatch(self):
        call = EmergencyCall("c1", False, False, False, False)
        d = DispatchRecord("d1", False, False, False, False)
        op = EmergencyOperation("o1", call, d, False, False)
        r = score_emergency_risk(op, check_call(call), check_dispatch(d))
        self.assertIn("caller-unauthenticated", r.factors)
        self.assertIn("dispatch-unlinked-call", r.factors)
        self.assertIn("response-untracked", r.factors)

    def test_critical(self):
        call = EmergencyCall("c1", False, False, False, False)
        d = DispatchRecord("d1", False, False, False, False)
        op = EmergencyOperation("o1", call, d, False, False)
        r = score_emergency_risk(op, check_call(call), check_dispatch(d),
                                 True)
        self.assertGreaterEqual(r.score, 70.0)
        self.assertEqual(r.level, "critical")


if __name__ == "__main__":
    unittest.main()
