"""Direct tests for the shared SQLite online-backup primitive.

``backup_sqlite_database`` backs up five Capri stores (agent_forum, budgets,
goals, memory, tasks) but had no direct coverage — it is a shared correctness
and security-critical primitive. These tests pin the happy path plus every
validation/rejection branch and the failure semantics.
"""
from __future__ import annotations

import os
import sqlite3
import stat
import tempfile
import threading
import unittest

from capri_runtime.sqlite_backup import backup_sqlite_database


class BackupHarness(unittest.TestCase):
    def setUp(self) -> None:
        self.dir = tempfile.mkdtemp(prefix="capri-bk-")
        self.addCleanup(self._cleanup)

    def _cleanup(self) -> None:
        for name in os.listdir(self.dir):
            try:
                os.unlink(os.path.join(self.dir, name))
            except OSError:
                pass
        try:
            os.rmdir(self.dir)
        except OSError:
            pass

    def _make_source(self, rows: int = 2, name: str = "src.sqlite3") -> str:
        path = os.path.join(self.dir, name)
        conn = sqlite3.connect(path)
        conn.execute("CREATE TABLE t(x)")
        conn.executemany("INSERT INTO t VALUES (?)", [(i,) for i in range(rows)])
        conn.commit()
        conn.close()
        return path

    def _lock(self) -> threading.Lock:
        return threading.Lock()

    def _connect(self, path: str):
        conn = sqlite3.connect(path)
        return conn

    def _ok_validate(self, conn: sqlite3.Connection) -> None:
        assert conn.execute("SELECT COUNT(*) FROM t").fetchone()[0] == 2

    def _run(self, src: str, dst: str, *, lock=None, connect=None,
             validate=None, error_type=None, prefix="bk-"):
        return backup_sqlite_database(
            src, dst,
            lock=lock if lock is not None else self._lock(),
            connect=connect if connect is not None else (lambda: self._connect(src)),
            validate_snapshot=validate if validate is not None else self._ok_validate,
            error_type=error_type if error_type is not None else RuntimeError,
            prefix=prefix,
        )


class TestBackupHappyPath(BackupHarness):
    def test_publishes_consistent_snapshot(self) -> None:
        src = self._make_source()
        dst = os.path.join(self.dir, "backup.sqlite3")
        result = self._run(src, dst)
        self.assertEqual(result, os.path.abspath(dst))
        self.assertTrue(os.path.isfile(dst))
        conn = sqlite3.connect(dst)
        self.assertEqual(conn.execute("SELECT * FROM t ORDER BY x").fetchall(), [(0,), (1,)])
        conn.close()

    def test_returns_absolute_destination_path(self) -> None:
        src = self._make_source()
        dst = os.path.join(self.dir, "backup.sqlite3")
        result = self._run(src, dst)
        self.assertTrue(os.path.isabs(result))
        self.assertEqual(result, os.path.abspath(dst))

    def test_copies_committed_wal_content(self) -> None:
        # Commit in WAL mode so the snapshot must include committed WAL content.
        wal_src = os.path.join(self.dir, "wal.sqlite3")
        conn = sqlite3.connect(wal_src)
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("CREATE TABLE t(x)")
        conn.executemany("INSERT INTO t VALUES (?)", [(i,) for i in range(3)])
        conn.commit()
        conn.close()
        dst = os.path.join(self.dir, "wal-backup.sqlite3")

        def validate_three(conn: sqlite3.Connection) -> None:
            assert conn.execute("SELECT COUNT(*) FROM t").fetchone()[0] == 3

        self._run(wal_src, dst, validate=validate_three)
        restored = sqlite3.connect(dst)
        self.assertEqual(restored.execute("SELECT COUNT(*) FROM t").fetchone()[0], 3)
        restored.close()


class TestBackupValidations(BackupHarness):
    def test_empty_destination_rejected(self) -> None:
        src = self._make_source()
        with self.assertRaises(RuntimeError):
            self._run(src, "")

    def test_whitespace_destination_rejected(self) -> None:
        with self.assertRaises(RuntimeError):
            self._run(self._make_source(), "   ")

    def test_destination_equals_source_rejected(self) -> None:
        src = self._make_source()
        with self.assertRaises(RuntimeError):
            self._run(src, src)

    def test_destination_equal_after_abspath_rejected(self) -> None:
        src = self._make_source()
        with self.assertRaises(RuntimeError):
            self._run(src, os.path.join(self.dir, "./src.sqlite3"))

    def test_missing_parent_directory_rejected(self) -> None:
        src = self._make_source()
        dst = os.path.join(self.dir, "nope", "backup.sqlite3")
        with self.assertRaises(RuntimeError):
            self._run(src, dst)

    def test_existing_destination_rejected(self) -> None:
        src = self._make_source()
        dst = os.path.join(self.dir, "backup.sqlite3")
        open(dst, "w").close()
        with self.assertRaises(RuntimeError):
            self._run(src, dst)

    def test_symlink_parent_rejected(self) -> None:
        src = self._make_source()
        real = os.path.join(self.dir, "realdir")
        os.mkdir(real)
        link = os.path.join(self.dir, "linkdir")
        os.symlink(real, link)
        dst = os.path.join(link, "backup.sqlite3")
        with self.assertRaises(RuntimeError):
            self._run(src, dst)

    def test_parent_not_directory_rejected(self) -> None:
        src = self._make_source()
        not_a_dir = os.path.join(self.dir, "afile.txt")
        with open(not_a_dir, "w") as fh:
            fh.write("x")
        # Parent path points at a file, not a directory.
        with self.assertRaises(RuntimeError):
            self._run(src, os.path.join(not_a_dir, "backup.sqlite3"))


class TestBackupFailureSemantics(BackupHarness):
    def test_validator_failure_raises_error_type_and_cleans_up(self) -> None:
        src = self._make_source()
        dst = os.path.join(self.dir, "backup.sqlite3")

        def bad_validate(conn: sqlite3.Connection) -> None:
            raise AssertionError("validator rejects snapshot")

        with self.assertRaises(RuntimeError):
            self._run(src, dst, validate=bad_validate)
        # Destination must not be published, and no temp file left behind.
        self.assertFalse(os.path.exists(dst))
        leftovers = [n for n in os.listdir(self.dir) if n.startswith("bk-")]
        self.assertEqual(leftovers, [])

    def test_custom_error_type_raised(self) -> None:
        src = self._make_source()
        dst = os.path.join(self.dir, "backup.sqlite3")
        open(dst, "w").close()  # force a validation failure
        with self.assertRaises(ValueError):
            self._run(src, dst, error_type=ValueError)

    def test_no_temp_artifacts_after_success(self) -> None:
        src = self._make_source()
        dst = os.path.join(self.dir, "backup.sqlite3")
        self._run(src, dst)
        leftovers = [n for n in os.listdir(self.dir) if n.startswith("bk-")]
        self.assertEqual(leftovers, [])

    def test_source_still_usable_after_backup(self) -> None:
        src = self._make_source()
        dst = os.path.join(self.dir, "backup.sqlite3")
        self._run(src, dst)
        conn = sqlite3.connect(src)
        conn.execute("INSERT INTO t VALUES (99)")
        conn.commit()
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM t").fetchone()[0], 3)
        conn.close()


class TestBackupFileModes(BackupHarness):
    def test_published_file_is_private(self) -> None:
        src = self._make_source()
        dst = os.path.join(self.dir, "backup.sqlite3")
        self._run(src, dst)
        if os.name == "posix":
            mode = stat.S_IMODE(os.stat(dst).st_mode)
            self.assertEqual(mode, 0o600, "published backup must be owner-only")


if __name__ == "__main__":
    unittest.main()
