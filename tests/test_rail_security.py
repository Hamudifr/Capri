"""Tests for S150 rail / train-control security."""

import unittest

from capri_runtime.rail_security import (
    CBTCReport,
    Interlocking,
    MovementAuthority,
    RailLine,
    RailSecurityError,
    RailTrain,
    check_authority,
    check_interlocking,
    score_rail_risk,
    validate_cbtc_report,
)


class TestRailLine(unittest.TestCase):
    def test_create(self):
        l = RailLine("L1")
        self.assertEqual(l.line_id, "L1")

    def test_invalid_signaling(self):
        with self.assertRaises(RailSecurityError):
            RailLine("L1", signaling="semaphore")


class TestTrain(unittest.TestCase):
    def test_create(self):
        t = RailTrain("T1", "L1")
        self.assertEqual(t.train_id, "T1")


class TestAuthority(unittest.TestCase):
    def test_valid(self):
        t = RailTrain("T1", "L1", position_km=5.0)
        a = MovementAuthority("T1", start_km=0.0, end_km=10.0)
        v = check_authority(t, a)
        self.assertTrue(v.valid)

    def test_train_mismatch(self):
        t = RailTrain("T1", "L1")
        a = MovementAuthority("T2")
        v = check_authority(t, a)
        self.assertIn("train-mismatch", v.reasons)

    def test_authority_invalid(self):
        t = RailTrain("T1", "L1", position_km=5.0)
        a = MovementAuthority("T1", 0.0, 10.0, valid=False)
        v = check_authority(t, a)
        self.assertIn("authority-invalid", v.reasons)

    def test_bounds_violation(self):
        t = RailTrain("T1", "L1", position_km=15.0)
        a = MovementAuthority("T1", 0.0, 10.0)
        v = check_authority(t, a)
        self.assertIn("authority-bounds-violation", v.reasons)

    def test_invalid_authority_range(self):
        with self.assertRaises(RailSecurityError):
            MovementAuthority("T1", start_km=10.0, end_km=5.0)


class TestInterlocking(unittest.TestCase):
    def test_safe(self):
        i = Interlocking("I1", routes_locked=True,
                         signal_states_consistent=True, fail_safe=True)
        v = check_interlocking(i)
        self.assertTrue(v.safe)

    def test_routes_unlocked(self):
        v = check_interlocking(Interlocking("I1"))
        self.assertIn("routes-not-locked", v.reasons)

    def test_inconsistent(self):
        v = check_interlocking(
            Interlocking("I1", routes_locked=True,
                         signal_states_consistent=False))
        self.assertIn("signal-state-inconsistent", v.reasons)

    def test_no_fail_safe(self):
        v = check_interlocking(
            Interlocking("I1", routes_locked=True, fail_safe=False))
        self.assertIn("fail-safe-disabled", v.reasons)


class TestCBTC(unittest.TestCase):
    def test_valid(self):
        t = RailTrain("T1", "L1", position_km=5.0)
        r = CBTCReport("T1", reported_km=5.0, timestamp=1.0)
        v = validate_cbtc_report(r, t)
        self.assertTrue(v.valid)

    def test_train_mismatch(self):
        t = RailTrain("T1", "L1", position_km=5.0)
        r = CBTCReport("T2", reported_km=5.0, timestamp=1.0)
        v = validate_cbtc_report(r, t)
        self.assertIn("train-mismatch", v.reasons)

    def test_position_jump(self):
        t = RailTrain("T1", "L1", position_km=5.0)
        r = CBTCReport("T1", reported_km=20.0, timestamp=1.0)
        v = validate_cbtc_report(r, t)
        self.assertIn("position-jump", v.reasons)

    def test_missing_timestamp(self):
        t = RailTrain("T1", "L1", position_km=5.0)
        r = CBTCReport("T1", reported_km=5.0, timestamp=0.0)
        v = validate_cbtc_report(r, t)
        self.assertIn("missing-timestamp", v.reasons)


class TestRisk(unittest.TestCase):
    def test_clean(self):
        line = RailLine("L1", speed_limit_kmh=160.0)
        t = RailTrain("T1", "L1", position_km=5.0, speed_kmh=100.0)
        auth = check_authority(
            t, MovementAuthority("T1", 0.0, 10.0))
        inter = check_interlocking(
            Interlocking("I1", routes_locked=True,
                         signal_states_consistent=True, fail_safe=True))
        cbtc = validate_cbtc_report(
            CBTCReport("T1", reported_km=5.0, timestamp=1.0), t)
        r = score_rail_risk(t, line, auth, inter, cbtc)
        self.assertLess(r.score, 20.0)
        self.assertEqual(r.level, "low")

    def test_bad_authority(self):
        line = RailLine("L1")
        t = RailTrain("T1", "L1", position_km=5.0)
        auth = check_authority(t, MovementAuthority("T1", 0.0, 1.0))
        inter = check_interlocking(
            Interlocking("I1", routes_locked=True,
                         signal_states_consistent=True, fail_safe=True))
        cbtc = validate_cbtc_report(
            CBTCReport("T1", reported_km=5.0, timestamp=1.0), t)
        r = score_rail_risk(t, line, auth, inter, cbtc)
        self.assertIn("authority-bounds-violation", r.factors)

    def test_speed_exceeded(self):
        line = RailLine("L1", speed_limit_kmh=100.0)
        t = RailTrain("T1", "L1", position_km=5.0, speed_kmh=120.0)
        auth = check_authority(
            t, MovementAuthority("T1", 0.0, 10.0))
        inter = check_interlocking(
            Interlocking("I1", routes_locked=True,
                         signal_states_consistent=True, fail_safe=True))
        cbtc = validate_cbtc_report(
            CBTCReport("T1", reported_km=5.0, timestamp=1.0), t)
        r = score_rail_risk(t, line, auth, inter, cbtc)
        self.assertIn("speed-limit-exceeded", r.factors)

    def test_critical(self):
        line = RailLine("L1")
        t = RailTrain("T1", "L1", position_km=5.0, speed_kmh=200.0)
        auth = check_authority(t, MovementAuthority("T1", 0.0, 1.0))
        inter = check_interlocking(Interlocking("I1"))
        cbtc = validate_cbtc_report(
            CBTCReport("T1", reported_km=50.0, timestamp=1.0), t)
        r = score_rail_risk(t, line, auth, inter, cbtc)
        self.assertGreaterEqual(r.score, 70.0)
        self.assertEqual(r.level, "critical")


if __name__ == "__main__":
    unittest.main()
