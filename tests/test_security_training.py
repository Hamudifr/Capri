"""S54 — security training corpus: cross-module application scenarios.

A learner-facing corpus that ties the S36–S53 security modules together
through realistic application scenarios: IOC triage through the threat
feed, kill-chain coverage of a full attack, CVSS-driven patching priorities,
and zero-trust access decisions.
"""

from __future__ import annotations

import unittest

from capri_runtime.threat_intel import (
    Indicator, ThreatFeed, classify_malware,
    cvss_base_score, cvss_rating,
)
from capri_runtime.attack_methodology import (
    AttackScenario, Detection, coverage_for_scenario,
)
from capri_runtime.secure_coding import (
    AccessPolicy, KnownVulnerability, Resource, Role,
    can_access_resource, detect_raw_query, scan_dependencies,
)
from capri_runtime.cloud_security import (
    IAMPolicy, IAMStatement, CloudAudit, ResourcePolicy,
)
from capri_runtime.email_security import (
    AuthResult, DomainReputation, ReputationRegistry, evaluate_auth,
    is_phishing_url,
)
from capri_runtime.zero_trust import (
    AccessRequest, DevicePosture, PosturePolicy, ZeroTrustGate, Workload,
)


class TestIOCTriage(unittest.TestCase):
    """LL-16 principle 1: triage IOCs through a feed, then classify the
    malware and score severity for triage order."""

    def test_full_triage_flow(self) -> None:
        # 1. Ingest IOCs from a report (URL hit, domain, IP, hash).
        feed = ThreatFeed("soc-report")
        feed.add(Indicator("url", "evil.example/c2"))
        feed.add(Indicator("domain", "evil.example"))
        feed.add(Indicator("ip", "203.0.113.9"))
        feed.add(Indicator("sha256", "abcdef"))
        self.assertEqual(feed.count(), 4)

        # 2. Check an artifact against the feed.
        self.assertTrue(feed.check("https://evil.example/c2"))
        self.assertTrue(feed.check("mail.evil.example"))

        # 3. Classify the malware behind the IOCs and score severity.
        profile = classify_malware("Emotet", ["trojan", "backdoor"], "high")
        self.assertEqual(profile.family, "Emotet")
        critical = cvss_base_score({
            "attack_vector": "network", "attack_complexity": "low",
            "privileges_required": "none", "user_interaction": "required",
            "scope": "unchanged", "confidentiality": "high",
            "integrity": "high", "availability": "high",
        })
        self.assertEqual(cvss_rating(critical), "critical")

    def test_feed_dedupes_cross_reports(self) -> None:
        """Two reports of the same IOC must not double-count."""
        feed = ThreatFeed("merged")
        feed.add(Indicator("domain", "bot.example"))
        other = ThreatFeed("report-2")
        other.add(Indicator("domain", "bot.example"))
        other.add(Indicator("domain", "new.example"))
        self.assertEqual(feed.merge(other), 1)  # only new.example added
        self.assertEqual(feed.count(), 2)


class TestKillChainCoverage(unittest.TestCase):
    """LL-16 principle 2: a defense is measured by which kill-chain phases
    it detects; gaps drive where to invest."""

    def test_investment_targeting(self) -> None:
        # Build a full attack scenario and a partial detection set.
        scenario = AttackScenario("ransomware engagement")
        scenario.add_step("active_scanning", 1.0)      # RECON
        scenario.add_step("phishing", 2.0)              # INITIAL_ACCESS
        scenario.add_step("scheduled_task", 3.0)        # PERSISTENCE
        scenario.add_step("ransomware", 4.0)            # IMPACT
        self.assertTrue(scenario.is_coherent())

        detections = [
            Detection("RECON", "edge_firewall_scan_alert"),
            Detection("IMPACT", "edr_ransomware_block"),
        ]
        report = coverage_for_scenario(scenario, detections)
        # The investment gap: INITIAL_ACCESS and PERSISTENCE are undetected.
        self.assertEqual(report.uncovered_phases, ["INITIAL_ACCESS", "PERSISTENCE"])
        self.assertEqual(report.coverage_ratio, 0.5)
        # Prioritize: the first undetected phase is the earliest gap.
        self.assertEqual(report.gaps()[0], "INITIAL_ACCESS")

    def test_full_detection_has_no_gaps(self) -> None:
        scenario = AttackScenario("s")
        scenario.add_step("active_scanning", 1.0)
        scenario.add_step("phishing", 2.0)
        detections = [
            Detection("RECON", "scan_alert"),
            Detection("INITIAL_ACCESS", "mail_filter"),
        ]
        report = coverage_for_scenario(scenario, detections)
        self.assertEqual(report.gaps(), [])
        self.assertEqual(report.coverage_ratio, 1.0)


class TestPatchingAndAccessControl(unittest.TestCase):
    """LL-16 principle 3: secure coding and access control are the
    front-line defenses — patch known vulns, encode output, deny by default."""

    def test_vuln_scan_prioritization(self) -> None:
        vulns = [
            KnownVulnerability("flask", frozenset({"2.0.0"}), "CVE-A", "high"),
            KnownVulnerability("requests", frozenset({"2.19.0"}), "CVE-B", "critical"),
        ]
        scan = scan_dependencies(
            {"flask": "2.0.0", "requests": "2.19.0", "gunicorn": "20.0.0"}, vulns
        )
        self.assertFalse(scan.is_clean())
        # Both vulnerable packages surfaced for the patching run.
        self.assertEqual(sorted(scan.vulnerable_packages()), ["flask", "requests"])

    def test_raw_query_flagged_before_release(self) -> None:
        """A code review must catch string-concatenated queries."""
        bad = "cur.execute('SELECT * FROM users WHERE email = ' + email)"
        self.assertIn("string_concat", detect_raw_query(bad))
        clean = "cur.execute('SELECT * FROM users WHERE email = ?', (email,))"
        self.assertEqual(detect_raw_query(clean), [])

    def test_idor_denied_by_ownership(self) -> None:
        """Broken access control: a valid role alone must not grant access
        to another user's resource."""
        policy = AccessPolicy()
        policy.add_role(Role("role:alice", frozenset({"read"})))
        policy.add_role(Role("role:bob", frozenset({"read"})))
        resource = Resource("doc-7", owner="alice")
        self.assertTrue(can_access_resource("alice", resource, policy, "read"))
        self.assertFalse(can_access_resource("bob", resource, policy, "read"))


class TestCloudAndEmailPillars(unittest.TestCase):
    """LL-16 principle 4: cloud misconfiguration and email auth are their
    own pillars — least-privilege IAM and SPF/DKIM/DMARC are mandatory."""

    def test_least_privilege_iam_audit(self) -> None:
        audit = CloudAudit()
        over_permissive = IAMPolicy()
        over_permissive.add(IAMStatement("allow", frozenset({"s3:*"}), frozenset({"*"})))
        audit.add_policy("app-role", over_permissive)
        audit.add_resource(ResourcePolicy("data-bucket", encryption_at_rest=True,
                                          encryption_in_transit=True))
        findings = audit.findings()
        self.assertTrue(any("wildcard" in f for f in findings))
        # The fix: scope the action down, no wildcard grants.
        least = IAMPolicy()
        least.add(IAMStatement("allow", frozenset({"s3:GetObject"}), frozenset({"arn:data"})))
        audit.policies["app-role"] = least
        self.assertTrue(audit.is_clean())

    def test_email_auth_failure_is_risky(self) -> None:
        """Emails failing SPF/DKIM are high-risk; phishing URLs inside them
        compound the risk."""
        report = evaluate_auth(
            AuthResult("SPF", "fail"), AuthResult("DKIM", "fail"),
            AuthResult("DMARC", "fail"),
        )
        self.assertFalse(report.is_authenticated())
        self.assertEqual(report.risk_score(), 120)
        self.assertTrue(is_phishing_url("https://login.update-verify.zip/auth"))

    def test_reputation_blocks_known_sender(self) -> None:
        registry = ReputationRegistry()
        registry.add(DomainReputation("mail.bad.example", 10))
        self.assertTrue(registry.is_blocked("mail.bad.example"))


class TestZeroTrustEndToEnd(unittest.TestCase):
    """LL-16 principle 5: zero trust closes the loop — identity, posture,
    and policy are verified on every request; network position grants
    nothing."""

    def _gate(self) -> ZeroTrustGate:
        gate = ZeroTrustGate()
        gate.register_workload(Workload("frontend", "prod", "svc-frontend"))
        gate.register_workload(Workload("database", "prod", "svc-db"))
        gate.policy.add_rule("frontend", "database", True)
        gate.set_posture("laptop-42", DevicePosture("laptop-42", encrypted=True))
        gate.register_verification("frontend", 1000.0,
                                   DevicePosture("laptop-42"), PosturePolicy())
        return gate

    def test_legitimate_request_passes(self) -> None:
        verdict = self._gate().evaluate(AccessRequest("frontend", "database", 1000.0),
                                        "laptop-42", 1000.0)
        self.assertTrue(verdict.allowed)

    def test_compromised_device_denied(self) -> None:
        """A jailbroken device fails posture — verified at request time,
        not trusted from the network."""
        gate = self._gate()
        gate.set_posture("compromised-1", DevicePosture("compromised-1", jailbroken=True))
        verdict = gate.evaluate(AccessRequest("frontend", "database", 1000.0),
                                "compromised-1", 1000.0)
        self.assertFalse(verdict.allowed)
        self.assertIn("posture", verdict.reason)

    def test_revoked_session_denied(self) -> None:
        """Re-verification intervals: a stale session is re-challenged."""
        gate = self._gate()
        verdict = gate.evaluate(AccessRequest("frontend", "database", 1400.0),
                                "laptop-42", 1400.0)
        self.assertFalse(verdict.allowed)
        self.assertIn("stale", verdict.reason)


if __name__ == "__main__":
    unittest.main()
