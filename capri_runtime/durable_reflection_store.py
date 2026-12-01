"""Durable reflection store — the fleet's failure lessons persist across restarts.

The in-memory :class:`.reflection_memory.ReflectionStore` gives the evolution
loop a bounded episodic memory of verbal failure critiques *within one
process*, but every lesson is lost when the process exits. That is an
asymmetry: the skill ledger's *scores* (the "that this agent is weak")
persist across restarts (see :mod:`.fleet_skill_store`), but the reflection
store's *lessons* (the "why and what to try") do not. A fleet that starts
cold on every restart keeps its scores but forgets its reasons.

``SQLiteReflectionStore`` closes that gap. It is a
:class:`ReflectionStore` subclass — it inherits the exact bounded FIFO
window, the scoped retrieval, and the learn-from-failure contract — and adds
**durable persistence**: every ``add`` is written to a SQLite store, and the
store reloads prior reflections on construction. The in-memory window remains
the live source of truth for a running process; SQLite is the durable copy.

FIFO eviction is reflected in both: when the in-memory window evicts the
oldest reflection to stay within ``max_size``, that reflection is also
deleted from SQLite, so the durable copy holds exactly the same bounded
window. Thread-safe via a per-instance lock. Standalone SQLite file,
independent of the audit/session/skill stores.

Deterministic, offline, stdlib-only. It persists; it does not grant trust.
"""
from __future__ import annotations

import os
import sqlite3
import threading

from .reflection_memory import Reflection, ReflectionMemoryError, ReflectionStore


class SQLiteReflectionStoreError(ValueError):
    """Durable reflection-store input or store access violates the bounded contract."""


_SCHEMA = (
    "CREATE TABLE IF NOT EXISTS reflections ("
    " seq INTEGER PRIMARY KEY AUTOINCREMENT,"
    " reflection_id TEXT NOT NULL UNIQUE,"
    " subject TEXT NOT NULL,"
    " critique TEXT NOT NULL,"
    " source_status TEXT NOT NULL,"
    " source_agent TEXT NOT NULL,"
    " source_capability TEXT NOT NULL"
    ")"
)


class SQLiteReflectionStore(ReflectionStore):
    """A durable, SQLite-backed reflection store.

    Behaves exactly like :class:`ReflectionStore` (same bounded FIFO window,
    same scoped retrieval, same learn-from-failure contract) and adds
    persistence: reflections written by ``add`` survive the process and are
    reloaded on the next construction. The in-memory window is the live
    source of truth; SQLite is the durable copy, kept to the same bounded
    window via FIFO eviction on both sides.
    """

    def __init__(self, path, *, max_size: int = 16, load: bool = True) -> None:
        super().__init__(max_size=max_size)
        if not isinstance(path, str) or not path.strip():
            raise SQLiteReflectionStoreError("path must be a non-empty string")
        self._path = path
        parent = os.path.dirname(os.path.abspath(path))
        if parent:
            os.makedirs(parent, exist_ok=True)
        self._lock = threading.Lock()
        # check_same_thread=False + a per-instance lock: the store may be
        # touched from multiple threads (e.g. concurrent goal runs).
        self._conn = sqlite3.connect(path, check_same_thread=False)
        self._conn.execute(_SCHEMA)
        self._conn.commit()
        if load:
            self._load()

    @property
    def path(self) -> str:
        return self._path

    def _load(self) -> None:
        """Reload prior reflections from SQLite into the in-memory window."""
        with self._lock:
            try:
                rows = self._conn.execute(
                    "SELECT reflection_id, subject, critique, source_status, "
                    "source_agent, source_capability FROM reflections "
                    "ORDER BY seq"
                ).fetchall()
            except sqlite3.Error as exc:
                raise SQLiteReflectionStoreError(
                    f"failed to load reflection store: {exc}") from exc
            # Cap to the most recent max_size (SQLite may hold up to max_size
            # rows, but be defensive if the schema ever grows).
            for row in rows[-self.max_size:]:
                reflection_id, subject, critique, status, agent, cap = row
                try:
                    reflection = Reflection(
                        subject=subject, critique=critique,
                        source_status=status, source_agent=agent,
                        source_capability=cap, reflection_id=reflection_id,
                    )
                except ReflectionMemoryError as exc:
                    raise SQLiteReflectionStoreError(
                        f"corrupt reflection in store: {exc}") from exc
                self._items.append(reflection)

    def add(self, reflection: Reflection) -> Reflection:
        """Append a reflection, persisting it and evicting the oldest on both sides."""
        if type(reflection) is not Reflection:
            raise SQLiteReflectionStoreError("reflection must be a Reflection")
        # The parent's add validates and appends+evicts in-memory. Capture the
        # oldest before the call so we can delete it from SQLite when it is
        # evicted, keeping the durable copy bounded to the same window.
        evicted = self._items[0] if len(self._items) >= self.max_size else None
        added = super().add(reflection)
        with self._lock:
            try:
                self._conn.execute(
                    "INSERT INTO reflections (reflection_id, subject, critique, "
                    "source_status, source_agent, source_capability) "
                    "VALUES (?, ?, ?, ?, ?, ?) "
                    "ON CONFLICT(reflection_id) DO UPDATE SET "
                    "subject=excluded.subject, critique=excluded.critique, "
                    "source_status=excluded.source_status, "
                    "source_agent=excluded.source_agent, "
                    "source_capability=excluded.source_capability",
                    (reflection.reflection_id, reflection.subject,
                     reflection.critique, reflection.source_status,
                     reflection.source_agent, reflection.source_capability),
                )
                self._conn.commit()
                if evicted is not None:
                    self._conn.execute(
                        "DELETE FROM reflections WHERE reflection_id = ?",
                        (evicted.reflection_id,),
                    )
                    self._conn.commit()
            except sqlite3.Error as exc:
                raise SQLiteReflectionStoreError(
                    f"failed to persist reflection: {exc}") from exc
        return added

    def clear(self) -> None:
        """Clear the in-memory window and delete all durable reflections."""
        super().clear()
        with self._lock:
            try:
                self._conn.execute("DELETE FROM reflections")
                self._conn.commit()
            except sqlite3.Error as exc:
                raise SQLiteReflectionStoreError(
                    f"failed to clear reflection store: {exc}") from exc

    def close(self) -> None:
        """Close the underlying SQLite connection."""
        with self._lock:
            try:
                self._conn.close()
            except sqlite3.Error:
                pass

    def __enter__(self) -> "SQLiteReflectionStore":
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()


__all__ = ["SQLiteReflectionStore", "SQLiteReflectionStoreError"]
