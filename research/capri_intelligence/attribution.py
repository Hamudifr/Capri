"""Capri attribution: an explicit, queryable record of who did what.

The problem this kills: several LLMs / Capri instances act on the same system,
and with no attribution, none of them can tell whose work is whose. One Capri
then "remembers" producing something another Capri actually produced — a
provenance hallucination. The fix is to attach the **acting identity** to
every action and make that record queryable, so "who did this?" always has an
answer and "I did that" can be checked against the record.

This module invents the **Attribution Log**:

- ``AttributionRecord`` — one immutable action: which identity acted, what
  action, on what target, a summary, a timestamp, and structured data.
- ``AttributionLog`` — an append-only, queryable log: by actor, by target,
  by action, ``who_did_what(target)`` to list every actor on a target, and
  ``contributors()`` to see everyone who acted. It is the single source of
  truth that lets any contributor (or a reviewer) settle what was made and
  by whom, without trusting anyone's memory.
- ``AttributionRecorder`` — a thin helper that pairs an identity with the
  log so callers record an action as ``recorder.record(action, target, ...)``.

Attribution is deliberately separate from the audit log: the audit log records
*that* something happened; the attribution log records *who* did it. Together
they make every change traceable to a named contributor, which is what removes
the ambiguity the hallucination thrives on.

Only the Python standard library is used. Research/teaching layer under
``research/``; not a production runtime path and not advice.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from capri_intelligence.identity import AgentIdentity


@dataclass(frozen=True)
class AttributionRecord:
    """One immutable record of which identity did an action on a target."""

    actor: str        # identity id
    actor_label: str  # display name, for readability
    action: str       # "forge", "predict", "revise", "ingest", ...
    target: str       # skill id, knowledge id, episode id, "goal", ...
    summary: str = ""
    timestamp: str = ""
    data: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "schema": "capri-attribution-record/v1",
            "actor": self.actor,
            "actor_label": self.actor_label,
            "action": self.action,
            "target": self.target,
            "summary": self.summary,
            "timestamp": self.timestamp,
            "data": dict(self.data),
        }


class AttributionLog:
    """An append-only, queryable record of who did what.

    Records are never edited or removed. Every query answers a question a
    contributor would otherwise guess at: who forged this skill, who revised
    it, who ingested this knowledge, who deliberated on this goal.
    """

    def __init__(self) -> None:
        self._records: list[AttributionRecord] = []

    def append(self, record: AttributionRecord) -> AttributionRecord:
        self._records.append(record)
        return record

    def records(self) -> list[AttributionRecord]:
        return list(self._records)

    def by_actor(self, actor: str) -> list[AttributionRecord]:
        return [r for r in self._records if r.actor == actor]

    def by_target(self, target: str) -> list[AttributionRecord]:
        return [r for r in self._records if r.target == target]

    def by_action(self, action: str) -> list[AttributionRecord]:
        return [r for r in self._records if r.action == action]

    def who_did_what(self, target: str) -> list[str]:
        """Every actor label that touched a target, in order, de-duplicated."""
        seen: list[str] = []
        for r in self.by_target(target):
            if r.actor_label not in seen:
                seen.append(r.actor_label)
        return seen

    def contributors(self) -> list[str]:
        """Every actor label that has acted, in order, de-duplicated."""
        seen: list[str] = []
        for r in self._records:
            if r.actor_label not in seen:
                seen.append(r.actor_label)
        return seen

    def __len__(self) -> int:
        return len(self._records)

    def summary(self) -> dict:
        actions: dict[str, int] = {}
        actors: dict[str, int] = {}
        for r in self._records:
            actions[r.action] = actions.get(r.action, 0) + 1
            actors[r.actor_label] = actors.get(r.actor_label, 0) + 1
        return {
            "total": len(self._records),
            "by_action": actions,
            "by_actor": actors,
        }

    def to_dict(self) -> dict:
        return {
            "schema": "capri-attribution-log/v1",
            "summary": self.summary(),
            "records": [r.to_dict() for r in self._records],
        }


class AttributionRecorder:
    """Bind an identity to an attribution log and record its actions.

    Callers pass the identity they are acting as; the recorder stamps the
    action with that identity's id and label so the record is unambiguous.
    """

    def __init__(self, identity: AgentIdentity, log: AttributionLog) -> None:
        self.identity = identity
        self.log = log

    def record(self, action: str, target: str, summary: str = "",
               *, timestamp: str = "", **data) -> AttributionRecord:
        record = AttributionRecord(
            actor=self.identity.id, actor_label=self.identity.label,
            action=action, target=target, summary=summary,
            timestamp=timestamp or f"attr-{len(self.log) + 1:06d}",
            data=dict(data),
        )
        return self.log.append(record)


if __name__ == "__main__":
    from capri_intelligence.identity import ContributorRegistry

    registry = ContributorRegistry()
    capri = registry.register("Capri", "core", kind="system")
    analyst = registry.register("capri-analyst", "analyst", kind="llm")
    skeptic = registry.register("capri-skeptic", "skeptic", kind="llm")

    log = AttributionLog()
    analyst_rec = AttributionRecorder(analyst, log)
    skeptic_rec = AttributionRecorder(skeptic, log)
    capri_rec = AttributionRecorder(capri, log)

    analyst_rec.record("forge", "skill.forged.a90b", "forged earnings skill")
    skeptic_rec.record("revise", "skill.forged.a90b", "lowered confidence")
    capri_rec.record("sync", "skill.forged.a90b", "re-forged with new knowledge")

    print(f"Attribution log: {len(log)} records")
    print(f"  contributors: {log.contributors()}")
    print(f"  who touched skill.forged.a90b: {log.who_did_what('skill.forged.a90b')}")
    print(f"  summary: {log.summary()}")
