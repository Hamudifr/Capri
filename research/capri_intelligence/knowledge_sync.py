"""Capri knowledge sync: let learned knowledge improve the skills.

The refinery improves knowledge and the forge builds skills from knowledge,
but those two improvements were not directly wired: knowledge learned from
memory and corrections stayed in the refinery and did not flow back into the
base knowledge base that skills are forged from. This module invents the
**Knowledge Sync** — it merges refined knowledge back into the base knowledge
base and **re-forges the skills** that should now cite it, closing the
learned-knowledge -> skills loop.

The effect is a real improvement cycle: when memory or corrections produce new
knowledge, syncing it into the base and re-forging affected skills means the
next predictions are grounded in what the system has learned — the knowledge
improvement actually reaches the skills that use it.

Only the Python standard library is used. Research/teaching layer under
``research/``; not a production runtime path and not advice.
"""

from __future__ import annotations

from dataclasses import dataclass

from capri_intelligence.core import CapriIntelligenceCore


@dataclass
class SyncReport:
    """What one sync pass did: knowledge merged and skills refreshed."""

    synced_knowledge: int
    skills_refreshed: int
    new_knowledge_ids: tuple[str, ...]
    summary: str

    def to_dict(self) -> dict:
        return {
            "schema": "capri-knowledge-sync/v1",
            "synced_knowledge": self.synced_knowledge,
            "skills_refreshed": self.skills_refreshed,
            "new_knowledge_ids": list(self.new_knowledge_ids),
            "summary": self.summary,
        }


class KnowledgeSync:
    """Merge refined knowledge into the base and re-forge affected skills.

    ``sync()`` takes every refined knowledge entry not already in the base
    knowledge base, adds it (so the base grows with what the system learned),
    then re-forges every registered skill so its knowledge citations include
    the newly synced entries. The re-forged skills replace the old ones in
    the registry, so predictions immediately use the improved knowledge.
    """

    def __init__(self, core: CapriIntelligenceCore) -> None:
        self.core = core

    def sync(self) -> SyncReport:
        """Merge refined knowledge into the base and re-forge skills."""
        # 1. Merge refined knowledge into the base knowledge base, skipping
        #    entries already present (by id) to avoid duplicates.
        new_ids: list[str] = []
        for entry in self.core.refinery.entries():
            if self.core.knowledge.get(entry.id) is None:
                self.core.knowledge.add(entry.to_entry())
                new_ids.append(entry.id)

        # 2. Re-forge every registered skill so it picks up the new knowledge.
        #    The forge uses a deterministic id, so re-forging the same goal
        #    yields the same skill id with refreshed knowledge citations.
        skills_refreshed = 0
        for skill in self.core.registry.all():
            refreshed = self.core.forge.forge(skill.when_to_use)
            # Preserve the living-skill state (revision history, confidence)
            # from the registered skill while adopting the refreshed
            # knowledge citations and steps.
            refreshed = self._preserve_living_state(skill, refreshed)
            self.core.registry._skills[skill.id] = refreshed
            skills_refreshed += 1

        summary = (
            f"Synced {len(new_ids)} new knowledge entr(ies) into the base "
            f"and re-forged {skills_refreshed} skill(s) to use them."
        )
        return SyncReport(
            synced_knowledge=len(new_ids), skills_refreshed=skills_refreshed,
            new_knowledge_ids=tuple(new_ids), summary=summary,
        )

    def _preserve_living_state(self, old, new):
        """Keep the old skill's living state but adopt the refreshed body.

        Re-forging produces fresh steps and knowledge citations; the living
        state (revision count, evaluation history, revised confidence) is
        carried over so a sync does not erase what evaluation learned.
        """
        from capri_intelligence.skills import Skill
        return Skill(
            id=new.id, name=new.name, description=new.description,
            when_to_use=new.when_to_use, steps=new.steps,
            outputs=new.outputs, guardrails=new.guardrails,
            acceptance_criteria=new.acceptance_criteria,
            knowledge_ids=new.knowledge_ids, tags=new.tags,
            confidence=old.confidence, revision_count=old.revision_count,
            evaluation_history=old.evaluation_history,
        )


if __name__ == "__main__":
    from market_intelligence.knowledge import build_full_prediction_knowledge

    kb = build_full_prediction_knowledge()
    core = CapriIntelligenceCore(kb)
    skill = core.forge_skill("predict stock movement from earnings news")

    # Learn something: a correction and a consolidated lesson.
    rec = core.predict("2026-11-29T09:00:00Z", skill.id, "earnings beat",
                       "bullish", confidence=0.7, tags=("earnings",))
    core.record_outcome(rec.episode.id, outcome="rose", correct=True,
                        lesson="Earnings beats with guidance lift stocks.")
    core.consolidate()
    before = len(core.knowledge.entries)

    report = core.sync.sync()
    print(report.summary)
    print(f"  base knowledge: {before} -> {len(core.knowledge.entries)}")
    print(f"  new ids: {report.new_knowledge_ids}")
    refreshed = core.get_skill(skill.id)
    print(f"  skill {skill.id} now cites {len(refreshed.knowledge_ids)} "
          "knowledge entries")
