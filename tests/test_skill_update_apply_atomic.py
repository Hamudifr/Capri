"""Atomicity, rollback and crash-recovery tests for Layer 28 skill updates."""
from __future__ import annotations

import hashlib
import json
import multiprocessing
import tempfile
import threading
import unittest
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import patch

from skill_update_apply import SkillUpdateApplier


def skill(name: str, section: str) -> str:
    return (
        f"---\nname: {name}\ndescription: A test skill for atomic updates.\n---\n"
        f"## {section}\n\nVerified test content.\n"
    )


def _write_receipt_in_child(skills_dir, memory_dir, results_path, started, finished):
    engine = SkillUpdateApplier(
        skills_dir=skills_dir,
        memory_dir=memory_dir,
        results_path=results_path,
    )
    started.set()
    engine._persist_apply_receipt({
        "transaction_id": "child-skill:" + "e" * 64 + ":" + "f" * 64,
        "skill": "child-skill",
        "before_sha256": "e" * 64,
        "after_sha256": "f" * 64,
        "backup_path": "backup-child",
    })
    finished.set()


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
            with patch.object(self.engine, "_persist_unlocked", side_effect=OSError("receipt disk failure")):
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

    def test_two_appliers_serialize_the_read_to_replace_window(self) -> None:
        first = self.engine
        second = SkillUpdateApplier(
            skills_dir=str(self.root),
            memory_dir=str(self.base),
            results_path=str(self.results),
        )
        first_read = threading.Event()
        release_first = threading.Event()
        second_attempt = threading.Event()
        second_read = threading.Event()
        first_errors = []
        second_results = []
        second_errors = []

        original_first_read = first._read_bytes
        first_paused = False

        def pause_after_initial_read(path: str) -> bytes:
            nonlocal first_paused
            data = original_first_read(path)
            if path == str(self.target) and not first_paused:
                first_paused = True
                first_read.set()
                if not release_first.wait(5):
                    raise TimeoutError("test did not release first writer")
            return data

        original_second_read = second._read_bytes

        def observe_second_read(path: str) -> bytes:
            if path == str(self.target):
                second_read.set()
            return original_second_read(path)

        original_second_lock = second._skill_lock

        @contextmanager
        def observe_second_lock(name: str):
            second_attempt.set()
            with original_second_lock(name):
                yield

        first._read_bytes = pause_after_initial_read
        second._read_bytes = observe_second_read
        second._skill_lock = observe_second_lock

        def apply_first() -> None:
            try:
                first._apply(self.name, self.after)
            except BaseException as exc:
                first_errors.append(exc)

        def apply_second() -> None:
            try:
                second_results.append(second._apply(self.name, self.after))
            except BaseException as exc:
                second_errors.append(exc)

        writer_a = threading.Thread(target=apply_first, name="skill-writer-a")
        writer_b = threading.Thread(target=apply_second, name="skill-writer-b")
        writer_a.start()
        self.assertTrue(first_read.wait(2), "writer A never reached the read/replace window")
        writer_b.start()
        self.assertTrue(second_attempt.wait(2), "writer B never attempted the skill lock")
        self.assertFalse(
            second_read.wait(0.1),
            "writer B read the target while writer A held the per-skill lock",
        )
        release_first.set()
        writer_a.join(5)
        writer_b.join(5)

        self.assertFalse(writer_a.is_alive())
        self.assertFalse(writer_b.is_alive())
        self.assertEqual(first_errors, [])
        self.assertEqual(second_errors, [])
        self.assertEqual(len(second_results), 1)
        self.assertTrue(second_results[0]["recovered_existing_target"])
        self.assertEqual(self.target.read_text(encoding="utf-8"), self.after)

    def test_applied_archive_preserves_prior_revision_without_collision(self) -> None:
        applied_dir = self.root / "_applied"
        applied_dir.mkdir()
        legacy = applied_dir / f"{self.name}.md"
        legacy.write_text("older proposal revision\n", encoding="utf-8")
        pending = self.pending_dir / f"{self.name}.md"

        moved = self.engine._move_pending(self.name)

        revision = self.digest(self.after)
        expected = applied_dir / f"{self.name}-{revision}.md"
        self.assertEqual(moved, str(expected.relative_to(self.root)))
        self.assertEqual(legacy.read_text(encoding="utf-8"), "older proposal revision\n")
        self.assertEqual(expected.read_text(encoding="utf-8"), self.after)
        self.assertFalse(pending.exists())

    def test_applied_archive_retry_is_idempotent_for_same_revision(self) -> None:
        applied_dir = self.root / "_applied"
        applied_dir.mkdir()
        legacy = applied_dir / f"{self.name}.md"
        legacy.write_text(self.after, encoding="utf-8")
        pending = self.pending_dir / f"{self.name}.md"

        moved = self.engine._move_pending(self.name)

        self.assertEqual(moved, str(legacy.relative_to(self.root)))
        self.assertEqual(legacy.read_text(encoding="utf-8"), self.after)
        self.assertFalse(pending.exists())

    def test_apply_receipt_is_idempotent_by_transaction_identity(self) -> None:
        receipt = self.engine._apply(self.name, self.after)
        self.engine._persist_apply_receipt(receipt)
        self.engine._persist_apply_receipt(receipt)
        records = [
            json.loads(line)
            for line in self.results.read_text(encoding="utf-8").splitlines()
        ]
        apply_receipts = [
            item for item in records
            if item.get("type") == "skill_update_apply_receipt"
        ]
        self.assertEqual(len(apply_receipts), 1)
        self.assertEqual(
            apply_receipts[0]["transaction_id"],
            receipt["transaction_id"],
        )

    def test_restore_refuses_to_overwrite_a_later_external_change(self) -> None:
        receipt = self.engine._apply(self.name, self.after)
        external = b"newer independent content\n"
        self.target.write_bytes(external)
        with self.assertRaisesRegex(OSError, "no longer matches"):
            self.engine.restore_from_receipt(receipt)
        self.assertEqual(self.target.read_bytes(), external)

    def test_rollback_rejects_malformed_hashes_and_receipt_identity(self) -> None:
        receipt = self.engine._apply(self.name, self.after)
        receipt["before_sha256"] = "../outside"
        with self.assertRaisesRegex(ValueError, "invalid transaction hashes or identity"):
            self.engine.restore_from_receipt(receipt)
        self.assertEqual(self.target.read_text(encoding="utf-8"), self.after)

    def test_partial_backup_publication_leaves_no_final_or_temp_file(self) -> None:
        with patch("skill_update_apply.os.fsync", side_effect=OSError("simulated disk failure")):
            with self.assertRaisesRegex(OSError, "simulated disk failure"):
                self.engine._write_backup(
                    self.name,
                    self.before.encode("utf-8"),
                    self.digest(self.before),
                )
        backup_dir = self.root / "_backups" / self.name
        self.assertEqual(list(backup_dir.glob("*.SKILL.md")), [])
        self.assertEqual(list(backup_dir.glob(".*.tmp")), [])

    def test_backup_creation_refuses_symlink_ancestor_before_touching_target(self) -> None:
        outside = self.base / "outside"
        outside.mkdir()
        (self.root / "_backups").symlink_to(outside, target_is_directory=True)
        with self.assertRaises(OSError):
            self.engine._write_backup(
                self.name,
                self.before.encode("utf-8"),
                self.digest(self.before),
            )
        self.assertEqual(list(outside.iterdir()), [])

    def test_receipt_ledger_serializes_different_skills(self) -> None:
        second = SkillUpdateApplier(
            skills_dir=str(self.root),
            memory_dir=str(self.base),
            results_path=str(self.results),
        )
        first_entered = threading.Event()
        release_first = threading.Event()
        second_entered = threading.Event()
        first_original = self.engine._persist_unlocked
        second_original = second._persist_unlocked

        def hold_first(report: dict) -> None:
            first_entered.set()
            if not release_first.wait(5):
                raise TimeoutError("test did not release first ledger writer")
            first_original(report)

        def observe_second(report: dict) -> None:
            second_entered.set()
            second_original(report)

        self.engine._persist_unlocked = hold_first
        second._persist_unlocked = observe_second
        errors = []

        def write_first() -> None:
            try:
                self.engine._persist_apply_receipt({
                    "transaction_id": "sample-skill:" + "a" * 64 + ":" + "b" * 64,
                    "skill": "sample-skill",
                    "before_sha256": "a" * 64,
                    "after_sha256": "b" * 64,
                    "backup_path": "backup-a",
                })
            except BaseException as exc:
                errors.append(exc)

        def write_second() -> None:
            try:
                second._persist_apply_receipt({
                    "transaction_id": "other-skill:" + "c" * 64 + ":" + "d" * 64,
                    "skill": "other-skill",
                    "before_sha256": "c" * 64,
                    "after_sha256": "d" * 64,
                    "backup_path": "backup-b",
                })
            except BaseException as exc:
                errors.append(exc)

        one = threading.Thread(target=write_first)
        two = threading.Thread(target=write_second)
        one.start()
        self.assertTrue(first_entered.wait(2))
        two.start()
        self.assertFalse(second_entered.wait(0.1))
        release_first.set()
        one.join(5)
        two.join(5)
        self.assertFalse(one.is_alive())
        self.assertFalse(two.is_alive())
        self.assertEqual(errors, [])
        records = [json.loads(line) for line in self.results.read_text().splitlines()]
        self.assertEqual(len(records), 2)

    def test_receipt_ledger_lock_serializes_separate_processes(self) -> None:
        methods = multiprocessing.get_all_start_methods()
        if "fork" not in methods:
            self.skipTest("POSIX fork is required for this lock inheritance test")
        context = multiprocessing.get_context("fork")
        started = context.Event()
        finished = context.Event()
        with self.engine._ledger_lock():
            process = context.Process(
                target=_write_receipt_in_child,
                args=(
                    str(self.root),
                    str(self.base),
                    str(self.results),
                    started,
                    finished,
                ),
            )
            process.start()
            self.assertTrue(started.wait(3), "child never attempted ledger write")
            self.assertFalse(
                finished.wait(0.2),
                "child wrote receipt while parent held the ledger lock",
            )
        process.join(5)
        self.assertFalse(process.is_alive())
        self.assertEqual(process.exitcode, 0)
        self.assertTrue(finished.is_set())
        records = [json.loads(line) for line in self.results.read_text().splitlines()]
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["skill"], "child-skill")

    def test_run_skips_pending_item_moved_by_another_runner(self) -> None:
        second = SkillUpdateApplier(
            skills_dir=str(self.root),
            memory_dir=str(self.base),
            results_path=str(self.base / "shared-results.jsonl"),
        )
        first_entered_move = threading.Event()
        release_first_move = threading.Event()
        second_snapshotted = threading.Event()
        original_move = self.engine._move_pending
        original_load = second._load_pending

        def pause_first_move(name: str):
            first_entered_move.set()
            if not release_first_move.wait(5):
                raise TimeoutError("test did not release first pending move")
            return original_move(name)

        def observe_second_snapshot():
            items = original_load()
            second_snapshotted.set()
            return items

        self.engine._move_pending = pause_first_move
        second._load_pending = observe_second_snapshot
        self.engine._loop_recheck = lambda: []
        second._loop_recheck = lambda: []
        first_reports = []
        second_reports = []
        errors = []

        def run_first() -> None:
            try:
                first_reports.append(self.engine.run())
            except BaseException as exc:
                errors.append(exc)

        def run_second() -> None:
            try:
                second_reports.append(second.run())
            except BaseException as exc:
                errors.append(exc)

        one = threading.Thread(target=run_first)
        two = threading.Thread(target=run_second)
        one.start()
        self.assertTrue(first_entered_move.wait(3))
        two.start()
        self.assertTrue(second_snapshotted.wait(3))
        release_first_move.set()
        one.join(5)
        two.join(5)
        self.assertFalse(one.is_alive())
        self.assertFalse(two.is_alive())
        self.assertEqual(errors, [])
        self.assertEqual(len(first_reports[0]["applied"]), 1)
        self.assertEqual(second_reports[0]["applied"], [])
        self.assertEqual(second_reports[0]["refused"], [])
        self.assertFalse((self.pending_dir / f"{self.name}.md").exists())

    def test_directory_chain_fsyncs_each_parent_after_creation(self) -> None:
        events = []
        original_mkdir = __import__("os").mkdir
        original_fsync = __import__("os").fsync

        def record_mkdir(path, mode=0o777, *, dir_fd=None):
            parent_inode = __import__("os").fstat(dir_fd).st_ino
            result = original_mkdir(path, mode, dir_fd=dir_fd)
            events.append(("mkdir", path, parent_inode))
            return result

        def record_fsync(descriptor):
            events.append(("fsync", __import__("os").fstat(descriptor).st_ino))
            return original_fsync(descriptor)

        with patch("skill_update_apply.os.mkdir", side_effect=record_mkdir):
            with patch("skill_update_apply.os.fsync", side_effect=record_fsync):
                self.engine._ensure_directory_chain(
                    str(self.root), "_backups", self.name
                )

        root_inode = self.root.stat().st_ino
        backup_inode = (self.root / "_backups").stat().st_ino
        first_mkdir = events.index(("mkdir", "_backups", root_inode))
        first_sync = events.index(("fsync", root_inode))
        second_mkdir = events.index(("mkdir", self.name, backup_inode))
        second_sync = events.index(("fsync", backup_inode))
        self.assertLess(first_mkdir, first_sync)
        self.assertLess(first_sync, second_mkdir)
        self.assertLess(second_mkdir, second_sync)

    def test_directory_chain_retry_resyncs_previously_created_entry(self) -> None:
        with patch("skill_update_apply.os.fsync", side_effect=OSError("simulated parent fsync failure")):
            with self.assertRaisesRegex(OSError, "simulated parent fsync failure"):
                self.engine._ensure_directory_chain(str(self.root), "_backups")

        self.assertTrue((self.root / "_backups").is_dir())
        with patch("skill_update_apply.os.fsync", wraps=__import__("os").fsync) as sync:
            self.engine._ensure_directory_chain(str(self.root), "_backups")
        sync.assert_called_once()

    def test_receipt_ledger_rejects_symlink_destination(self) -> None:
        outside = self.base / "outside-ledger.jsonl"
        outside.write_text("untouched\\n", encoding="utf-8")
        self.results.symlink_to(outside)

        with self.assertRaises(OSError):
            self.engine._persist({"type": "test_receipt"})

        self.assertEqual(outside.read_text(encoding="utf-8"), "untouched\\n")
        self.assertTrue(self.results.is_symlink())

    def test_receipt_ledger_rejects_symlink_parent(self) -> None:
        outside = self.base / "outside-dir"
        outside.mkdir()
        target = outside / "ledger.jsonl"
        parent_link = self.base / "linked-dir"
        parent_link.symlink_to(outside, target_is_directory=True)
        engine = SkillUpdateApplier(
            skills_dir=str(self.root),
            memory_dir=str(self.base),
            results_path=str(parent_link / "ledger.jsonl"),
        )

        with self.assertRaises(OSError):
            engine._persist({"type": "test_receipt"})

        self.assertFalse(target.exists())

    def test_unsafe_skill_name_is_rejected(self) -> None:
        with self.assertRaisesRegex(ValueError, "invalid skill name"):
            self.engine._apply("../outside", self.after)


if __name__ == "__main__":
    unittest.main()
