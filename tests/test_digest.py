import json
import os
import tempfile
import unittest
from datetime import datetime, timezone

from digest import MemoryDigest, run_digest


class DigestTests(unittest.TestCase):
    def test_empty_memory_is_honest_quiet(self):
        with tempfile.TemporaryDirectory() as d:
            report = run_digest(d, days=7)
            self.assertEqual(report["activity"]["total_events"], 0)
            self.assertTrue(report["activity"]["quiet_days"])
            self.assertEqual(report["class_activity"], {})
            self.assertEqual(report["learnings"]["signals_adopted"], 0)

    def test_ledger_events_counted_from_persisted_record(self):
        with tempfile.TemporaryDirectory() as d:
            now = datetime.now(timezone.utc).isoformat()
            with open(os.path.join(d, "skill_usage_ledger.jsonl"), "w") as f:
                f.write(json.dumps({"timestamp": now, "event": "solve"}) + "\n")
                f.write("not json\n")
            report = MemoryDigest(d).run(days=7)
            self.assertEqual(report["activity"]["total_events"], 1)


if __name__ == "__main__":
    unittest.main()
