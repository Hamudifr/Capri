"""Tests for the max swarm harness live demo (scripts/swarm_harness_demo.py).

The demo is the "see it in action" companion: it runs the harness at
max-mode full scale and exercises the verified, fail-closed and batch paths.
These tests keep it working against the real runtime.
"""
from __future__ import annotations

import io
import re
import unittest
from contextlib import redirect_stdout

from capri_runtime.swarm_harness import SWARM_MAX_AGENTS, SWARM_MAX_TASKS
from scripts.swarm_harness_demo import main


class SwarmHarnessDemoTests(unittest.TestCase):
    def test_demo_runs_end_to_end_and_asserts_all_paths(self) -> None:
        buf = io.StringIO()
        with redirect_stdout(buf):
            main()
        output = buf.getvalue()
        # Max run: full-scale verified, parallel dispatch.
        self.assertIn(f"fleet_size      : {SWARM_MAX_AGENTS} agents", output)
        self.assertIn(f"task_count      : {SWARM_MAX_TASKS} tasks", output)
        self.assertIn("dispatch_mode   : parallel", output)
        self.assertIn(
            f"{SWARM_MAX_AGENTS} agents · {SWARM_MAX_TASKS} tasks · "
            "parallel · verified",
            output,
        )
        # Fail-closed path: one refutation fails the swarm.
        self.assertIn(
            f"{SWARM_MAX_TASKS - 1} verified / 1 refuted", output
        )
        self.assertIn("status          : failed", output)
        # Max batch: digest-chained batch receipt.
        self.assertIn("MAX SWARM HARNESS — BATCH RECEIPT", output)
        self.assertIn("3 goals", output)
        self.assertIn("batch status    : verified", output)
        # Both per-goal receipts and the batch carry 64-char hex digests.
        digests = re.findall(r"trace_digest    : ([0-9a-f]{64})", output)
        self.assertEqual(len(digests), 2)
        batch_digests = re.findall(
            r"batch digest    : ([0-9a-f]{64})", output
        )
        self.assertEqual(len(batch_digests), 1)
        self.assertIn("OK — max swarm harness demo complete", output)


if __name__ == "__main__":
    unittest.main()
