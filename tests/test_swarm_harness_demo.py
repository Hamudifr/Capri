"""Tests for the max swarm harness live demo (scripts/swarm_harness_demo.py).

The demo is the "see it in action" companion: it runs the harness at full
scale (100 agents / 200 tasks) and exercises both the verified and the
fail-closed paths. These tests keep it working against the real runtime.
"""
from __future__ import annotations

import io
import unittest
from contextlib import redirect_stdout

from scripts.swarm_harness_demo import main


class SwarmHarnessDemoTests(unittest.TestCase):
    def test_demo_runs_end_to_end_and_asserts_both_paths(self) -> None:
        buf = io.StringIO()
        with redirect_stdout(buf):
            main()
        output = buf.getvalue()
        # Max run verified at full scale.
        self.assertIn("dispatch_mode   : parallel", output)
        self.assertIn("status          : verified", output)
        self.assertIn("100 agents · 200 tasks · parallel · verified", output)
        # Fail-closed path: one refutation fails the swarm.
        self.assertIn("199 verified / 1 refuted", output)
        self.assertIn("status          : failed", output)
        # Both receipts carry a 64-char hex digest.
        import re
        digests = re.findall(r"trace_digest    : ([0-9a-f]{64})", output)
        self.assertEqual(len(digests), 2)
        self.assertIn("OK — max swarm harness demo complete", output)


if __name__ == "__main__":
    unittest.main()
