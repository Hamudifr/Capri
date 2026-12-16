"""Security regressions for memory-derived skill adoption proposals."""
from __future__ import annotations

import json
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path

from skill_adoption import SkillAdoptionEngine
from skill_evolution import SkillEvolutionEngine


def proposal(name: str, *, kind: str = "new", body: str | None = None) -> dict:
    content = body or (
        f"---\nname: {name}\ndescription: A validated test skill for safe adoption.\n---\n"
        "## Purpose\n\nA small test body.\n"
    )
    return {"name": name, "kind": kind, "skill_md": content, "verdict": "proposed"}


class SkillAdoptionSecurityTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name) / "skills"
        self.root.mkdir()
        self.engine = SkillAdoptionEngine(
            skills_dir=str(self.root),
            memory_dir=self.temp.name,
            ledger_path="missing-ledger.jsonl",
            results_path=str(Path(self.temp.name) / "results.jsonl"),
        )

    def tearDown(self) -> None:
        self.temp.cleanup()

    def test_traversal_name_is_rejected_without_writing_outside_root(self) -> None:
        outside = Path(self.temp.name) / "outside"
        result = self.engine._adopt_new(proposal("../outside"))
        self.assertEqual(result["action"], "rejected")
        self.assertFalse(outside.exists())

    def test_absolute_path_name_is_rejected(self) -> None:
        outside = Path(self.temp.name) / "outside"
        result = self.engine._adopt_new(proposal(str(outside)))
        self.assertEqual(result["action"], "rejected")
        self.assertFalse(outside.exists())

    def test_existing_skill_directory_is_never_overwritten(self) -> None:
        existing = self.root / "trusted-skill"
        existing.mkdir()
        target = existing / "SKILL.md"
        original = b"trusted original bytes\n"
        target.write_bytes(original)
        result = self.engine._adopt_new(proposal("trusted-skill"))
        self.assertEqual(result["action"], "rejected")
        self.assertEqual(target.read_bytes(), original)

    def test_invalid_frontmatter_is_rejected_before_creation(self) -> None:
        result = self.engine._adopt_new(proposal(
            "valid-name", body="---\nname: other-name\ndescription: mismatch\n---\nbody"
        ))
        self.assertEqual(result["action"], "rejected")
        self.assertFalse((self.root / "valid-name").exists())

    def test_pending_update_collision_preserves_existing_bytes(self) -> None:
        first = proposal("existing-skill", kind="update")
        second = proposal(
            "existing-skill", kind="update",
            body="---\nname: existing-skill\ndescription: Another valid description.\n---\n"
                 "## Different proposal\n",
        )
        accepted = self.engine._hold_update(first)
        pending = self.root / "_pending_updates" / "existing-skill.md"
        original = pending.read_bytes()
        rejected = self.engine._hold_update(second)
        self.assertEqual(accepted["status"], "created")
        self.assertEqual(rejected["action"], "rejected")
        self.assertEqual(pending.read_bytes(), original)

    def test_rejected_proposal_is_written_to_durable_run_receipt(self) -> None:
        ledger = Path(self.temp.name) / "skill_evolution_results.jsonl"
        ledger.write_text(
            json.dumps({"proposals": [proposal("../outside")]}) + "\n",
            encoding="utf-8",
        )
        self.engine.ledger_path = str(ledger)
        report = self.engine.run()
        self.assertEqual(len(report["rejected"]), 1)
        persisted = Path(self.engine.results_path).read_text(encoding="utf-8")
        self.assertIn('"action": "rejected"', persisted)

    def test_pending_directory_symlink_cannot_escape_skills_root(self) -> None:
        outside = Path(self.temp.name) / "outside"
        outside.mkdir()
        (self.root / "_pending_updates").symlink_to(outside, target_is_directory=True)
        result = self.engine._hold_update(proposal("existing-skill", kind="update"))
        self.assertEqual(result["action"], "rejected")
        self.assertEqual(list(outside.iterdir()), [])

    def test_receipt_fsync_failure_is_not_reported_as_success(self) -> None:
        with patch("skill_adoption.os.fsync", side_effect=OSError("disk flush failed")):
            with self.assertRaises(OSError):
                self.engine._persist({"action": "rejected", "skill": "unsafe"})

    def test_identical_pending_update_retry_is_idempotent(self) -> None:
        item = proposal("existing-skill", kind="update")
        first = self.engine._hold_update(item)
        second = self.engine._hold_update(item)
        self.assertEqual(first["status"], "created")
        self.assertEqual(second["status"], "already_present_identical")
        self.assertEqual(
            len(list((self.root / "_pending_updates").glob("*.md"))), 1
        )

    def test_digest_class_labels_cannot_become_unsafe_skill_names(self) -> None:
        candidates = SkillEvolutionEngine._digest_candidates([{
            "class_activity": {
                "../escape": {"runs": 10, "optimal": 0},
                "safe-class": {"runs": 10, "optimal": 0},
                "Bad Name": {"runs": 10, "optimal": 0},
            }
        }])
        self.assertEqual([item["name"] for item in candidates], ["capri-solve-safe-class"])

    def test_malformed_digest_counts_are_ignored(self) -> None:
        candidates = SkillEvolutionEngine._digest_candidates([{
            "class_activity": {
                "safe-class": {"runs": "999", "optimal": 0},
                "other-class": {"runs": 10, "optimal": 99},
            }
        }])
        self.assertEqual(candidates, [])


if __name__ == "__main__":
    unittest.main()
