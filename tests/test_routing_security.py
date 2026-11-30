"""Tests for capri_runtime.routing_security (S132)."""

import unittest

from capri_runtime.routing_security import (
    HijackVerdict,
    PrefixRegistry,
    RoutingRisk,
    RoutingSecurityError,
    RouteAnnouncement,
    RogueVerdict,
    ValidationVerdict,
    detect_hijack,
    detect_rogue,
    score_routing_risk,
    validate_route,
)


class TestRoutes(unittest.TestCase):

    def test_bad_prefix(self):
        with self.assertRaises(RoutingSecurityError):
            RouteAnnouncement("not-a-prefix", 64500)

    def test_bad_as(self):
        with self.assertRaises(RoutingSecurityError):
            RouteAnnouncement("10.0.0.0/24", -1)


class TestValidation(unittest.TestCase):

    def test_valid(self):
        route = RouteAnnouncement("10.0.0.0/24", 64500, validated=True)
        verdict: ValidationVerdict = validate_route(route)
        self.assertTrue(verdict.valid)
        self.assertEqual(verdict.state, "rpki-valid")

    def test_unvalidated(self):
        route = RouteAnnouncement("10.0.0.0/24", 64500)
        verdict = validate_route(route)
        self.assertFalse(verdict.valid)
        self.assertEqual(verdict.state, "unvalidated")


class TestHijack(unittest.TestCase):

    def test_hijack_detected(self):
        registry = PrefixRegistry()
        registry.register("10.0.0.0/24", 64500)
        route = RouteAnnouncement("10.0.0.0/24", 64999)
        verdict: HijackVerdict = detect_hijack(route, registry)
        self.assertTrue(verdict.hijacked)
        self.assertIn("origin-mismatch", verdict.reasons)

    def test_no_hijack(self):
        registry = PrefixRegistry()
        registry.register("10.0.0.0/24", 64500)
        route = RouteAnnouncement("10.0.0.0/24", 64500)
        verdict = detect_hijack(route, registry)
        self.assertFalse(verdict.hijacked)

    def test_unknown_prefix_ok(self):
        registry = PrefixRegistry()
        route = RouteAnnouncement("192.168.0.0/24", 64500)
        verdict = detect_hijack(route, registry)
        self.assertFalse(verdict.hijacked)


class TestRogue(unittest.TestCase):

    def test_mass_announcements(self):
        routes = [RouteAnnouncement(f"10.{i}.0.0/24", 64500)
                  for i in range(110)]
        verdict: RogueVerdict = detect_rogue(routes)
        self.assertTrue(verdict.rogue)
        self.assertIn("mass-announcements", verdict.reasons)

    def test_all_unvalidated(self):
        routes = [RouteAnnouncement("10.0.0.0/24", 64500),
                  RouteAnnouncement("10.1.0.0/24", 64500)]
        verdict = detect_rogue(routes)
        self.assertIn("all-unvalidated", verdict.reasons)

    def test_clean(self):
        routes = [RouteAnnouncement("10.0.0.0/24", 64500,
                                    validated=True)]
        verdict = detect_rogue(routes)
        self.assertFalse(verdict.rogue)


class TestRisk(unittest.TestCase):

    def test_clean(self):
        routes = [RouteAnnouncement("10.0.0.0/24", 64500,
                                    validated=True)]
        registry = PrefixRegistry()
        registry.register("10.0.0.0/24", 64500)
        risk: RoutingRisk = score_routing_risk(routes, registry)
        self.assertEqual(risk.level, "low")

    def test_hijack_raises(self):
        routes = [RouteAnnouncement("10.0.0.0/24", 64999)]
        registry = PrefixRegistry()
        registry.register("10.0.0.0/24", 64500)
        risk = score_routing_risk(routes, registry)
        self.assertIn("hijack:10.0.0.0/24", risk.factors)
        self.assertGreaterEqual(risk.score, 30.0)

    def test_capped(self):
        routes = [RouteAnnouncement("10.0.0.0/24", 64999)
                  for _ in range(4)]
        registry = PrefixRegistry()
        registry.register("10.0.0.0/24", 64500)
        risk = score_routing_risk(routes, registry)
        self.assertEqual(risk.score, 100.0)


if __name__ == "__main__":
    unittest.main()
