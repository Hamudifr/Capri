"""S61 — security training corpus: malware, forensics, risk, API,
supply chain, social engineering.

The fourth security training corpus, tying the S55–S60 modules together
through realistic application scenarios: malware triage to verdict, a
forensic timeline with tamper-evident custody, quantitative risk
prioritization, signed API requests, supply-chain verification, and
social-engineering defense.
"""

from __future__ import annotations

import unittest

from capri_runtime.malware_analysis import (
    BehaviorEvent, BehaviorReport, PEHeader, analyze_header,
    analyze_sample, extract_strings, extract_suspicious_imports, infer_family,
)
from capri_runtime.digital_forensics import (
    ChainOfCustody, CustodyTransfer, EvidenceArtifact, reconstruct_timeline,
    verify_chain,
)
from capri_runtime.security_metrics import (
    Asset, Risk, RiskRegister, compute_metrics, heat_map_band,
)
from capri_runtime.api_security import (
    APIKey, APIKeyStore, RequestVerifier, sign_request, sanitize_body,
)
from capri_runtime.supply_chain import (
    ArtifactProvenance, DependencySpec, SBOMEntry, Vendor, VendorRegister,
    is_pinned, scan_sbom, sign_artifact, validate_pins, verify_signature,
)
from capri_runtime.social_engineering import (
    Pretext, StaffProfile, TrainingProgram, analyze_pretext,
    bec_signals_from_message, detect_bec,
)


class TestMalwareTriage(unittest.TestCase):
    """LL-17 principle 1: a sample is triaged from static hints, sandbox
    behavior, and a family inference into a verdict."""

    def test_full_triage_flow(self) -> None:
        # 1. Static header triage.
        header = PEHeader("sample.bin", is_pe=True, machine="x86",
                          subsystem="console", num_sections=5)
        triage = analyze_header(header)
        self.assertEqual(triage["machine"], "x86")

        # 2. Sandbox behavioral observation.
        behaviors = BehaviorReport()
        for kind in ("file_write", "file_delete", "persistence"):
            behaviors.add(BehaviorEvent(kind, "observed"))
        self.assertEqual(infer_family(behaviors), "ransomware")

        # 3. Verdict with severity.
        result = analyze_sample("sample.bin", behaviors)
        self.assertEqual(result.verdict, "suspicious")
        self.assertEqual(result.family, "ransomware")

    def test_static_hints(self) -> None:
        data = b"CreateProcess ShellExecute\x00tool.exe"
        self.assertIn("CreateProcess", extract_suspicious_imports(data))
        self.assertIn("tool.exe", extract_strings(data))


class TestForensicTimeline(unittest.TestCase):
    """LL-17 principle 2: forensics is integrity + order — a timeline
    with a tamper-evident chain of custody proves what happened."""

    def test_timeline_with_custody(self) -> None:
        # Reconstruct the event timeline from disk evidence.
        timeline = reconstruct_timeline([
            EvidenceArtifact("login.dat", "disk", 100.0, b"e1"),
            EvidenceArtifact("auth.log", "disk", 200.0, b"e2"),
            EvidenceArtifact("session.reg", "registry", 300.0, b"e3"),
        ])
        events = timeline.sorted_events()
        self.assertEqual([e.name for e in events],
                         ["login.dat", "auth.log", "session.reg"])
        self.assertEqual(timeline.gaps(), [])

        # Chain of custody: every transfer linked, integrity intact.
        chain = ChainOfCustody("evidence-1", timeline.artifacts[0].digest)
        chain.record_transfer(CustodyTransfer("collector", "analyst", 150.0, "s1"))
        report = verify_chain(chain, timeline.artifacts[0].digest)
        self.assertTrue(report["integrity_ok"])
        self.assertTrue(report["chain_complete"])

    def test_tampering_breaks_integrity(self) -> None:
        timeline = reconstruct_timeline([EvidenceArtifact("f", "disk", 1.0, b"orig")])
        chain = ChainOfCustody("e1", timeline.artifacts[0].digest)
        chain.record_transfer(CustodyTransfer("collector", "analyst", 2.0, "s1"))
        self.assertFalse(verify_chain(chain, "different")["integrity_ok"])


class TestQuantitativeRisk(unittest.TestCase):
    """LL-17 principle 3: risk is priced, not guessed — SLE/ALE drive
    treatment decisions and a heat map ranks them."""

    def test_risk_treatment_flow(self) -> None:
        # An expensive asset with frequent loss: ALE drives mitigation.
        risk = Risk("data breach", Asset("customer-db", 200000.0),
                    "attackers", "exposed endpoint", frequency=2.0, exposure_factor=0.5)
        self.assertEqual(risk.sle, 100000.0)
        self.assertEqual(risk.ale, 200000.0)
        self.assertEqual(risk.treatment, "mitigate")
        risk.apply_controls(0.75)  # patch + MFA
        self.assertEqual(risk.residual_ale, 50000.0)

    def test_register_prioritization(self) -> None:
        register = RiskRegister()
        register.add(Risk("big", Asset("a", 100000.0), "t", "v", 1.0, 0.5))
        register.add(Risk("small", Asset("b", 1000.0), "t", "v", 1.0, 0.1))
        self.assertEqual(register.top_risks(1)[0].name, "big")
        self.assertGreater(register.total_ale(), 0.0)

    def test_metrics_snapshot(self) -> None:
        snap = compute_metrics(
            detection_times=[10, 20], containment_times=[30, 50],
            resolution_times=[100, 300], alert_volume=8,
        )
        self.assertEqual(snap.mttd, 15.0)
        self.assertEqual(snap.mttr, 200.0)

    def test_heat_map_ranks(self) -> None:
        self.assertEqual(heat_map_band(5, 5), "critical")
        self.assertEqual(heat_map_band(1, 1), "low")


class TestAPIAndSupplyChain(unittest.TestCase):
    """LL-17 principle 4: APIs are authenticated, signed, and limited;
    supply chains are pinned, signed, and provenance-checked."""

    def test_signed_api_request(self) -> None:
        request = sign_request("POST", "/v1/orders", '{"qty": 1}',
                               "secret", now=1000.0, nonce="n1")
        verifier = RequestVerifier("secret")
        self.assertTrue(verifier.verify(request, now=1000.0))
        self.assertFalse(verifier.verify(request, now=1005.0))  # replay

    def test_api_keys_scoped(self) -> None:
        store = APIKeyStore()
        store.register(APIKey("key-1", "billing", frozenset({"read"})))
        self.assertEqual(store.authenticate("key-1", "read"), "billing")

    def test_mass_assignment_blocked(self) -> None:
        body = {"name": "alice", "is_admin": True}
        clean = sanitize_body(frozenset({"name"}), body)
        self.assertNotIn("is_admin", clean)

    def test_supply_chain_verification(self) -> None:
        # Pinning: exact versions only.
        self.assertTrue(is_pinned(DependencySpec("flask", "==2.0.0")))
        unpinned = validate_pins([
            DependencySpec("flask", "==2.0.0"),
            DependencySpec("requests", "^2.0.0"),
        ])
        self.assertEqual([s.name for s in unpinned], ["requests"])

        # SBOM scan flags unpinned entries.
        scan = scan_sbom([SBOMEntry("flask", "2.0.0", pinned=True),
                          SBOMEntry("requests", "2.30.0", pinned=False)])
        self.assertFalse(scan.is_clean())

        # Artifact signature + provenance acceptance.
        sig = sign_artifact("pkg", b"content", "secret")
        self.assertTrue(verify_signature(sig, b"content", "secret"))
        provenance = ArtifactProvenance("pkg", level=2, signed=True)
        self.assertTrue(provenance.accepted)

    def test_vendor_acceptance(self) -> None:
        register = VendorRegister()
        register.add(Vendor("v1", 10, has_soc2=True, provenance_level=2))
        register.add(Vendor("v2", 85, has_soc2=True, provenance_level=2))
        self.assertEqual(register.unacceptable(), ["v2"])


class TestSocialEngineeringDefense(unittest.TestCase):
    """LL-17 principle 5: people are a control — pretexts are scored,
    BEC is detected, and training reduces susceptibility."""

    def test_pretext_scoring(self) -> None:
        pretext = Pretext("ceo", "unknown.example",
                          "URGENT: your account will be suspended, "
                          "confirm your identity immediately.")
        report = analyze_pretext(pretext, {"known.example"})
        self.assertTrue(report.suspicious)

    def test_bec_detection(self) -> None:
        signals = bec_signals_from_message(
            "Wire the payment to the new account, keep this confidential.",
            sender_external=True,
        )
        self.assertEqual(detect_bec(signals).verdict, "bec_likely")

    def test_training_reduces_risk(self) -> None:
        program = TrainingProgram([StaffProfile("risky", risk_score=90)])
        self.assertEqual(program.high_risk_staff()[0].name, "risky")
        program.train(3)
        self.assertEqual(program.high_risk_staff(), [])


if __name__ == "__main__":
    unittest.main()
