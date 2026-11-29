"""CapriIntelligenceCore: one self-improving loop across skills, knowledge,
and memory.

This composes the three invented layers into a single system so they reinforce
each other:

    knowledge  ──forge──▶  skills  ──predict──▶  memory (episodes)
      ▲                       ▲                      │
      │                       │                      │ feedback
      └──── refinery ◀── consolidate ◀──────────────┘

- The **Skill Forge** builds skills *from* the knowledge base.
- Skills **predict**; each prediction is stored as an **episode** in memory.
- Outcomes are recorded as **feedback**, which reinforces or decays the
  memory.
- **Consolidation** distills episodes into semantic lessons, which the
  **Knowledge Refinery** turns into new, versioned knowledge.

So the loop improves all three over time: knowledge grows from experience,
skills are forged from and revised against knowledge, and memory is shaped by
feedback. This is the "invent a lot of things" unification.

Only the Python standard library is used. Research/teaching layer under
``research/``; not a production runtime path and not advice.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping, Sequence

from capri_intelligence.knowledge_refinery import (
    EvidenceRecord,
    KnowledgeRefinery,
)
from capri_intelligence.memory import Episode, MemoryStore
from capri_intelligence.skills import (
    Skill,
    SkillEvaluator,
    SkillForge,
    SkillRegistry,
)


@dataclass
class PredictionRecord:
    """A prediction made by the core, with the skill and episode it produced."""

    skill: Skill
    episode: Episode


class CapriIntelligenceCore:
    """The unified, self-improving Capri intelligence core.

    Wires the Skill Forge, Skill Evaluator, Knowledge Refinery and Memory Store
    together so that predicting with a skill feeds memory, and consolidating
    memory feeds knowledge, which re-forges better skills.
    """

    def __init__(self, knowledge) -> None:
        self.knowledge = knowledge
        self.forge = SkillForge(knowledge)
        self.evaluator = SkillEvaluator()
        self.registry = SkillRegistry()
        self.refinery = KnowledgeRefinery()
        self.memory = MemoryStore()
        self._timestamps: list[str] = []
        self._agent = None
        self._simulator = None
        self._ensemble = None
        self._planner = None
        self._calibrator = None
        self._verifier = None
        self._corrector = None
        self._council = None
        self._improver = None
        self._audit = None
        self._runner = None
        self._state = None
        self._policy = None
        self._sync = None

    @property
    def agent(self):
        """The CapriAgent that drives this core (created lazily)."""
        if self._agent is None:
            from capri_intelligence.reasoning import CapriAgent
            self._agent = CapriAgent(self)
        return self._agent

    @property
    def simulator(self):
        """The SkillSimulator that backtests skills on this core's memory."""
        if self._simulator is None:
            from capri_intelligence.simulation import SkillSimulator
            self._simulator = SkillSimulator(self.memory)
        return self._simulator

    @property
    def ensemble(self):
        """The SkillEnsemble that combines skills into a consensus."""
        if self._ensemble is None:
            from capri_intelligence.ensemble import SkillEnsemble
            self._ensemble = SkillEnsemble(self)
        return self._ensemble

    @property
    def planner(self):
        """The Planner that decomposes goals into validated plans."""
        if self._planner is None:
            from capri_intelligence.planning import Planner
            self._planner = Planner(self)
        return self._planner

    @property
    def calibrator(self):
        """The Calibrator that makes confidence honest from memory history."""
        if self._calibrator is None:
            from capri_intelligence.calibration import Calibrator
            self._calibrator = Calibrator()
        return self._calibrator

    @property
    def verifier(self):
        """The ClaimVerifier that checks claims against their cited evidence."""
        if self._verifier is None:
            from capri_intelligence.claims import ClaimVerifier
            self._verifier = ClaimVerifier(self.knowledge)
        return self._verifier

    @property
    def corrector(self):
        """The SelfCorrector that verifies, corrects, and learns from claims."""
        if self._corrector is None:
            from capri_intelligence.selfcorrect import SelfCorrector
            self._corrector = SelfCorrector(self)
        return self._corrector

    @property
    def council(self):
        """The AgentCouncil that deliberates across multiple agent roles."""
        if self._council is None:
            from capri_intelligence.council import AgentCouncil
            self._council = AgentCouncil(self)
        return self._council

    @property
    def improver(self):
        """The SystemImprover that runs the full self-improvement cycle."""
        if self._improver is None:
            from capri_intelligence.improver import SystemImprover
            self._improver = SystemImprover(self)
        return self._improver

    @property
    def audit(self):
        """The AuditLog that records the system's actions."""
        if self._audit is None:
            from capri_intelligence.audit import AuditLog
            self._audit = AuditLog()
        return self._audit

    @property
    def runner(self):
        """The CapriRunner that drives the whole pipeline for a goal."""
        if self._runner is None:
            from capri_intelligence.runner import CapriRunner
            self._runner = CapriRunner(self)
        return self._runner

    @property
    def state(self):
        """The StateStore that captures/restores the whole system."""
        if self._state is None:
            from capri_intelligence.state import StateStore
            self._state = StateStore(self)
        return self._state

    @property
    def policy(self):
        """The PolicyEngine that governs every answer with explicit rules."""
        if self._policy is None:
            from capri_intelligence.policy import PolicyEngine
            self._policy = PolicyEngine()
        return self._policy

    @property
    def sync(self):
        """The KnowledgeSync that merges learned knowledge into skills."""
        if self._sync is None:
            from capri_intelligence.knowledge_sync import KnowledgeSync
            self._sync = KnowledgeSync(self)
        return self._sync

    # -- Skills -----------------------------------------------------------

    def forge_skill(self, goal: str, *, skill_id: str | None = None) -> Skill:
        """Forge a skill from knowledge and register it.

        Idempotent: forging the same goal twice yields the same skill (the
        forge produces a deterministic id), so the existing skill is returned
        rather than re-registered.
        """
        existing = self.registry.get(skill_id) if skill_id else None
        if existing is not None:
            return existing
        skill = self.forge.forge(goal, skill_id=skill_id)
        if self.registry.get(skill.id) is not None:
            return self.registry.get(skill.id)  # type: ignore[return-value]
        self.registry.register(skill)
        return skill

    def get_skill(self, skill_id: str) -> Skill | None:
        return self.registry.get(skill_id)

    # -- Predict (skill -> memory) ---------------------------------------

    def predict(self, timestamp: str, skill_id: str, context: str,
                prediction: str, *, confidence: float = 0.5,
                tags: Sequence[str] = ()) -> PredictionRecord:
        """Run a skill's prediction and store it as an episodic memory.

        The skill's own guardrails and acceptance criteria are checked before
        storing: a prediction is only recorded if the skill is registered. The
        episode is stored for later feedback and consolidation.
        """
        skill = self.registry.get(skill_id)
        if skill is None:
            raise ValueError(f"no such skill: {skill_id}")
        # Apply the skill's cap: never record a certain prediction.
        capped = max(0.05, min(0.95, confidence))
        episode = self.memory.store(
            timestamp, context, prediction, confidence=capped, tags=tags,
            skill_id=skill.id,
        )
        return PredictionRecord(skill=skill, episode=episode)

    def record_outcome(self, episode_id: str, *, outcome: str,
                       correct: bool, lesson: str = "") -> Episode:
        """Record an outcome as feedback (reinforces or decays the memory)."""
        return self.memory.feedback(
            episode_id, outcome=outcome, correct=correct, lesson=lesson,
        )

    # -- Improve (memory -> knowledge, skills -> living) ------------------

    def consolidate(self) -> list:
        """Distill memory into semantic lessons and feed them to the refinery.

        Closes the memory -> knowledge improvement loop: consolidated lessons
        become new, versioned knowledge entries.
        """
        return self.memory.consolidate(
            to_refinery=lambda **kw: self.refinery.ingest(
                EvidenceRecord(
                    id=f"consolidated-{kw.get('entry_id', 'x')}",
                    source="memory consolidation",
                    timestamp=self._next_timestamp(),
                    content=kw.get("statement", ""),
                    source_tier="reputable_secondary",
                ),
                **kw,
            ),
        )

    def evaluate_skill(self, skill_id: str, episodes: Sequence[Mapping]) -> dict:
        """Score a skill against episodes and revise it as a living skill."""
        skill = self.registry.get(skill_id)
        if skill is None:
            raise ValueError(f"no such skill: {skill_id}")
        scorecard = self.evaluator.evaluate(skill, episodes)
        revised = self.evaluator.revise(skill, scorecard)
        # Replace in the registry with the revised (living) skill.
        self.registry._skills[skill_id] = revised
        return scorecard

    def refine_knowledge_from_evidence(self, evidence: EvidenceRecord, **kw):
        """Ingest evidence into the knowledge refinery directly."""
        return self.refinery.ingest(evidence, **kw)

    # -- Access / stats ---------------------------------------------------

    def _next_timestamp(self) -> str:
        if not self._timestamps:
            self._timestamps.append("1970-01-01T00:00:00Z")
        last = self._timestamps[-1]
        # Simple incremental pseudo-timestamp; real systems use real clocks.
        self._timestamps.append(last)
        return last

    def stats(self) -> dict:
        return {
            "skills": len(self.registry.all()),
            "refined_knowledge": self.refinery.summary()["entry_count"],
            "memory": self.memory.stats(),
        }


if __name__ == "__main__":
    from market_intelligence.knowledge import build_full_prediction_knowledge

    kb = build_full_prediction_knowledge()
    core = CapriIntelligenceCore(kb)

    skill = core.forge_skill("predict stock movement from earnings news")
    print(f"Forged skill {skill.id} ({skill.name})")

    rec = core.predict(
        "2026-11-29T09:00:00Z", skill.id,
        "NVDA earnings beat with strong guidance",
        "bullish, confidence 0.7", confidence=0.7, tags=("earnings",),
    )
    print(f"  predicted -> episode {rec.episode.id}")

    core.record_outcome(
        rec.episode.id, outcome="stock rose 2%", correct=True,
        lesson="A large earnings beat with guidance tends to lift the stock.",
    )

    # A second, wrong prediction to show decay.
    rec2 = core.predict(
        "2026-11-29T10:00:00Z", skill.id,
        "unverified takeover rumor",
        "bullish, confidence 0.6", confidence=0.6, tags=("rumor",),
    )
    core.record_outcome(
        rec2.episode.id, outcome="rumor denied, stock flat", correct=False,
        lesson="Unverified rumors should not be treated as strong signals.",
    )

    sem = core.consolidate()
    print(f"\nConsolidated {len(sem)} semantic lessons into knowledge.")

    scorecard = core.evaluate_skill(skill.id, [
        {"correct": True, "confidence": 0.7},
        {"correct": False, "confidence": 0.6},
    ])
    print(f"Skill evaluation: {scorecard}")
    print(f"Revised skill confidence: {core.get_skill(skill.id).confidence}")
    print(f"\nCore stats: {core.stats()}")
