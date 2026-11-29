"""Capri state store: persist the whole system so improvement endures.

Every layer improves over time, but in-memory improvement is lost when the
process ends. This module invents the **State Store**: it captures the full
state of a ``CapriIntelligenceCore`` — its skills, refined knowledge,
memory (episodes + semantic lessons), calibration, corrections, and
counters — as a plain JSON-serializable dict, and restores it into a fresh
core. Improvement that happened in one run is durable in the next.

The state is deliberately explicit and inspectable: ``capture()`` returns a
nested dict you can read, ``save()``/``load()`` write it to a file, and
``restore()`` rebuilds a live core from it. This turns the self-improving
loop from a per-process experiment into a persistent, checkpointable system.

Only the Python standard library is used. Research/teaching layer under
``research/``; not a production runtime path and not advice.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path

from capri_intelligence.core import CapriIntelligenceCore
from capri_intelligence.knowledge_refinery import (
    KnowledgeVersion,
    RefinedKnowledge,
)
from capri_intelligence.memory import Episode, SemanticMemory
from capri_intelligence.skills import Skill, SkillStep


@dataclass
class CapriState:
    """A serializable snapshot of the whole Capri system."""

    skills: list[dict] = field(default_factory=list)
    knowledge: list[dict] = field(default_factory=list)
    episodes: list[dict] = field(default_factory=list)
    semantic: list[dict] = field(default_factory=list)
    calibrator: dict = field(default_factory=dict)
    corrections: list[dict] = field(default_factory=list)
    learned: list[str] = field(default_factory=list)
    counters: dict = field(default_factory=dict)
    identities: list[dict] = field(default_factory=list)
    attribution: list[dict] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "schema": "capri-state/v1",
            **asdict(self),
        }


class StateStore:
    """Capture and restore the full state of a CapriIntelligenceCore.

    ``capture()`` serializes the core's skills, refined knowledge, memory,
    calibration, corrections and counters into a ``CapriState``. ``restore()``
    rebuilds a live core from that state. ``save()``/``load()`` handle files.
    """

    def __init__(self, core: CapriIntelligenceCore | None = None) -> None:
        self.core = core

    # -- Capture ----------------------------------------------------------

    def capture(self, core: CapriIntelligenceCore) -> CapriState:
        """Serialize a core's full state into a CapriState."""
        skills = [asdict(s) for s in core.registry.all()]
        knowledge = [asdict(e) for e in core.refinery.entries()]
        episodes = [asdict(e) for e in core.memory.episodes]
        semantic = [asdict(s) for s in core.memory.semantic]
        cal = core.calibrator
        calibrator = {
            "n_bins": cal.n_bins,
            "sums": list(cal._sums),
            "counts": list(cal._counts),
        }
        corrector = core.corrector
        return CapriState(
            skills=skills, knowledge=knowledge, episodes=episodes,
            semantic=semantic, calibrator=calibrator,
            corrections=[dict(c) for c in corrector.corrections],
            learned=sorted(corrector._learned),
            counters={
                "memory_counter": core.memory._counter,
                "timestamps": list(core._timestamps),
            },
            identities=[i.to_dict() for i in core.identity.all()],
            attribution=[r.to_dict() for r in core.attribution.records()],
        )

    # -- Restore ---------------------------------------------------------

    def restore(self, core: CapriIntelligenceCore,
                state: CapriState | dict) -> CapriIntelligenceCore:
        """Rebuild a core's state from a captured CapriState or dict."""
        if isinstance(state, dict):
            state = CapriState(**{k: v for k, v in state.items()
                                  if k in CapriState.__dataclass_fields__})

        # Skills.
        core.registry._skills = {}
        for sd in state.skills:
            core.registry._skills[sd["id"]] = self._skill_from_dict(sd)

        # Refined knowledge.
        core.refinery._entries = {}
        for kd in state.knowledge:
            entry = RefinedKnowledge(
                id=kd["id"], topic=kd["topic"], kind=kd["kind"],
                statement=kd["statement"], detail=kd["detail"],
                confidence=kd["confidence"], tags=tuple(kd["tags"]),
                author=kd.get("author", ""),
                history=[
                    KnowledgeVersion(
                        statement=v["statement"], detail=v["detail"],
                        confidence=v["confidence"], rationale=v["rationale"],
                        version=v["version"],
                    )
                    for v in kd["history"]
                ],
            )
            core.refinery._entries[entry.id] = entry

        # Memory.
        core.memory.episodes = [
            Episode(
                id=e["id"], timestamp=e["timestamp"], context=e["context"],
                prediction=e["prediction"], outcome=e["outcome"],
                correct=e["correct"], confidence=e["confidence"],
                lesson=e["lesson"], importance=e["importance"],
                tags=tuple(e["tags"]), skill_id=e.get("skill_id", ""),
                reinforcement=e["reinforcement"],
            )
            for e in state.episodes
        ]
        core.memory.semantic = [
            SemanticMemory(
                id=s["id"], statement=s["statement"], detail=s["detail"],
                confidence=s["confidence"],
                source_episode_ids=tuple(s["source_episode_ids"]),
                tags=tuple(s["tags"]),
            )
            for s in state.semantic
        ]

        # Calibrator.
        cal = core.calibrator
        cal.n_bins = state.calibrator.get("n_bins", cal.n_bins)
        cal._sums = list(state.calibrator.get("sums", []))
        cal._counts = list(state.calibrator.get("counts", []))

        # Corrections.
        corrector = core.corrector
        corrector.corrections = [dict(c) for c in state.corrections]
        corrector._learned = set(state.learned)

        # Counters.
        core.memory._counter = state.counters.get("memory_counter", 0)
        core._timestamps = list(state.counters.get("timestamps", []))

        # Contributors and attribution: provenance endures across runs.
        from capri_intelligence.attribution import AttributionRecord
        from capri_intelligence.identity import AgentIdentity
        registry = core.identity
        for idd in state.identities:
            identity = AgentIdentity(
                id=idd["id"], label=idd["label"], role=idd["role"],
                kind=idd.get("kind", "agent"),
                traits=tuple(idd.get("traits", ())),
                created_at=idd.get("created_at", ""),
            )
            registry._by_id[identity.id] = identity
            registry._by_label[identity.label] = identity.id
        core.attribution._records = [
            AttributionRecord(
                actor=r["actor"], actor_label=r["actor_label"],
                action=r["action"], target=r["target"],
                summary=r.get("summary", ""),
                timestamp=r.get("timestamp", ""),
                data=dict(r.get("data", {})),
            )
            for r in state.attribution
        ]
        return core

    def _skill_from_dict(self, sd: dict) -> Skill:
        return Skill(
            id=sd["id"], name=sd["name"], description=sd["description"],
            when_to_use=sd["when_to_use"],
            steps=tuple(
                SkillStep(
                    id=st["id"], title=st["title"], detail=st["detail"],
                    knowledge_ids=tuple(st["knowledge_ids"]),
                )
                for st in sd["steps"]
            ),
            outputs=tuple(sd["outputs"]),
            guardrails=tuple(sd["guardrails"]),
            acceptance_criteria=tuple(sd["acceptance_criteria"]),
            knowledge_ids=tuple(sd["knowledge_ids"]),
            tags=tuple(sd["tags"]),
            confidence=sd["confidence"],
            revision_count=sd["revision_count"],
            evaluation_history=tuple(sd["evaluation_history"]),
            author=sd.get("author", ""),
        )

    # -- File I/O --------------------------------------------------------

    def save(self, core: CapriIntelligenceCore, path: str | Path) -> Path:
        """Capture the core and write it to a JSON file."""
        state = self.capture(core)
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(state.to_dict(), indent=2), encoding="utf-8")
        return p

    def load(self, core: CapriIntelligenceCore,
             path: str | Path) -> CapriIntelligenceCore:
        """Read a state file and restore it into the core."""
        p = Path(path)
        data = json.loads(p.read_text(encoding="utf-8"))
        return self.restore(core, data)


if __name__ == "__main__":
    from market_intelligence.knowledge import build_full_prediction_knowledge

    kb = build_full_prediction_knowledge()
    core = CapriIntelligenceCore(kb)
    skill = core.forge_skill("predict stock movement from earnings news")
    rec = core.predict("2026-11-29T09:00:00Z", skill.id, "earnings beat",
                       "bullish", confidence=0.7, tags=("earnings",))
    core.record_outcome(rec.episode.id, outcome="rose", correct=True,
                        lesson="Earnings beats lift stocks.")
    core.consolidate()

    store = StateStore()
    state = store.capture(core)
    print(f"Captured state: {len(state.skills)} skills, "
          f"{len(state.knowledge)} knowledge, "
          f"{len(state.episodes)} episodes")

    # Restore into a fresh core and confirm it survived.
    fresh = CapriIntelligenceCore(build_full_prediction_knowledge())
    store.restore(fresh, state)
    print(f"Restored: {len(fresh.registry.all())} skills, "
          f"{len(fresh.memory.episodes)} episodes, "
          f"{fresh.refinery.summary()['entry_count']} knowledge")
    print(f"Calibrated after restore: {fresh.calibrator.is_calibrated()}")
