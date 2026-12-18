"""Capri audit log: an immutable, queryable record of what the system did.

A self-improving system that reasons, verifies, corrects, deliberates and
improves makes many decisions. This module invents the **Audit Log** — an
append-only, queryable record of every significant action, so the system's
behavior is inspectable and traceable rather than a black box.

Every event is an immutable ``AuditEvent`` with a monotonic sequence number,
a kind, a human-readable detail, a timestamp, and structured data. The log is
append-only (events are never mutated or removed) and can be filtered by
kind, summarized, or serialized — which is what makes the whole stack
auditable and lets you see exactly what the system did and why.

Only the Python standard library is used. Research/teaching layer under
``research/``; not a production runtime path and not advice.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class AuditEvent:
    """One immutable record of a system action.

    ``actor`` is the identity (label) that performed the action, so the
    audit record is attributable as well as immutable. It defaults to an
    empty string for events recorded before an actor is known.
    """

    seq: int
    kind: str
    detail: str
    timestamp: str
    data: dict = field(default_factory=dict)
    actor: str = ""

    def to_dict(self) -> dict:
        return {
            "schema": "capri-audit-event/v1",
            "seq": self.seq,
            "kind": self.kind,
            "detail": self.detail,
            "timestamp": self.timestamp,
            "actor": self.actor,
            "data": dict(self.data),
        }


class AuditLog:
    """An append-only, queryable log of system actions.

    Events are appended with an auto-incrementing sequence number. The log
    is read-only after appending — events are never edited or deleted — so
    the record of what the system did stays intact and auditable.
    """

    def __init__(self) -> None:
        self._events: list[AuditEvent] = []

    def record(self, kind: str, detail: str = "", *,
               timestamp: str = "", actor: str = "", **data) -> AuditEvent:
        """Append an event and return it."""
        seq = len(self._events) + 1
        event = AuditEvent(
            seq=seq, kind=kind, detail=detail,
            timestamp=timestamp or f"event-{seq:06d}", data=dict(data),
            actor=actor,
        )
        self._events.append(event)
        return event

    def events(self) -> list[AuditEvent]:
        return list(self._events)

    def by_kind(self, kind: str) -> list[AuditEvent]:
        return [e for e in self._events if e.kind == kind]

    def kinds(self) -> list[str]:
        seen: list[str] = []
        for e in self._events:
            if e.kind not in seen:
                seen.append(e.kind)
        return seen

    def __len__(self) -> int:
        return len(self._events)

    def summary(self) -> dict:
        counts: dict[str, int] = {}
        for e in self._events:
            counts[e.kind] = counts.get(e.kind, 0) + 1
        return {"total": len(self._events), "by_kind": counts}

    def to_dict(self) -> dict:
        return {
            "schema": "capri-audit-log/v1",
            "summary": self.summary(),
            "events": [e.to_dict() for e in self._events],
        }


if __name__ == "__main__":
    log = AuditLog()
    log.record("forge", "forged skill for earnings", skill_id="skill.forged.a90b")
    log.record("predict", "bullish @ 0.7", direction="bullish")
    log.record("verify", "claim verified", status="verified")
    log.record("correct", "confidence lowered", status="overconfident")
    log.record("improve", "cycle complete", consolidated=2)

    print(f"Audit log: {len(log)} events")
    print(f"  kinds: {log.kinds()}")
    print(f"  summary: {log.summary()}")
    print(f"  verify events: {[e.detail for e in log.by_kind('verify')]}")
