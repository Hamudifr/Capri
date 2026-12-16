"""
CAPRI — PENDING UPDATE APPLICATION (Layer 28)

Applies held skill updates through verification gates and a recoverable,
crash-safe file transaction. The old skill bytes are preserved in a
content-addressed backup before replacement. The target is replaced
atomically, re-read and verified, and a durable receipt is written before
the pending proposal is moved out of the queue.

A transaction marker plus the durable backup lets a retry distinguish:
  - original target still present: apply the prepared update;
  - verified new target already present: finish the receipt/move steps;
  - neither hash present: stop rather than overwrite an unexpected change.

The receipt contains the exact backup path and both hashes. A restore method
verifies the current target and backup before atomically restoring the old
bytes. No real skill update is applied unless this module is explicitly run.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import stat
import tempfile
from contextlib import contextmanager
from datetime import datetime, timezone
from typing import Any, Dict, List

from capri_runtime import PosixSupervisorLock
from skill_registry import SkillRegistry, parse_frontmatter

PENDING_DIR = "_pending_updates"
APPLIED_DIR = "_applied"
BACKUP_DIR = "_backups"
TRANSACTION_DIR = "_transactions"
_SKILL_NAME = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
_MAX_SKILL_NAME = 64


class SkillUpdateApplier:
    """Applies held skill updates through durable, recoverable transactions."""

    def __init__(self, skills_dir: str = "skills", memory_dir: str = ".",
                 results_path: str = "skill_update_apply_results.jsonl"
                 ) -> None:
        self.skills_dir = skills_dir
        self.memory_dir = memory_dir
        self.results_path = results_path

    @contextmanager
    def _skill_lock(self, name: str):
        """Fail-closed, cross-process exclusion for one skill on local POSIX storage."""
        if not self._valid_name(name):
            raise ValueError("invalid skill name")
        root = self._root()
        lock_dir = os.path.join(root, "_locks")
        try:
            os.mkdir(lock_dir, 0o700)
        except FileExistsError:
            pass
        info = os.lstat(lock_dir)
        if (
            not stat.S_ISDIR(info.st_mode)
            or stat.S_ISLNK(info.st_mode)
            or info.st_uid != os.geteuid()
            or stat.S_IMODE(info.st_mode) != 0o700
        ):
            raise PermissionError("skill lock directory must be owner-private and non-symlink")
        self._fsync_directory(root)
        lock = PosixSupervisorLock(
            os.path.join(lock_dir, name + ".lock"), timeout_seconds=10.0
        )
        try:
            with lock:
                yield
        finally:
            lock.close()

    @staticmethod
    def _sha256(data: bytes | str) -> str:
        if isinstance(data, str):
            data = data.encode("utf-8")
        return hashlib.sha256(data).hexdigest()

    @staticmethod
    def _valid_name(name: Any) -> bool:
        return (
            type(name) is str
            and 1 <= len(name) <= _MAX_SKILL_NAME
            and _SKILL_NAME.fullmatch(name) is not None
        )

    @staticmethod
    def _fsync_directory(path: str) -> None:
        if os.name != "posix":
            return
        flags = os.O_RDONLY | getattr(os, "O_DIRECTORY", 0)
        descriptor = os.open(path, flags)
        try:
            os.fsync(descriptor)
        finally:
            os.close(descriptor)

    @staticmethod
    def _contained(root: str, path: str) -> bool:
        try:
            return os.path.commonpath([root, os.path.realpath(path)]) == root
        except (OSError, ValueError):
            return False

    def _ensure_directory_chain(self, root: str, *parts: str) -> str:
        """Create/verify descendants without following symlink ancestors."""
        if os.name != "posix" or not hasattr(os, "O_NOFOLLOW"):
            raise OSError("safe skill-directory traversal requires POSIX O_NOFOLLOW")
        flags = os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | os.O_NOFOLLOW
        descriptor = os.open(root, flags)
        try:
            for part in parts:
                if not part or part in (".", "..") or os.sep in part:
                    raise ValueError("invalid skill-directory component")
                try:
                    os.mkdir(part, 0o700, dir_fd=descriptor)
                except FileExistsError:
                    pass
                # Sync even pre-existing entries: a previous attempt may have
                # created this directory but failed before its parent fsync.
                os.fsync(descriptor)
                child = os.open(part, flags, dir_fd=descriptor)
                info = os.fstat(child)
                if not stat.S_ISDIR(info.st_mode):
                    os.close(child)
                    raise OSError("skill path component is not a directory")
                os.close(descriptor)
                descriptor = child
        finally:
            os.close(descriptor)
        return os.path.join(root, *parts)

    def _write_new_file(self, path: str, data: bytes) -> bool:
        """Publish complete bytes atomically without replacing an existing path."""
        directory = os.path.dirname(os.path.abspath(path))
        if not self._contained(self._root(), directory):
            raise OSError("metadata directory escapes skills root")
        descriptor, temporary = tempfile.mkstemp(
            prefix="." + os.path.basename(path) + ".",
            suffix=".tmp",
            dir=directory,
        )
        try:
            with os.fdopen(descriptor, "wb") as stream:
                stream.write(data)
                stream.flush()
                os.fsync(stream.fileno())
            try:
                os.link(temporary, path)
            except FileExistsError:
                return False
            os.unlink(temporary)
            self._fsync_directory(directory)
            return True
        finally:
            try:
                os.unlink(temporary)
            except FileNotFoundError:
                pass

    def _root(self) -> str:
        root = os.path.realpath(self.skills_dir)
        if not os.path.isdir(root) or os.path.islink(self.skills_dir):
            raise OSError("skills root must be an existing, non-symlink directory")
        return root

    def _target_skill_path(self, name: str) -> str:
        if not self._valid_name(name):
            raise ValueError("invalid skill name")
        root = self._root()
        skill_dir = os.path.join(root, name)
        if os.path.islink(skill_dir) or not self._contained(root, skill_dir):
            raise OSError("skill directory escapes skills root")
        return os.path.join(skill_dir, "SKILL.md")

    def _read_bytes(self, path: str) -> bytes:
        if os.path.islink(path):
            raise OSError("refusing to read a symlink")
        with open(path, "rb") as stream:
            return stream.read()

    def _atomic_write_bytes(self, target: str, data: bytes) -> None:
        directory = os.path.dirname(os.path.abspath(target))
        if not self._contained(self._root(), directory):
            raise OSError("atomic-write directory escapes skills root")
        descriptor, temporary = tempfile.mkstemp(
            prefix="." + os.path.basename(target) + ".",
            suffix=".tmp",
            dir=directory,
        )
        try:
            with os.fdopen(descriptor, "wb") as stream:
                stream.write(data)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, target)
            self._fsync_directory(directory)
        except BaseException:
            try:
                os.unlink(temporary)
            except OSError:
                pass
            raise

    def _write_backup(self, name: str, before: bytes, before_hash: str) -> str:
        root = self._root()
        backup_dir = self._ensure_directory_chain(root, BACKUP_DIR, name)
        backup_path = os.path.join(backup_dir, before_hash + ".SKILL.md")
        if not self._write_new_file(backup_path, before):
            existing = self._read_bytes(backup_path)
            if self._sha256(existing) != before_hash or existing != before:
                raise OSError("content-addressed backup collision or corruption")
        self._fsync_directory(backup_dir)
        self._fsync_directory(os.path.dirname(backup_dir))
        return backup_path

    def _write_transaction(self, name: str, before_hash: str,
                           after_hash: str, backup_path: str) -> str:
        root = self._root()
        transaction_dir = self._ensure_directory_chain(root, TRANSACTION_DIR)
        record = {
            "skill": name,
            "before_sha256": before_hash,
            "after_sha256": after_hash,
            "backup_path": os.path.relpath(backup_path, root),
        }
        payload = (json.dumps(record, sort_keys=True) + "\n").encode("utf-8")
        path = os.path.join(
            transaction_dir, name + "-" + before_hash + "-" + after_hash + ".json"
        )
        if not self._write_new_file(path, payload):
            if self._read_bytes(path) != payload:
                raise OSError("conflicting transaction marker already exists")
        self._fsync_directory(transaction_dir)
        return path

    # ---- gates -------------------------------------------------
    def _gate_frontmatter(self, body: str, name: str) -> dict:
        fm, parsed = parse_frontmatter(body)
        ok = (
            fm.get("name") == name
            and bool(fm.get("description"))
            and bool(parsed.strip())
        )
        return {
            "passed": ok,
            "detail": (
                f"frontmatter name '{fm.get('name')}' matches target '{name}'"
                if ok else
                f"frontmatter invalid or name/body mismatch for '{name}'"
            ),
        }

    def _gate_target_exists(self, name: str) -> dict:
        reg = SkillRegistry(self.skills_dir)
        exists = any(skill.name == name for skill in reg.load_all())
        return {
            "passed": exists,
            "detail": (
                f"skill '{name}' is in the registry" if exists else
                f"skill '{name}' is NOT in the registry"
            ),
        }

    def _gate_registry_validation(self, body: str, name: str) -> dict:
        fm, parsed = parse_frontmatter(body)
        checks = {
            "has_frontmatter": bool(fm),
            "has_name": fm.get("name") == name,
            "has_description": bool(fm.get("description")),
            "has_body": bool(parsed.strip()),
        }
        return {"passed": all(checks.values()), "checks": checks}

    # ---- transaction -------------------------------------------
    def _find_transaction(self, name: str, after_hash: str) -> tuple[dict, str] | None:
        """Find the unique durable transaction that can recover this proposal."""
        root = self._root()
        transaction_dir = os.path.join(root, TRANSACTION_DIR)
        if not os.path.isdir(transaction_dir):
            return None
        if os.path.islink(transaction_dir) or not self._contained(root, transaction_dir):
            raise OSError("transaction directory escapes skills root")
        suffix = "-" + after_hash + ".json"
        matches = []
        prefix = name + "-"
        for filename in os.listdir(transaction_dir):
            if not filename.startswith(prefix) or not filename.endswith(suffix):
                continue
            path = os.path.join(transaction_dir, filename)
            if os.path.islink(path) or not os.path.isfile(path):
                raise OSError("transaction marker is not a regular file")
            record = json.loads(self._read_bytes(path).decode("utf-8"))
            if record.get("skill") != name or record.get("after_sha256") != after_hash:
                raise OSError("transaction marker identity mismatch")
            before_hash = record.get("before_sha256")
            backup_rel = record.get("backup_path")
            if (
                type(before_hash) is not str
                or re.fullmatch(r"[0-9a-f]{64}", before_hash) is None
                or re.fullmatch(r"[0-9a-f]{64}", after_hash) is None
            ):
                raise OSError("transaction marker has an invalid SHA-256 hash")
            expected_backup = os.path.join(
                BACKUP_DIR, name, before_hash + ".SKILL.md"
            )
            if type(backup_rel) is not str or backup_rel != expected_backup:
                raise OSError("transaction marker has an invalid backup path")
            backup_candidate = os.path.join(root, backup_rel)
            if os.path.islink(backup_candidate):
                raise OSError("transaction backup path is unsafe")
            backup = os.path.realpath(backup_candidate)
            if not self._contained(root, backup):
                raise OSError("transaction backup path is unsafe")
            if self._sha256(self._read_bytes(backup)) != before_hash:
                raise OSError("transaction backup does not match its prior hash")
            matches.append((record, path))
        if len(matches) > 1:
            raise OSError("multiple recovery transactions match this proposal; refusing ambiguity")
        return matches[0] if matches else None

    def _apply(self, name: str, body: str) -> dict:
        """Apply one update atomically under its per-skill process lock."""
        with self._skill_lock(name):
            return self._apply_locked(name, body)

    def _apply_locked(self, name: str, body: str) -> dict:
        """Apply one update while the caller holds this skill's lock."""
        if not self._valid_name(name):
            raise ValueError("invalid skill name")
        if type(body) is not str:
            raise TypeError("skill update body must be text")
        target = self._target_skill_path(name)
        if os.path.islink(target) or not os.path.isfile(target):
            raise OSError("target skill must be an existing regular file")

        after = body.encode("utf-8")
        after_hash = self._sha256(after)
        current = self._read_bytes(target)
        current_hash = self._sha256(current)
        transaction = self._find_transaction(name, after_hash)

        if transaction is None:
            before = current
            before_hash = current_hash
            backup_path = self._write_backup(name, before, before_hash)
            transaction_path = self._write_transaction(
                name, before_hash, after_hash, backup_path
            )
        else:
            record, transaction_path = transaction
            before_hash = record["before_sha256"]
            backup_path = os.path.join(self._root(), record["backup_path"])

        if current_hash == before_hash:
            self._atomic_write_bytes(target, after)
        elif current_hash != after_hash:
            raise OSError(
                "target changed after transaction preparation; refusing overwrite"
            )

        verified = self._read_bytes(target)
        if self._sha256(verified) != after_hash or verified != after:
            raise OSError("target read-back did not match the proposed update")

        backup = self._read_bytes(backup_path)
        if self._sha256(backup) != before_hash:
            raise OSError("rollback backup failed final verification")

        return {
            "skill": name,
            "action": "applied",
            "transaction_id": f"{name}:{before_hash}:{after_hash}",
            "before_sha256": before_hash,
            "before_bytes": len(backup),
            "after_sha256": after_hash,
            "after_bytes": len(after),
            "backup_path": os.path.relpath(backup_path, self._root()),
            "transaction_path": os.path.relpath(transaction_path, self._root()),
            "recovered_existing_target": current_hash == after_hash,
        }

    def restore_from_receipt(self, receipt: dict) -> dict:
        """Restore exact prior bytes under the same per-skill process lock."""
        if not isinstance(receipt, dict) or not self._valid_name(receipt.get("skill")):
            raise ValueError("invalid update receipt")
        with self._skill_lock(receipt["skill"]):
            return self._restore_from_receipt_locked(receipt)

    def _restore_from_receipt_locked(self, receipt: dict) -> dict:
        root = self._root()
        target = self._target_skill_path(receipt["skill"])
        before_hash = receipt.get("before_sha256")
        after_hash = receipt.get("after_sha256")
        if (
            type(before_hash) is not str
            or re.fullmatch(r"[0-9a-f]{64}", before_hash) is None
            or type(after_hash) is not str
            or re.fullmatch(r"[0-9a-f]{64}", after_hash) is None
            or receipt.get("transaction_id")
            != f"{receipt['skill']}:{before_hash}:{after_hash}"
        ):
            raise ValueError("rollback receipt has invalid transaction hashes or identity")
        expected_backup = os.path.join(
            BACKUP_DIR, receipt["skill"], before_hash + ".SKILL.md",
        )
        if receipt.get("backup_path") != expected_backup:
            raise OSError("rollback backup path does not match the receipt")
        backup_candidate = os.path.join(root, expected_backup)
        if os.path.islink(backup_candidate):
            raise OSError("rollback backup path is unsafe")
        backup_path = os.path.realpath(backup_candidate)
        if not self._contained(root, backup_path):
            raise OSError("rollback backup path is unsafe")
        current = self._read_bytes(target)
        backup = self._read_bytes(backup_path)
        if self._sha256(current) != receipt.get("after_sha256"):
            raise OSError("target no longer matches the applied receipt")
        if self._sha256(backup) != receipt.get("before_sha256"):
            raise OSError("rollback backup hash does not match the receipt")
        self._atomic_write_bytes(target, backup)
        restored = self._read_bytes(target)
        if restored != backup:
            raise OSError("rollback read-back did not match backup bytes")
        result = {
            "skill": receipt["skill"],
            "action": "restored",
            "restored_sha256": self._sha256(restored),
            "restored_bytes": len(restored),
            "source_backup": receipt["backup_path"],
            "reverted_after_sha256": receipt["after_sha256"],
        }
        self._persist({"type": "skill_update_rollback_receipt", **result})
        return result

    # ---- pending queue -----------------------------------------
    def _load_pending(self) -> List[str]:
        root = self._root()
        pending_dir = os.path.join(root, PENDING_DIR)
        if not os.path.isdir(pending_dir):
            return []
        if os.path.islink(pending_dir) or not self._contained(root, pending_dir):
            raise OSError("pending directory escapes skills root")
        return sorted(
            name for name in os.listdir(pending_dir)
            if name.endswith(".md") and os.path.isfile(os.path.join(pending_dir, name))
        )

    def _move_pending(self, name: str) -> str | None:
        root = self._root()
        pending_dir = os.path.join(root, PENDING_DIR)
        applied_dir = os.path.join(root, APPLIED_DIR)
        pending_path = os.path.join(pending_dir, name + ".md")
        if not os.path.exists(pending_path):
            return None
        if os.path.islink(pending_path) or not self._contained(root, pending_path):
            raise OSError("pending proposal path is unsafe")
        applied_dir = self._ensure_directory_chain(root, APPLIED_DIR)
        pending_bytes = self._read_bytes(pending_path)
        destination = os.path.join(applied_dir, name + ".md")
        if os.path.exists(destination) and self._read_bytes(destination) != pending_bytes:
            # Keep the legacy first-application name stable, but archive every
            # later distinct revision under a deterministic content-addressed name.
            revision = self._sha256(pending_bytes)
            destination = os.path.join(applied_dir, name + "-" + revision + ".md")
        if os.path.exists(destination):
            if self._read_bytes(destination) != pending_bytes:
                raise FileExistsError("content-addressed applied proposal collision")
            os.unlink(pending_path)
        else:
            os.rename(pending_path, destination)
        self._fsync_directory(applied_dir)
        self._fsync_directory(pending_dir)
        return os.path.relpath(destination, root)

    # ---- re-verification ---------------------------------------
    def _reverify(self, names: List[str]) -> dict:
        reg = SkillRegistry(self.skills_dir)
        loaded = {skill.name for skill in reg.load_all()}
        missing = [name for name in names if name not in loaded]
        findings = []
        for name in names:
            path = self._target_skill_path(name)
            if not os.path.exists(path):
                continue
            fm, parsed = parse_frontmatter(self._read_bytes(path).decode("utf-8"))
            if not fm.get("description") or not parsed.strip():
                findings.append(f"{name}: frontmatter/body invalid")
            if fm.get("name") != name:
                findings.append(f"{name}: skill name != directory name")
        return {
            "registry_missing": missing,
            "validity_findings": findings,
            "reverified": not missing and not findings,
        }

    def _loop_recheck(self) -> List[dict]:
        from skill_evolution import run_skill_evolution
        ledger_abs = os.path.join(self.memory_dir, "skill_evolution_results.jsonl")
        report = run_skill_evolution(
            skills_dir=self.skills_dir,
            memory_dir=self.memory_dir,
            results_path=ledger_abs,
        )
        return [
            {"name": proposal["name"], "kind": proposal["kind"],
             "new_verdict": proposal["verdict"]}
            for proposal in report["proposals"]
        ]

    # ---- durable receipts --------------------------------------
    @contextmanager
    def _ledger_lock(self):
        """Serialize every JSONL ledger read/append across skill names/processes."""
        root = self._root()
        lock_dir = self._ensure_directory_chain(root, "_locks")
        info = os.lstat(lock_dir)
        if (
            not stat.S_ISDIR(info.st_mode)
            or stat.S_ISLNK(info.st_mode)
            or info.st_uid != os.geteuid()
            or stat.S_IMODE(info.st_mode) != 0o700
        ):
            raise PermissionError("skill lock directory must be owner-private and non-symlink")
        lock = PosixSupervisorLock(
            os.path.join(lock_dir, "receipt-ledger.lock"), timeout_seconds=10.0
        )
        try:
            with lock:
                yield
        finally:
            lock.close()

    def _open_results_file(self, flags: int, mode: int = 0o600) -> int:
        """Open the receipt ledger without following symlinks in any path component."""
        if (
            os.name != "posix"
            or not hasattr(os, "O_NOFOLLOW")
            or os.open not in os.supports_dir_fd
            or os.stat not in os.supports_dir_fd
            or os.stat not in os.supports_follow_symlinks
        ):
            raise OSError("safe receipt-ledger access requires POSIX no-follow directory operations")
        absolute = os.path.abspath(self.results_path)
        parent, filename = os.path.split(absolute)
        if not filename or filename in (".", ".."):
            raise OSError("receipt ledger path must name a file")
        directory_flags = os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | os.O_NOFOLLOW
        directory_fd = os.open(os.path.sep, directory_flags)
        file_fd = None
        try:
            for component in parent.split(os.path.sep):
                if not component:
                    continue
                child_fd = os.open(component, directory_flags, dir_fd=directory_fd)
                os.close(directory_fd)
                directory_fd = child_fd
            open_flags = flags | os.O_NOFOLLOW | getattr(os, "O_CLOEXEC", 0)
            file_fd = os.open(filename, open_flags, mode, dir_fd=directory_fd)
            info = os.fstat(file_fd)
            if (
                not stat.S_ISREG(info.st_mode)
                or info.st_uid != os.geteuid()
                or stat.S_IMODE(info.st_mode) & 0o077
            ):
                raise PermissionError("receipt ledger must be an owner-private regular file")
            path_info = os.stat(filename, dir_fd=directory_fd, follow_symlinks=False)
            if (
                not stat.S_ISREG(path_info.st_mode)
                or (path_info.st_dev, path_info.st_ino) != (info.st_dev, info.st_ino)
            ):
                raise OSError("receipt ledger path changed during open")
            result = file_fd
            file_fd = None
            return result
        finally:
            if file_fd is not None:
                os.close(file_fd)
            os.close(directory_fd)

    def _persist_apply_receipt(self, receipt: dict) -> None:
        """Persist one apply receipt per stable transaction identity."""
        transaction_id = receipt.get("transaction_id")
        if type(transaction_id) is not str or not transaction_id:
            raise ValueError("apply receipt has no transaction identity")
        with self._ledger_lock():
            try:
                descriptor = self._open_results_file(os.O_RDONLY)
            except FileNotFoundError:
                descriptor = None
            if descriptor is not None:
                with os.fdopen(descriptor, "r", encoding="utf-8") as stream:
                    for line in stream:
                        if not line.strip():
                            continue
                        try:
                            existing = json.loads(line)
                        except json.JSONDecodeError as exc:
                            raise OSError("cannot reconcile malformed receipt ledger") from exc
                        if (
                            existing.get("type") == "skill_update_apply_receipt"
                            and existing.get("transaction_id") == transaction_id
                        ):
                            for key in ("skill", "before_sha256", "after_sha256", "backup_path"):
                                if existing.get(key) != receipt.get(key):
                                    raise OSError("existing receipt conflicts with transaction identity")
                            return
            self._persist_unlocked({"type": "skill_update_apply_receipt", **receipt})

    def _persist(self, report: dict) -> None:
        with self._ledger_lock():
            self._persist_unlocked(report)

    def _persist_unlocked(self, report: dict) -> None:
        payload = (json.dumps(report, sort_keys=True) + "\n").encode("utf-8")
        parent = os.path.dirname(os.path.abspath(self.results_path))
        flags = os.O_WRONLY | os.O_CREAT | os.O_APPEND
        flags |= getattr(os, "O_BINARY", 0)
        descriptor = self._open_results_file(flags)
        try:
            offset = 0
            while offset < len(payload):
                written = os.write(descriptor, payload[offset:])
                if written <= 0:
                    raise OSError("receipt write made no progress")
                offset += written
            os.fsync(descriptor)
        finally:
            os.close(descriptor)
        self._fsync_directory(parent)

    # ---- orchestrate -------------------------------------------
    def run(self) -> dict:
        pending = self._load_pending()
        applied: List[dict] = []
        refused: List[dict] = []
        for filename in pending:
            name = filename[:-3]
            pending_path = os.path.join(self._root(), PENDING_DIR, filename)
            if not self._valid_name(name) or os.path.islink(pending_path):
                refused.append({
                    "skill": name,
                    "action": "refused",
                    "reason": "unsafe pending filename or symlink",
                    "pending_path": filename,
                })
                continue
            with self._skill_lock(name):
                try:
                    pending_info = os.lstat(pending_path)
                except FileNotFoundError:
                    # Another runner completed this queued item while we waited.
                    continue
                if not stat.S_ISREG(pending_info.st_mode):
                    refused.append({
                        "skill": name,
                        "action": "refused",
                        "reason": "pending proposal is not a regular file",
                        "pending_path": filename,
                    })
                    continue
                body = self._read_bytes(pending_path).decode("utf-8")
                gates = [
                    self._gate_frontmatter(body, name),
                    self._gate_target_exists(name),
                    self._gate_registry_validation(body, name),
                ]
                if not all(gate["passed"] for gate in gates):
                    failure_detail = next(
                        gate.get("detail", "failed verification gate")
                        for gate in gates if not gate["passed"]
                    )
                    refused.append({
                        "skill": name,
                        "action": "refused",
                        "gates": gates,
                        "reason": failure_detail,
                        "pending_path": os.path.relpath(pending_path, self._root()),
                    })
                    continue

                receipt = self._apply_locked(name, body)
                receipt["gates"] = gates
                # The per-skill lock spans apply, durable receipt reconciliation,
                # and queue movement. A retry reuses the stable transaction ID.
                self._persist_apply_receipt(receipt)
                receipt["pending_moved_to"] = self._move_pending(name)
                applied.append(receipt)

        applied_names = [item["skill"] for item in applied]
        reverification = self._reverify(applied_names)
        loop_recheck = self._loop_recheck()
        report = {
            "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "pending_considered": len(pending),
            "applied": applied,
            "refused": refused,
            "reverification": reverification,
            "loop_recheck": loop_recheck,
            "verdict": (
                f"{len(applied)} applied, {len(refused)} refused — "
                + ("re-verification clean" if reverification["reverified"]
                   else "re-verification found issues")
                if applied or refused else "no pending updates"
            ),
        }
        self._persist({"type": "skill_update_apply_run", **report})
        return report


def run_skill_update_apply(skills_dir: str = "skills", memory_dir: str = ".",
                           results_path: str = "skill_update_apply_results.jsonl"
                           ) -> dict:
    """Public API: apply held skill updates through the verification gates."""
    return SkillUpdateApplier(
        skills_dir=skills_dir,
        memory_dir=memory_dir,
        results_path=results_path,
    ).run()


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(
        description="CAPRI pending update application (Layer 28)")
    ap.add_argument("--skills-dir", default="skills")
    ap.add_argument("--memory-dir", default=".")
    ap.add_argument("--results", default="skill_update_apply_results.jsonl")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    report = run_skill_update_apply(args.skills_dir, args.memory_dir, args.results)
    if args.json:
        print(json.dumps(report, indent=2, default=str))
    else:
        print("=" * 72)
        print("CAPRI PENDING UPDATE APPLICATION — LAYER 28")
        print("=" * 72)
        print(f"pending considered: {report['pending_considered']}")
        for item in report["applied"]:
            print(
                f"[APPLIED ] {item['skill']} — "
                f"before {item['before_bytes']} B ({item['before_sha256'][:12]}) "
                f"-> after {item['after_bytes']} B ({item['after_sha256'][:12]})"
            )
            print(f"           backup={item['backup_path']}")
        for item in report["refused"]:
            print(f"[REFUSED ] {item['skill']} — {item['reason']}")
        print(f"re-verification: {'clean' if report['reverification']['reverified'] else report['reverification']}")
        print(f"verdict: {report['verdict']}")
        print(f"ledger persisted -> {args.results}")
