"""Durable skill ledger — the fleet's learning persists across restarts.

The in-memory :class:`.swarm_learning.SwarmSkillLedger` gives the fleet a
long-horizon memory *within one process*, but every skill is lost when the
process exits. That is not real long-horizon evolution: a fleet that starts
cold on every restart never accumulates proven routing across sessions.

``SQLiteSkillLedger`` closes that gap. It is a :class:`SwarmSkillLedger`
subclass — it inherits the exact EMA update rule, the ``ranked_agents``
ordering, and the never-inflate discipline — and adds **durable persistence**:
every ``record()`` is written to a SQLite store, and the ledger reloads prior
skills on construction. The fleet's learned routing therefore survives
restarts and accumulates over the long horizon, the same way the rest of the
runtime uses durable stores for state that matters.

The in-memory EMA remains the source of truth for a live run (it is loaded
from SQLite at construction and updated on every ``record``); SQLite is the
durable copy. Thread-safe: a per-instance lock guards the connection. The
store is a standalone SQLite file, independent of the audit/session stores,
so it can live on the same durable volume without coupling schemas.

Deterministic, offline, stdlib-only. It persists; it does not grant trust.
"""
from __future__ import annotations

import os
import sqlite3
import threading

from .swarm_learning import SwarmSkillLedger, SwarmLearningError


class SQLiteSkillLedgerError(ValueError):
    """Durable skill-ledger input or store access violates the bounded contract."""


_SCHEMA = (
    "CREATE TABLE IF NOT EXISTS skills ("
    " agent_id TEXT NOT NULL,"
    " capability TEXT NOT NULL,"
    " ema REAL NOT NULL,"
    " count INTEGER NOT NULL,"
    " PRIMARY KEY (agent_id, capability)"
    ")"
)


class SQLiteSkillLedger(SwarmSkillLedger):
    """A durable, SQLite-backed skill ledger.

    Behaves exactly like :class:`SwarmSkillLedger` (same EMA update rule,
    same ``ranked_agents`` ordering, same never-inflate discipline) and adds
    persistence: skills written by ``record`` survive the process and are
    reloaded on the next construction. The in-memory EMA is the live source
    of truth; SQLite is the durable copy.
    """

    def __init__(self, path, *, load: bool = True) -> None:
        super().__init__()
        if not isinstance(path, str) or not path.strip():
            raise SQLiteSkillLedgerError("path must be a non-empty string")
        self._path = path
        parent = os.path.dirname(os.path.abspath(path))
        if parent:
            os.makedirs(parent, exist_ok=True)
        self._lock = threading.Lock()
        # check_same_thread=False + a per-instance lock: the ledger may be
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
        """Reload prior skills from SQLite into the in-memory EMA store."""
        with self._lock:
            try:
                rows = self._conn.execute(
                    "SELECT agent_id, capability, ema, count FROM skills"
                ).fetchall()
            except sqlite3.Error as exc:
                raise SQLiteSkillLedgerError(
                    f"failed to load skill store: {exc}") from exc
            for agent_id, capability, ema, count in rows:
                # Reconstruct the parent's [ema, count] slot. The parent
                # uses a defaultdict; assign directly so loading does not
                # trigger the (unused) default factory semantics.
                self._skills[(agent_id, capability)] = [float(ema), int(count)]

    def record(
        self,
        agent_id: str,
        capability: str,
        *,
        verified: bool = False,
        refuted: bool = False,
        confidence: float = 0.0,
    ) -> float:
        """Update a skill and persist it durably. Returns the new confidence.

        Delegates the EMA update to the parent (same never-inflate rule),
        then writes the resulting value to SQLite so the learning survives
        the process.
        """
        try:
            new_confidence = super().record(
                agent_id, capability,
                verified=verified, refuted=refuted, confidence=confidence,
            )
        except SwarmLearningError as exc:
            raise SQLiteSkillLedgerError(str(exc)) from None
        # Persist the resulting EMA + count for this (agent, capability).
        with self._lock:
            slot = self._skills.get((agent_id, capability))
            ema = slot[0] if slot else new_confidence
            count = slot[1] if slot else 0
            try:
                self._conn.execute(
                    "INSERT INTO skills (agent_id, capability, ema, count) "
                    "VALUES (?, ?, ?, ?) "
                    "ON CONFLICT(agent_id, capability) DO UPDATE SET "
                    "ema=excluded.ema, count=excluded.count",
                    (agent_id, capability, ema, count),
                )
                self._conn.commit()
            except sqlite3.Error as exc:
                raise SQLiteSkillLedgerError(
                    f"failed to persist skill: {exc}") from exc
        return new_confidence

    def snapshot(self) -> dict[str, dict[str, float]]:
        """A plain, serialisable view of all skills (inherited, in-memory)."""
        return super().snapshot()

    def close(self) -> None:
        """Close the underlying SQLite connection."""
        with self._lock:
            try:
                self._conn.close()
            except sqlite3.Error:
                pass

    def __enter__(self) -> "SQLiteSkillLedger":
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()
