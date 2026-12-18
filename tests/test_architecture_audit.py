"""Tests for capri_runtime.architecture_audit - 12-layer stack audit."""
from __future__ import annotations

import unittest

from capri_runtime.architecture_audit import (
    ALL_LAYERS,
    AuditFinding,
    AuditLedger,
    ArchitectureAudit,
    ArchitectureAuditError,
    Layer,
    Severity,
    build_audit,
)


def _f(symptom="s", mechanism="m", layer=Layer.SYSTEM_PROMPT, root="r",
       evidence="", sev=Severity.MEDIUM, conf=0.5):
    return AuditFinding(symptom, mechanism, layer, root, evidence, sev, conf)


class LayerTests(unittest.TestCase):

    def test_twelve_layers(self) -> None:
        self.assertEqual(len(ALL_LAYERS), 12)
        self.assertIn(Layer.HIDDEN_REPAIR_LOOPS, ALL_LAYERS)
        self.assertIn(Layer.PERSISTENCE, ALL_LAYERS)


class AuditFindingTests(unittest.TestCase):

    def test_valid(self) -> None:
        f = _f()
        self.assertEqual(f.layer, Layer.SYSTEM_PROMPT)

    def test_invalid_layer_rejected(self) -> None:
        with self.assertRaises(ArchitectureAuditError):
            _f(layer="system_prompt")

    def test_invalid_severity_rejected(self) -> None:
        with self.assertRaises(ArchitectureAuditError):
            _f(sev="medium")

    def test_invalid_confidence_rejected(self) -> None:
        with self.assertRaises(ArchitectureAuditError):
            _f(conf=1.5)


class BuildAuditTests(unittest.TestCase):

    def test_ranking_by_severity(self) -> None:
        findings = (
            _f(sev=Severity.LOW),
            _f(sev=Severity.CRITICAL, conf=0.9),
            _f(sev=Severity.MEDIUM),
            _f(sev=Severity.HIGH),
        )
        audit = build_audit("target", findings)
        self.assertEqual(
            [r.severity for r in audit.ranked_findings],
            [Severity.CRITICAL, Severity.HIGH, Severity.MEDIUM, Severity.LOW],
        )

    def test_confidence_tiebreak_within_severity(self) -> None:
        findings = (
            _f(sev=Severity.HIGH, conf=0.6),
            _f(sev=Severity.HIGH, conf=0.9),
        )
        audit = build_audit("t", findings)
        self.assertEqual(audit.ranked_findings[0].confidence, 0.9)

    def test_highest_severity(self) -> None:
        audit = build_audit("t", (_f(sev=Severity.HIGH), _f(sev=Severity.CRITICAL)))
        self.assertIs(audit.highest_severity, Severity.CRITICAL)

    def test_empty_highest_is_none(self) -> None:
        audit = build_audit("t", ())
        self.assertIsNone(audit.highest_severity)
        self.assertEqual(audit.ranked_findings, ())

    def test_findings_at(self) -> None:
        findings = (_f(sev=Severity.HIGH), _f(sev=Severity.HIGH),
                    _f(sev=Severity.LOW))
        audit = build_audit("t", findings)
        self.assertEqual(len(audit.findings_at(Severity.HIGH)), 2)
        self.assertEqual(len(audit.findings_at(Severity.LOW)), 1)
        with self.assertRaises(ArchitectureAuditError):
            audit.findings_at("high")

    def test_invalid_inputs_rejected(self) -> None:
        with self.assertRaises(ArchitectureAuditError):
            build_audit("", (_f(),))
        with self.assertRaises(ArchitectureAuditError):
            build_audit("t", "not-a-tuple")
        with self.assertRaises(ArchitectureAuditError):
            build_audit("t", (_f(),), fix_plan=("ok", 5))


class AuditLedgerTests(unittest.TestCase):

    def test_record_and_retrieve(self) -> None:
        led = AuditLedger(max_size=4)
        audit = led.record("target", (_f(sev=Severity.CRITICAL),))
        self.assertIsInstance(audit, ArchitectureAudit)
        self.assertEqual(led.count(), 1)
        self.assertEqual(led.all(), (audit,))

    def test_bounded_fifo(self) -> None:
        led = AuditLedger(max_size=2)
        for i in range(4):
            led.record(f"t{i}", (_f(),))
        self.assertEqual(led.count(), 2)
        self.assertEqual([a.target for a in led.all()], ["t2", "t3"])

    def test_invalid_max_size_rejected(self) -> None:
        with self.assertRaises(ArchitectureAuditError):
            AuditLedger(max_size=0)
        with self.assertRaises(ArchitectureAuditError):
            AuditLedger(max_size=100)


if __name__ == "__main__":
    unittest.main()
