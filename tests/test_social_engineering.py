"""Tests for S60 — social-engineering defense."""

from __future__ import annotations

import unittest

from capri_runtime.social_engineering import (
    BECSignals,
    Pretext,
    StaffProfile,
    TrainingProgram,
    analyze_pretext,
    bec_signals_from_message,
    detect_bec,
)


class TestPretext(unittest.TestCase):
    def test_clean_pretext(self) -> None:
        pretext = Pretext("support", "help.example.com",
                          "Hello, your ticket 42 has been resolved.")
        report = analyze_pretext(pretext, {"help.example.com"})
        self.assertFalse(report.suspicious)
        self.assertEqual(report.risk_score, 0)

    def test_suspicious_pretext(self) -> None:
        pretext = Pretext("ceo", "evil-mail.example",
                          "URGENT: your account will be suspended, "
                          "confirm your identity immediately.")
        report = analyze_pretext(pretext, {"help.example.com"})
        self.assertTrue(report.suspicious)
        joined = "; ".join(report.red_flags)
        self.assertIn("unknown claimed domain", joined)
        self.assertIn("urgency", joined)
        self.assertIn("threat", joined)
        self.assertIn("impersonation", joined)
        self.assertIn("vague", joined)


class TestBEC(unittest.TestCase):
    def test_bec_likely(self) -> None:
        signals = BECSignals(payment_redirection=True, external_sender=True,
                             secrecy_demand=True)
        report = detect_bec(signals)
        self.assertEqual(report.verdict, "bec_likely")

    def test_benign(self) -> None:
        report = detect_bec(BECSignals())
        self.assertEqual(report.verdict, "benign")

    def test_message_signals(self) -> None:
        signals = bec_signals_from_message(
            "Please wire the payment to the new account, keep this confidential.",
            sender_external=True,
        )
        self.assertTrue(signals.payment_redirection)
        self.assertTrue(signals.secrecy_demand)
        self.assertTrue(signals.external_sender)
        self.assertEqual(detect_bec(signals).verdict, "bec_likely")


class TestTraining(unittest.TestCase):
    def test_susceptibility(self) -> None:
        self.assertEqual(StaffProfile("a", risk_score=80).susceptibility, "high")
        self.assertEqual(StaffProfile("b", risk_score=50).susceptibility, "medium")
        self.assertEqual(StaffProfile("c", risk_score=10).susceptibility, "low")

    def test_training_reduces_risk(self) -> None:
        staff = StaffProfile("a", risk_score=80)
        self.assertEqual(staff.susceptibility, "high")
        program = TrainingProgram([staff])
        program.train(3)  # advance to level 3
        self.assertEqual(staff.susceptibility, "low")  # 80 - 45

    def test_program_tracking(self) -> None:
        program = TrainingProgram([
            StaffProfile("risky", risk_score=90),
            StaffProfile("safe", risk_score=10),
        ])
        program.train(1)
        high = program.high_risk_staff()
        self.assertEqual([p.name for p in high], ["risky"])
        self.assertGreater(program.average_susceptibility(), 0.0)


if __name__ == "__main__":
    unittest.main()
