import unittest

import capri_runtime.airline_security as m


class TestAirlineReservation(unittest.TestCase):
    def test_all_healthy(self):
        r = m.FlightReservation("R1", True, True, True, True)
        self.assertTrue(m.check_reservation(r).safe)

    def test_unencrypted(self):
        r = m.FlightReservation("R2", False, True, True, True)
        v = m.check_reservation(r)
        self.assertFalse(v.safe)
        self.assertIn("passenger-data-unencrypted", v.reasons)

    def test_integrity_unverified(self):
        r = m.FlightReservation("R3", True, False, True, True)
        self.assertFalse(m.check_reservation(r).safe)

    def test_access_unrestricted(self):
        r = m.FlightReservation("R4", True, True, False, True)
        self.assertIn("reservation-access-unrestricted", m.check_reservation(r).reasons)

    def test_not_audited(self):
        r = m.FlightReservation("R5", True, True, True, False)
        self.assertIn("reservation-not-audited", m.check_reservation(r).reasons)

    def test_empty_id_raises(self):
        with self.assertRaises(m.AirlineError):
            m.FlightReservation("  ", True, True, True, True)


class TestAirlineAirport(unittest.TestCase):
    def test_all_healthy(self):
        a = m.AirportOperation("A1", True, True, True, True)
        self.assertTrue(m.check_airport(a).safe)

    def test_access_uncontrolled(self):
        a = m.AirportOperation("A2", False, True, True, True)
        self.assertFalse(m.check_airport(a).safe)

    def test_screening_inactive(self):
        a = m.AirportOperation("A3", True, False, True, True)
        self.assertIn("screening-inactive", m.check_airport(a).reasons)

    def test_baggage_unscreened(self):
        a = m.AirportOperation("A4", True, True, False, True)
        self.assertIn("baggage-unscreened", m.check_airport(a).reasons)

    def test_surveillance_inactive(self):
        a = m.AirportOperation("A5", True, True, True, False)
        self.assertIn("surveillance-inactive", m.check_airport(a).reasons)

    def test_empty_id_raises(self):
        with self.assertRaises(m.AirlineError):
            m.AirportOperation("", True, True, True, True)


class TestAirlineOperation(unittest.TestCase):
    def _op(self, **kw):
        r = m.FlightReservation("R", True, True, True, True)
        a = m.AirportOperation("A", True, True, True, True)
        return m.AirlineOperation("O1", r, a, True, True)

    def test_healthy_score_low(self):
        op = self._op()
        score = m.score_airline_risk(op, m.check_reservation(op.reservation),
                                     m.check_airport(op.airport))
        self.assertEqual(score.score, 0.0)
        self.assertEqual(score.level, "low")

    def test_breach_penalty(self):
        op = self._op()
        score = m.score_airline_risk(op, m.check_reservation(op.reservation),
                                     m.check_airport(op.airport), breach=True)
        self.assertEqual(score.score, 30.0)
        self.assertIn("passenger-data-breach", score.factors)

    def test_crew_unverified(self):
        r = m.FlightReservation("R", True, True, True, True)
        a = m.AirportOperation("A", True, True, True, True)
        op = m.AirlineOperation("O", r, a, False, True)
        score = m.score_airline_risk(op, m.check_reservation(r), m.check_airport(a))
        self.assertEqual(score.score, 15.0)
        self.assertIn("crew-credentials-unverified", score.factors)

    def test_cargo_unverified(self):
        r = m.FlightReservation("R", True, True, True, True)
        a = m.AirportOperation("A", True, True, True, True)
        op = m.AirlineOperation("O", r, a, True, False)
        score = m.score_airline_risk(op, m.check_reservation(r), m.check_airport(a))
        self.assertEqual(score.score, 10.0)

    def test_capped_at_100(self):
        r = m.FlightReservation("R", False, False, False, False)
        a = m.AirportOperation("A", False, False, False, False)
        op = m.AirlineOperation("O", r, a, False, False)
        score = m.score_airline_risk(op, m.check_reservation(r),
                                     m.check_airport(a), breach=True)
        self.assertEqual(score.score, 100.0)
        self.assertEqual(score.level, "critical")

    def test_empty_operation_id(self):
        r = m.FlightReservation("R", True, True, True, True)
        a = m.AirportOperation("A", True, True, True, True)
        with self.assertRaises(m.AirlineError):
            m.AirlineOperation("  ", r, a, True, True)


if __name__ == "__main__":
    unittest.main()
