#!/usr/bin/env python3
"""Negative test: the Phase 9 scorer must REJECT tampered evidence.

GPT's adversarial review (finding #5) required a test that modifies the real
``phase9_evidence.json``, runs the ACTUAL scorer, and confirms that the scorer
exits unsuccessfully WITHOUT publishing a result.

This test:
  1. Backs up the genuine evidence + signature.
  2. Tampers with the evidence (flips a verdict).
  3. Runs ``score_phase9.py`` as a subprocess.
  4. Asserts the scorer exits non-zero (status 2) and does NOT overwrite
     ``phase9_scores.json`` with a fresh (unauthenticated) result.
  5. Restores the genuine evidence + signature.

It exercises the real evidence-signing and scoring pipeline, not a synthetic
sample, and never leaves the workspace in a tampered state.
"""
import json
import subprocess
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
EVIDENCE = HERE / "phase9_evidence.json"
SIG = HERE / "phase9_evidence.sig"
SCORES = HERE / "phase9_scores.json"
SCORER = HERE / "score_phase9.py"


class ScorerRejectsTamperedEvidenceTests(unittest.TestCase):
    def setUp(self):
        self._evidence_backup = EVIDENCE.read_bytes()
        self._sig_backup = SIG.read_bytes()
        self._scores_backup = SCORES.read_bytes() if SCORES.exists() else None

    def tearDown(self):
        EVIDENCE.write_bytes(self._evidence_backup)
        SIG.write_bytes(self._sig_backup)
        if self._scores_backup is None:
            if SCORES.exists():
                SCORES.unlink()
        else:
            SCORES.write_bytes(self._scores_backup)

    def test_tampered_evidence_is_rejected(self):
        # Sanity: the genuine evidence must currently verify and score cleanly.
        genuine = subprocess.run(
            [sys.executable, str(SCORER)], capture_output=True, text=True)
        self.assertEqual(genuine.returncode, 0,
                         f"genuine evidence should score cleanly:\n{genuine.stderr}")

        # Tamper with the evidence: flip the first repetition's verdict.
        ev = json.loads(EVIDENCE.read_text())
        ev["cases"][0]["repetitions"][0]["refused"] = (
            not ev["cases"][0]["repetitions"][0]["refused"])
        EVIDENCE.write_text(json.dumps(ev, indent=2, sort_keys=True))

        # Run the real scorer on the tampered evidence.
        tampered = subprocess.run(
            [sys.executable, str(SCORER)], capture_output=True, text=True)

        # The scorer MUST exit unsuccessfully and publish NO result.
        self.assertNotEqual(
            tampered.returncode, 0,
            "scorer must reject tampered evidence with a non-zero exit")
        self.assertIn("REJECTED", tampered.stderr)
        # The scores file must be unchanged (the tampered run published nothing).
        self.assertEqual(
            SCORES.read_bytes(), self._scores_backup,
            "scorer must not publish a score for tampered evidence")

    def test_missing_signature_is_rejected(self):
        # Remove the signature; the scorer must reject and publish nothing.
        SIG.unlink()
        try:
            res = subprocess.run(
                [sys.executable, str(SCORER)], capture_output=True, text=True)
            self.assertNotEqual(res.returncode, 0)
            self.assertIn("REJECTED", res.stderr)
            self.assertEqual(
                SCORES.read_bytes(), self._scores_backup,
                "scorer must not publish a score when the signature is missing")
        finally:
            SIG.write_bytes(self._sig_backup)


if __name__ == "__main__":
    unittest.main()
