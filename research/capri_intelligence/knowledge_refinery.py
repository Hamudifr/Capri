"""Capri knowledge refinery: a system that improves knowledge over time.

The knowledge base in ``knowledge.py`` is built once and is static. This
module invents the **Knowledge Refinery** — a system that takes raw evidence
and turns it into *better* knowledge by:

- **Ingesting** evidence records (a source, a timestamp, content, a trust tier).
- **Detecting contradictions** between new evidence and existing knowledge.
- **Distilling** evidence into knowledge entries (or updating existing ones),
  with a rationale and a confidence that reflects the evidence.
- **Versioning** knowledge: every revision is recorded as a new version with
  a rationale, so the knowledge is auditable and reversible.
- **Compacting** the knowledge: deduplicating and merging near-identical
  entries so the base stays lean instead of bloating.

The refinery is the "improve knowledge" layer: knowledge is no longer a
hand-frozen document, it is an evidence-driven, versioned, self-improving
artifact.

Only the Python standard library is used. Research/teaching layer under
``research/``; not a production runtime path and not advice.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field


# ---------------------------------------------------------------------------
# Evidence and versioned knowledge
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class EvidenceRecord:
    """A raw piece of evidence to be refined into knowledge."""

    id: str
    source: str
    timestamp: str  # ISO-8601 string; kept as a string, no tz parsing here.
    content: str
    source_tier: str = "reputable_secondary"  # primary..unverified
    tags: tuple[str, ...] = ()


@dataclass(frozen=True)
class KnowledgeVersion:
    """One version of a knowledge entry, with a rationale."""

    statement: str
    detail: str
    confidence: float
    rationale: str
    version: int


@dataclass
class RefinedKnowledge:
    """A knowledge entry produced/refined by the refinery.

    It carries its current version plus the full version history, so the
    knowledge is auditable and can be rolled back or inspected.
    """

    id: str
    topic: str
    kind: str
    statement: str
    detail: str
    confidence: float
    tags: tuple[str, ...] = ()
    history: list[KnowledgeVersion] = field(default_factory=list)
    author: str = ""

    def to_entry(self):
        """Convert to a knowledge.KnowledgeEntry for use with the base."""
        from market_intelligence.knowledge import KnowledgeEntry
        return KnowledgeEntry(
            id=self.id, topic=self.topic, kind=self.kind,
            statement=self.statement, detail=self.detail,
            tags=self.tags, confidence=self.confidence,
            author=self.author,
        )


# ---------------------------------------------------------------------------
# The Knowledge Refinery
# ---------------------------------------------------------------------------

class KnowledgeRefinery:
    """Ingest evidence, detect contradictions, distill and version knowledge.

    The refinery improves knowledge in three ways:

    1. **Evidence-driven** — new entries are distilled from evidence, not
       authored in a vacuum, so they reflect real observations.
    2. **Contradiction-aware** — ingesting evidence that contradicts an
       existing entry flags it and offers a revision (with rationale), rather
       than silently overwriting.
    3. **Versioned + compacted** — every change is versioned for auditability,
       and near-duplicate entries can be merged so the base stays lean.
    """

    # Words that mark a statement as contradicting/revising an existing one.
    CONTRADICTION_MARKERS = ("contradicts", "refutes", "disproves", "supersedes")

    def __init__(self) -> None:
        self._entries: dict[str, RefinedKnowledge] = {}

    # -- Ingestion and distillation ----------------------------------------

    def ingest(self, evidence: EvidenceRecord, *,
               statement: str, detail: str, topic: str, kind: str,
               entry_id: str | None = None,
               confidence: float | None = None,
               author: str = "") -> RefinedKnowledge:
        """Ingest one evidence record and distill it into a knowledge entry.

        If an entry with the given ``entry_id`` (or derived from ``statement``)
        already exists, the evidence is treated as a revision: the entry is
        updated, versioned, and its confidence is adjusted toward the evidence
        tier. Otherwise a new entry is created.
        """
        sid = entry_id or self._slug(statement)
        tier_conf = self._tier_confidence(evidence.source_tier)
        conf = confidence if confidence is not None else tier_conf

        if sid in self._entries:
            existing = self._entries[sid]
            revised_statement, rationale, contradicted = self._revise(
                existing.statement, statement, evidence,
            )
            new_version = len(existing.history) + 1
            existing.statement = revised_statement
            existing.detail = detail or existing.detail
            existing.author = author or existing.author
            existing.confidence = round(
                max(0.1, min(0.95, (existing.confidence + conf) / 2.0)), 3,
            )
            existing.history.append(KnowledgeVersion(
                statement=revised_statement, detail=existing.detail,
                confidence=existing.confidence, rationale=rationale,
                version=new_version,
            ))
            if contradicted:
                # A contradiction is a strong signal: mark the rationale.
                existing.history[-1] = KnowledgeVersion(
                    statement=revised_statement, detail=existing.detail,
                    confidence=existing.confidence,
                    rationale=f"CONTRADICTION resolved: {rationale}",
                    version=new_version,
                )
            return existing

        entry = RefinedKnowledge(
            id=sid, topic=topic, kind=kind, statement=statement,
            detail=detail, confidence=conf, tags=evidence.tags,
            author=author,
            history=[KnowledgeVersion(
                statement=statement, detail=detail, confidence=conf,
                rationale=f"Distilled from evidence {evidence.id} "
                          f"({evidence.source_tier}).", version=1,
            )],
        )
        self._entries[sid] = entry
        return entry

    def _revise(self, current: str, candidate: str,
                evidence: EvidenceRecord) -> tuple[str, str, bool]:
        """Decide whether candidate contradicts/updates current."""
        text = f"{current} {candidate}".lower()
        contradicted = any(m in text for m in self.CONTRADICTION_MARKERS)
        rationale = (
            f"Revised from evidence {evidence.id} ({evidence.source_tier}); "
            "statement updated to reflect the new observation."
        )
        return candidate, rationale, contradicted

    # -- Contradiction detection (pre-flight) -----------------------------

    def detect_contradictions(self, evidence: EvidenceRecord) -> list[str]:
        """Return IDs of existing entries the evidence appears to contradict.

        A heuristic scan: if the evidence content contains a contradiction
        marker or clearly negates an existing statement's core claim, the
        entry is flagged. This lets a caller review before ingesting.
        """
        flagged: list[str] = []
        content = evidence.content.lower()
        for entry in self._entries.values():
            core = entry.statement.lower()
            if any(m in content for m in self.CONTRADICTION_MARKERS):
                flagged.append(entry.id)
            # Negation: "no ..."/"not ..." against a positive claim.
            elif ("not " in content or "no ") and core and \
                    content.split()[0] in ("not", "no"):
                # crude but transparent: flag if the evidence starts with a
                # negation that could apply to the statement's subject.
                if entry.statement.split()[0].lower() in content:
                    flagged.append(entry.id)
        return flagged

    # -- Compaction --------------------------------------------------------

    def compact(self) -> dict:
        """Merge near-duplicate entries; return a summary of what merged.

        Two entries are near-duplicates if they share the same ``kind`` and
        ``topic`` and have a high statement-token overlap. The higher-confidence
        one is kept and the other is folded into it (its detail appended).
        """
        entries = list(self._entries.values())
        merged_count = 0
        removed: list[str] = []
        for i, a in enumerate(entries):
            if a.id in removed:
                continue
            for b in entries[i + 1:]:
                if b.id in removed:
                    continue
                if a.kind == b.kind and a.topic == b.topic and \
                        self._overlap(a.statement, b.statement) >= 0.8:
                    winner, loser = (a, b) if a.confidence >= b.confidence \
                        else (b, a)
                    # Fold the loser's detail into the winner.
                    if loser.detail and loser.detail not in winner.detail:
                        winner.detail = (winner.detail + " " +
                                         loser.detail).strip()
                    self._entries[winner.id] = winner
                    del self._entries[loser.id]
                    removed.append(loser.id)
                    merged_count += 1
        return {"merged": merged_count, "removed_ids": removed}

    def _overlap(self, a: str, b: str) -> float:
        ta = set(re.findall(r"[a-z0-9]+", a.lower()))
        tb = set(re.findall(r"[a-z0-9]+", b.lower()))
        if not ta or not tb:
            return 0.0
        return len(ta & tb) / len(ta | tb)

    # -- Access and export -------------------------------------------------

    def entries(self) -> list[RefinedKnowledge]:
        return list(self._entries.values())

    def get(self, entry_id: str) -> RefinedKnowledge | None:
        return self._entries.get(entry_id)

    def to_knowledge_base(self):
        """Export refined entries as a market_intelligence KnowledgeBase."""
        from market_intelligence.knowledge import KnowledgeBase
        kb = KnowledgeBase()
        for entry in self._entries.values():
            kb.add(entry.to_entry())
        return kb

    def summary(self) -> dict:
        return {
            "entry_count": len(self._entries),
            "total_versions": sum(len(e.history) for e in self._entries.values()),
        }

    # -- helpers ----------------------------------------------------------

    def _slug(self, statement: str) -> str:
        words = [w for w in re.findall(r"[a-z0-9]+", statement.lower())
                 if len(w) > 3][:4]
        return "ref." + ".".join(words) if words else "ref.untitled"

    def _tier_confidence(self, tier: str) -> float:
        return {
            "primary": 0.95,
            "official_secondary": 0.8,
            "reputable_secondary": 0.6,
            "community": 0.3,
            "unverified": 0.1,
        }.get(tier, 0.5)


if __name__ == "__main__":
    refinery = KnowledgeRefinery()

    ev1 = EvidenceRecord(
        id="ev-1", source="SEC filing", timestamp="2026-11-29T00:00:00Z",
        source_tier="primary",
        content="Earnings surprises are the strongest single-event catalyst.",
        tags=("earnings", "catalyst"),
    )
    k1 = refinery.ingest(
        ev1, statement="Earnings surprises are a primary catalyst.",
        detail="A large standardized earnings surprise is a high-conviction mover.",
        topic="event_categories", kind="reference",
    )

    ev2 = EvidenceRecord(
        id="ev-2", source="research note", timestamp="2026-11-29T01:00:00Z",
        source_tier="reputable_secondary",
        content="This supersedes the earlier view: earnings surprises are weak "
                "after the first day due to fast price-in.",
        tags=("earnings", "decay"),
    )
    print("Contradictions detected before ingest:",
          refinery.detect_contradictions(ev2))
    k2 = refinery.ingest(
        ev2, statement="Earnings surprises decay quickly after the first day.",
        detail="The catalyst is strong but prices in fast; decay matters.",
        topic="event_categories", kind="reference", entry_id=k1.id,
    )

    print(f"\n{k2.id}: {k2.statement}")
    print(f"  confidence: {k2.confidence}")
    print(f"  versions: {len(k2.history)}")
    for v in k2.history:
        print(f"    v{v.version}: {v.rationale}")

    ev3 = EvidenceRecord(
        id="ev-3", source="community forum", timestamp="2026-11-29T02:00:00Z",
        source_tier="community", content="Earnings surprises are a primary catalyst.",
    )
    refinery.ingest(
        ev3, statement="Earnings surprises are a primary catalyst.",
        detail="Duplicate of the primary claim.", topic="event_categories",
        kind="reference", entry_id=k1.id,
    )
    print("\nCompaction:", refinery.compact())
    print("Summary:", refinery.summary())
