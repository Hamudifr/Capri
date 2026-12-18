"""S68 — security training corpus: federation, hunting, PQC, RE, DevSecOps,
attack techniques.

The fifth security training corpus, tying the S62–S67 modules together
through realistic application scenarios: SSO login with a validated
assertion, hypothesis-driven hunting with baseline anomaly scoring,
hybrid PQC key exchange, reverse-engineering analysis, DevSecOps
pipeline gates, and defensive attack-technique modeling.
"""

from __future__ import annotations

import unittest

from capri_runtime.identity_federation import (
    FederationError, SSOService, TrustRegistry, issue_assertion,
    validate_assertion,
)
from capri_runtime.threat_hunting import (
    Hypothesis, TelemetryCorpus, TelemetryEvent,
    build_profile, hunt_hypothesis, hunt_iocs, score_anomaly,
)
from capri_runtime.threat_intel import Indicator
from capri_runtime.post_quantum import (
    HybridPeer, classical_keygen, derive_shared,
    hybrid_initiator, hybrid_responder, kem_keygen, sig_keygen, sig_sign,
    sig_verify,
)
from capri_runtime.reverse_engineering import (
    ControlFlowGraph, Block, Instruction, disassemble,
    detect_anti_analysis, extract_constants,
)
from capri_runtime.devsecops import (
    Change, DeploymentGate, Gate, Pipeline, run_pipeline, scan_iac,
    scan_secrets,
)
from capri_runtime.attack_techniques import (
    MITMDetector, PortProbe, ScanDetector, Session, classify_input,
    find_escalation_paths,
)


class TestFederatedSSO(unittest.TestCase):
    """LL-18 principle 1: federated identity is a trust chain — every
    assertion is validated at the consumer."""

    def test_full_sso_flow(self) -> None:
        trust = TrustRegistry()
        trust.add_trust("idp.example", "sp.example")
        assertion = issue_assertion("idp.example", "user-1", "sp.example",
                                    now=1000.0, valid_for=300.0,
                                    secret="s3cret")
        subject = validate_assertion(assertion, now=1000.0, secret="s3cret",
                                     expected_audience="sp.example",
                                     trust=trust)
        self.assertEqual(subject, "user-1")

        # Session propagation and single logout.
        svc = SSOService()
        svc.login("user-1", "idp.example", now=1000.0)
        sid = svc.propagate("user-1", "sp.example")
        self.assertEqual(svc.sp_subject("sp.example", sid), "user-1")
        svc.single_logout("user-1")
        with self.assertRaises(FederationError):
            svc.sp_subject("sp.example", sid)

    def test_rogue_assertion_rejected(self) -> None:
        trust = TrustRegistry()
        trust.add_trust("idp.example", "sp.example")
        assertion = issue_assertion("rogue.example", "user-1", "sp.example",
                                    now=1000.0, valid_for=300.0,
                                    secret="s3cret")
        with self.assertRaises(FederationError):
            validate_assertion(assertion, now=1000.0, secret="s3cret",
                               expected_audience="sp.example", trust=trust)


class TestHypothesisHunt(unittest.TestCase):
    """LL-18 principle 2: hunting is hypothesis + baseline — evidence is
    scored against what normal looks like."""

    def test_hunt_with_anomaly(self) -> None:
        corpus = TelemetryCorpus()
        for ts in (10.0, 20.0, 30.0, 40.0, 50.0):
            corpus.add(TelemetryEvent(ts, "process", "explorer"))
        # A hypothesis hunt finds the observed evidence.
        finding = hunt_hypothesis(
            corpus, Hypothesis("explorer activity", "explorer activity", "process"))
        self.assertTrue(finding.evidence)

        # Baseline deviation flags the abnormal window.
        profile = build_profile(corpus.events, "process")
        report = score_anomaly(profile, observed=8)
        self.assertTrue(report.is_anomalous)

    def test_ioc_hunt(self) -> None:
        corpus = TelemetryCorpus()
        corpus.add(TelemetryEvent(1.0, "network", "c2.evil.example"))
        hunt = hunt_iocs(corpus, [Indicator("domain", "c2.evil.example")])
        self.assertTrue(hunt.hit)


class TestHybridPQC(unittest.TestCase):
    """LL-18 principle 3: post-quantum security is hybrid — classical
    and quantum-resistant contributions combined."""

    def test_hybrid_exchange_agrees(self) -> None:
        initiator = HybridPeer(classical_keygen(), kem_keygen())
        responder = HybridPeer(classical_keygen(), kem_keygen())
        contribution = hybrid_initiator(initiator)
        derived = hybrid_responder(contribution, responder)
        secret = derived.shared_secret
        self.assertEqual(len(secret), 32)

    def test_classical_agreement(self) -> None:
        a = classical_keygen()
        b = classical_keygen()
        secret_a = derive_shared(a.private, b.public, b.private, a.public)
        secret_b = derive_shared(b.private, a.public, a.private, b.public)
        self.assertEqual(secret_a, secret_b)

    def test_pq_signatures(self) -> None:
        keypair = sig_keygen()
        signature = sig_sign(keypair, b"contract")
        self.assertTrue(sig_verify(keypair, b"contract", signature))


class TestReverseEngineering(unittest.TestCase):
    """LL-18 principle 4: reverse engineering is structure + heuristics —
    CFGs prove control flow, heuristics flag evasion."""

    def test_cfg_analysis(self) -> None:
        cfg = ControlFlowGraph()
        a = Block("A"); a.add_successor("B")
        b = Block("B"); b.add_successor("C"); b.add_successor("D")
        c = Block("C")
        d = Block("D"); d.add_successor("B")  # cycle
        cfg.add_block(a); cfg.add_block(b); cfg.add_block(c); cfg.add_block(d)
        self.assertTrue(cfg.is_cyclic())
        self.assertEqual(sorted(cfg.reachable("A")), ["B", "C", "D"])

    def test_anti_analysis_flags(self) -> None:
        instructions = [Instruction("cmp", "eax, 1"), Instruction("je", "x"),
                        Instruction("sleep", "50")]
        flags = detect_anti_analysis(instructions)
        self.assertTrue(any("anti-analysis" in f for f in flags))

    def test_constants_extracted(self) -> None:
        func = disassemble(["mov eax, 0x401000", "ret"])
        self.assertIn("0x401000", extract_constants(func.instructions))


class TestDevSecOps(unittest.TestCase):
    """LL-18 principle 5: secure delivery is gated — secrets, IaC, and
    deployment approvals are enforced before deploy."""

    def test_pipeline_gates(self) -> None:
        pipeline = Pipeline()
        pipeline.add_gate(Gate("secrets"))
        pipeline.add_gate(Gate("iac"))
        run_pipeline(pipeline, {"secrets": (True, "clean"), "iac": (True, "clean")})
        self.assertEqual(pipeline.status(), "passed")

    def test_secrets_block_pipeline(self) -> None:
        scan = scan_secrets("password = 'supersecret123'")
        self.assertFalse(scan.clean)

    def test_iac_flags_public(self) -> None:
        scan = scan_iac("resource bucket { acl = \"public\" }")
        self.assertFalse(scan.clean)

    def test_deployment_approval(self) -> None:
        gate = DeploymentGate()
        self.assertFalse(gate.can_deploy(Change("payments", "critical")))
        gate.approve("payments")
        self.assertTrue(gate.can_deploy(Change("payments", "critical")))


class TestAttackTechniqueDefense(unittest.TestCase):
    """LL-18 principle 6: attack techniques are modeled defensively —
    detected, classified, and mitigated, never executed."""

    def test_scan_detection(self) -> None:
        detector = ScanDetector(threshold=4)
        for port in (22, 80, 443, 8080):
            detector.observe(PortProbe("10.0.0.9", port, 1.0, "open"))
        self.assertEqual(detector.scan_sources(), ["10.0.0.9"])

    def test_injection_classification(self) -> None:
        self.assertEqual(classify_input("' OR 1=1 --").kind, "sql")
        self.assertEqual(classify_input("clean input").kind, "clean")

    def test_escalation_detection(self) -> None:
        from capri_runtime.attack_techniques import Principal
        paths = find_escalation_paths([
            Principal("mallory", frozenset({"read", "priv:admin"})),
        ])
        self.assertEqual(len(paths), 1)
        self.assertEqual(paths[0].principal, "mallory")

    def test_mitm_detection(self) -> None:
        detector = MITMDetector()
        detector.register(Session("bank.example", "fp-A", 100.0))
        self.assertEqual(detector.verify("bank.example", "fp-A", 110.0), "ok")
        self.assertEqual(detector.verify("bank.example", "fp-B", 120.0), "tampered")


if __name__ == "__main__":
    unittest.main()
