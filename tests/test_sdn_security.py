"""Tests for S141 SDN security."""

import unittest

from capri_runtime.sdn_security import (
    SDNController,
    SDNSecurityError,
    FlowRule,
    check_channel,
    check_controller,
    check_northbound,
    score_sdn_risk,
    validate_flow,
)


class TestController(unittest.TestCase):
    def test_create(self):
        c = SDNController("c1", role="primary", version="2.0")
        self.assertEqual(c.name, "c1")

    def test_invalid_role(self):
        with self.assertRaises(SDNSecurityError):
            SDNController("c1", role="master")


class TestFlowRule(unittest.TestCase):
    def test_create(self):
        f = FlowRule("f1", match_dst="10.0.0.0/8", action="drop",
                     priority=100)
        self.assertEqual(f.rule_id, "f1")

    def test_invalid_action(self):
        with self.assertRaises(SDNSecurityError):
            FlowRule("f1", action="explode")

    def test_invalid_match(self):
        with self.assertRaises(SDNSecurityError):
            FlowRule("f1", match_dst="not-a-network")


class TestFlowValidation(unittest.TestCase):
    def test_valid(self):
        f = FlowRule("f1", action="forward", priority=100)
        v = validate_flow(f, [f])
        self.assertTrue(v.valid)

    def test_duplicate(self):
        f1 = FlowRule("f1", match_dst="10.0.0.0/8", priority=100)
        f2 = FlowRule("f2", match_dst="10.0.0.0/8", priority=100)
        v = validate_flow(f1, [f1, f2])
        self.assertFalse(v.valid)
        self.assertIn("duplicate-priority-match", v.reasons)

    def test_drop_default(self):
        f = FlowRule("f1", action="drop", priority=0)
        v = validate_flow(f, [f])
        self.assertIn("drop-rule-default-priority", v.reasons)

    def test_invalid_priority(self):
        f = FlowRule("f1", priority=-5)
        v = validate_flow(f, [f])
        self.assertIn("invalid-priority", v.reasons)


class TestControllerCheck(unittest.TestCase):
    def test_healthy(self):
        c = SDNController("c1", role="primary", version="2.0",
                          auth_required=True, last_failover_seconds=10.0)
        v = check_controller(c)
        self.assertTrue(v.healthy)

    def test_no_auth(self):
        c = SDNController("c1", version="2.0", auth_required=False)
        v = check_controller(c)
        self.assertIn("no-controller-auth", v.reasons)

    def test_stale_failover(self):
        c = SDNController("c1", version="2.0",
                          last_failover_seconds=4000.0)
        v = check_controller(c)
        self.assertIn("stale-failover-state", v.reasons)

    def test_outdated_version(self):
        c = SDNController("c1", role="primary", version="1.0")
        v = check_controller(c)
        self.assertIn("outdated-controller-version", v.reasons)


class TestNorthbound(unittest.TestCase):
    def test_safe(self):
        v = check_northbound("api", requires_mfa=True, encryption=True)
        self.assertTrue(v.safe)

    def test_unencrypted(self):
        v = check_northbound("api", requires_mfa=True, encryption=False)
        self.assertIn("northbound-not-encrypted", v.reasons)

    def test_no_mfa(self):
        v = check_northbound("api", requires_mfa=False, encryption=True)
        self.assertIn("northbound-no-mfa", v.reasons)


class TestChannel(unittest.TestCase):
    def test_safe(self):
        v = check_channel(encrypted=True, authenticated=True)
        self.assertTrue(v.safe)

    def test_unencrypted(self):
        v = check_channel(encrypted=False)
        self.assertIn("channel-not-encrypted", v.reasons)

    def test_unauth(self):
        v = check_channel(authenticated=False)
        self.assertIn("channel-not-authenticated", v.reasons)


class TestRisk(unittest.TestCase):
    def test_clean(self):
        c = SDNController("c1", version="2.0", auth_required=True,
                          last_failover_seconds=10.0)
        f = FlowRule("f1", priority=100)
        flow = validate_flow(f, [f])
        nb = check_northbound("api", requires_mfa=True, encryption=True)
        ch = check_channel(encrypted=True, authenticated=True)
        r = score_sdn_risk(c, flow, nb, ch)
        self.assertLess(r.score, 20.0)
        self.assertEqual(r.level, "low")

    def test_controller_risk(self):
        c = SDNController("c1", version="1.0", auth_required=False)
        f = FlowRule("f1")
        flow = validate_flow(f, [f])
        nb = check_northbound("api", requires_mfa=True, encryption=True)
        ch = check_channel()
        r = score_sdn_risk(c, flow, nb, ch)
        self.assertIn("no-controller-auth", r.factors)

    def test_flow_risk(self):
        c = SDNController("c1", version="2.0")
        f1 = FlowRule("f1", match_dst="10.0.0.0/8", priority=100)
        f2 = FlowRule("f2", match_dst="10.0.0.0/8", priority=100)
        flow = validate_flow(f1, [f1, f2])
        nb = check_northbound("api", requires_mfa=True, encryption=True)
        ch = check_channel()
        r = score_sdn_risk(c, flow, nb, ch)
        self.assertIn("duplicate-priority-match", r.factors)

    def test_northbound_and_channel(self):
        c = SDNController("c1", version="2.0")
        f = FlowRule("f1")
        flow = validate_flow(f, [f])
        nb = check_northbound("api", requires_mfa=False, encryption=False)
        ch = check_channel(encrypted=False, authenticated=False)
        r = score_sdn_risk(c, flow, nb, ch)
        self.assertIn("northbound-not-encrypted", r.factors)
        self.assertIn("channel-not-encrypted", r.factors)

    def test_critical(self):
        c = SDNController("c1", version="1.0", auth_required=False)
        f1 = FlowRule("f1", match_dst="10.0.0.0/8", priority=100)
        f2 = FlowRule("f2", match_dst="10.0.0.0/8", priority=100)
        flow = validate_flow(f1, [f1, f2])
        nb = check_northbound("api", requires_mfa=False, encryption=False)
        ch = check_channel(encrypted=False, authenticated=False)
        r = score_sdn_risk(c, flow, nb, ch)
        self.assertGreaterEqual(r.score, 70.0)
        self.assertEqual(r.level, "critical")


if __name__ == "__main__":
    unittest.main()
