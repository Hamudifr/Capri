"""Atomicity, rollback and crash-recovery tests for Layer 28 skill updates."""
from __future__ import annotations

import hashlib
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from skill_update_apply import SkillUpdateApplier


def skill(name: str, section: str) -> str:
    return (
        f"---\nname: {name}\ndescription: A test skill for atomic updates.\n---\n"
        f"## {section}\n\nVerified test content.\n"
    )


class SkillUpdateAtomicTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.base = Path(self.temp.name)
        self.root = self.base / "skills"
        self.root.mkdir()
        self.name = "sample-skill"
        self.skill_dir = self.root / self.name
        self.skill_dir.mkdir()
        self.target = self.skill_dir / "SKILL.md"
        self.before = skill(self.name, "Original")
        self.after = skill(self.name, "Updated")
        self.target.write_text(self.before, encoding="utf-8")
        self.pending_dir = self.root / "_pending_updates"
        self.pending_dir.mkdir()
        (self.pending_dir / f"{self.name}.md").write_text(
            self.after, encoding="utf-8"
        )
        self.results = self.base / "results.jsonl"
        self.engine = SkillUpdateApplier(
            skills_dir=str(self.root),
            memory_dir=str(self.base),
            results_path=str(self.results),
        )

    def tearDown(self) -> None:
        self.temp.cleanup()

    @staticmethod
    def digest(value: str) -> str:
        return hashlib.sha256(value.encode("utf-8")).hexdigest()

    def test_apply_persists_exact_content_addressed_backup(self) -> None:
        receipt = self.engine._apply(self.name, self.after)
        backup = self.root / receipt["backup_path"]
        self.assertEqual(backup.read_bytes(), self.before.encode("utf-8"))
        self.assertEqual(receipt["before_sha256"], self.digest(self.before))
        self.assertEqual(receipt["after_sha256"], self.digest(self.after))
        self.assertEqual(self.target.read_text(encoding="utf-8"), self.after)

    def test_receipt_restores_exact_prior_bytes(self) -> None:
        receipt = self.engine._apply(self.name, self.after)
        restored = self.engine.restore_from_receipt(receipt)
        self.assertEqual(restored["action"], "restored")
        self.assertEqual(self.target.read_bytes(), self.before.encode("utf-8"))
        self.assertEqual(restored["restored_sha256"], self.digest(self.before))
        self.assertIn('"type": "skill_update_rollback_receipt"', self.results.read_text())

    def test_atomic_replace_failure_leaves_original_target_intact(self) -> None:
        with patch("skill_update_apply.os.replace", side_effect=OSError("simulated replace failure")):
            with self.assertRaises(OSError):
                self.engine._apply(self.name, self.after)
        self.assertEqual(self.target.read_bytes(), self.before.encode("utf-8"))
        backups = list((self.root / "_backups" / self.name).glob("*.SKILL.md"))
        self.assertEqual(len(backups), 1)
        self.assertEqual(backups[0].read_bytes(), self.before.encode("utf-8"))

    def test_retry_after_receipt_failure_recovers_original_backup(self) -> None:
        with patch.object(self.engine, "_loop_recheck", return_value=[]):
            with patch.object(self.engine, "_persist", side_effect=OSError("receipt disk failure")):
                with self.assertRaises(OSError):
                    self.engine.run()

            self.assertEqual(self.target.read_text(encoding="utf-8"), self.after)
            self.assertTrue((self.pending_dir / f"{self.name}.md").exists())

            report = self.engine.run()

        receipt = report["applied"][0]
        backup = self.root / receipt["backup_path"]
        self.assertTrue(receipt["recovered_existing_target"])
        self.assertEqual(backup.read_bytes(), self.before.encode("utf-8"))
        self.assertFalse((self.pending_dir / f"{self.name}.md").exists())
        self.assertTrue((self.root / "_applied" / f"{self.name}.md").exists())

    def test_unexpected_intervening_change_is_never_overwritten(self) -> None:
        target = self.engine._target_skill_path(self.name)
        before = self.before.encode("utf-8")
        before_hash = self.digest(self.before)
        after_hash = self.digest(self.after)
        backup = self.engine._write_backup(self.name, before, before_hash)
        self.engine._write_transaction(
            self.name, before_hash, after_hash, backup
        )
        unexpected = b"changed by another writer\n"
        self.target.write_bytes(unexpected)

        with self.assertRaisesRegex(OSError, "changed after transaction preparation"):
            self.engine._apply(self.name, self.after)
        self.assertEqual(self.target.read_bytes(), unexpected)

    def test_restore_refuses_to_overwrite_a_later_external_change(self) -> None:
        receipt = self.engine._apply(self.name, self.after)
        external = b"newer independent content\n"
        self.target.write_bytes(external)
        with self.assertRaisesRegex(OSError, "no longer matches"):
            self.engine.restore_from_receipt(receipt)
        self.assertEqual(self.target.read_bytes(), external)

    def test_unsafe_skill_name_is_rejected(self) -> None:
        with self.assertRaisesRegex(ValueError, "invalid skill name"):
            self.engine._apply("../outside", self.after)


if __name__ == "__main__":
    unittest.main()
