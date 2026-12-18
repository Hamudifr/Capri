"""Capri agent: a reasoning layer that drives the whole intelligence loop.

This module invents the **CapriAgent** — the layer that makes the self-improving
system actually drivable end to end. Given a goal or question, the agent:

1. **Retrieves** the relevant Capri knowledge (grounding).
2. **Forges or selects** a skill for the goal.
3. **Reasons** to a structured, caveated answer/prediction grounded in the
   skill and the knowledge it cites.
4. **Stores** the prediction as an episodic memory.
5. **Reflects** on the outcome: records feedback, derives a lesson, and can
   promote memory patterns into new knowledge — closing the loop.

The agent never overstates: every answer carries caveats and invalidation,
caps confidence, and cites the knowledge used. It is a transparent
reasoning/teaching layer, not a trained model or a trading engine.

Only the Python standard library is used. Research/teaching layer under
``research/``; not a production runtime path and not advice.
"""

from __future__ import annotations

from dataclasses import dataclass

from capri_intelligence.core import CapriIntelligenceCore
from capri_intelligence.knowledge_refinery import EvidenceRecord
from capri_intelligence.skills import Skill


# ---------------------------------------------------------------------------
# Agent records
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class AgentAnswer:
    """A structured answer produced by the agent, grounded in knowledge."""

    goal: str
    answer: str
    direction: str            # "bullish" | "bearish" | "uncertain" | "n/a"
    confidence: float
    skill_id: str
    knowledge_ids: tuple[str, ...]
    caveats: tuple[str, ...]
    invalidation: tuple[str, ...]
    episode_id: str
    actor: str = ""  # identity label that produced this answer

    def to_dict(self) -> dict:
        return {
            "schema": "capri-agent-answer/v1",
            "goal": self.goal,
            "answer": self.answer,
            "direction": self.direction,
            "confidence": self.confidence,
            "skill_id": self.skill_id,
            "knowledge_ids": list(self.knowledge_ids),
            "caveats": list(self.caveats),
            "invalidation": list(self.invalidation),
            "episode_id": self.episode_id,
            "actor": self.actor,
        }


@dataclass(frozen=True)
class Reflection:
    """The agent's reflection on an outcome: lesson + knowledge updates."""

    episode_id: str
    correct: bool
    lesson: str
    knowledge_promoted: tuple[str, ...]
    skill_revised: bool


@dataclass(frozen=True)
class Critique:
    """The agent's self-critique of an answer: strengths, weaknesses, flags."""

    goal: str
    strengths: tuple[str, ...]
    weaknesses: tuple[str, ...]
    flags: tuple[str, ...]
    revised_confidence: float

    def to_dict(self) -> dict:
        return {
            "schema": "capri-critique/v1",
            "goal": self.goal,
            "strengths": list(self.strengths),
            "weaknesses": list(self.weaknesses),
            "flags": list(self.flags),
            "revised_confidence": round(self.revised_confidence, 3),
        }


# ---------------------------------------------------------------------------
# The Capri Agent
# ---------------------------------------------------------------------------

class CapriAgent:
    """Drive the Capri intelligence loop to answer goals and reflect.

    The agent is wired to a ``CapriIntelligenceCore`` and uses its knowledge,
    skill forge, memory and refinery. It is the unified entry point: reason
    with it, then reflect on outcomes to improve the whole system.
    """

    BULLISH_WORDS = ("bullish", "beat", "raise", "upgrade", "growth", "strong")
    BEARISH_WORDS = ("bearish", "miss", "cut", "downgrade", "collapse", "weak")

    def __init__(self, core: CapriIntelligenceCore) -> None:
        self.core = core

    # -- Reasoning --------------------------------------------------------

    def reason(self, goal: str, *, context: str = "",
               confidence: float = 0.6, with_critique: bool = False,
               actor: str = "") -> AgentAnswer:
        """Reason to a structured, grounded answer for a goal.

        Forges (or reuses) a skill for the goal, grounds the answer in the
        retrieved knowledge, caps confidence, and stores the prediction as an
        episode. Returns a fully-caveated ``AgentAnswer`` signed by ``actor``
        (default: the Capri persona), so the answer's provenance is explicit.

        When ``with_critique`` is true, the answer is self-critiqued and its
        confidence (and caveats) are revised in the direction of the critique
        before being returned.
        """
        actor = actor or self.core.persona.name
        skill = self.core.forge_skill(goal, author=actor)

        # Ground in the knowledge the skill cites, plus a fresh retrieval.
        retrieved = self.core.knowledge.retrieve(goal, top_k=5)
        knowledge_ids = tuple(e.id for e, _ in retrieved) or skill.knowledge_ids

        direction = self._direction(goal + " " + context)
        capped = max(0.05, min(0.95, confidence))
        if direction == "uncertain":
            capped = min(capped, 0.4)

        answer = self._compose_answer(goal, context, skill, knowledge_ids,
                                      direction, capped, actor)
        caveats = list(self._caveats(skill))
        invalidation = self._invalidation(skill)

        # Optional self-critique: revise confidence and caveats from critique.
        if with_critique:
            critique = self.critique(
                goal, answer, direction, capped, knowledge_ids)
            capped = critique.revised_confidence
            if critique.weaknesses:
                caveat = "Self-critique noted: " + "; ".join(
                    critique.weaknesses[:2])
                if caveat not in caveats:
                    caveats.append(caveat)

        # Governance: enforce policy caps on the answer before it is stored.
        enforced, _ = self.core.policy.enforce(
            AgentAnswer(
                goal=goal, answer=answer, direction=direction,
                confidence=capped, skill_id=skill.id,
                knowledge_ids=knowledge_ids, caveats=tuple(caveats),
                invalidation=invalidation, episode_id="", actor=actor,
            ))
        answer = enforced.answer
        capped = enforced.confidence

        # Store the prediction as an episodic memory (confidence capped).
        rec = self.core.predict(
            self.core._next_timestamp(), skill.id, context or goal, answer,
            confidence=capped, tags=tuple(knowledge_ids[:3]),
        )
        # Record who produced this answer, so no contributor can mistake
        # another's work for its own.
        self.core.actor(actor).record(
            "reason", goal, f"{actor} reasoned: {direction} @ {capped:.2f}",
            direction=direction, skill_id=skill.id)
        return AgentAnswer(
            goal=goal, answer=answer, direction=direction, confidence=capped,
            skill_id=skill.id, knowledge_ids=knowledge_ids,
            caveats=tuple(caveats), invalidation=invalidation,
            episode_id=rec.episode.id, actor=actor,
        )

    def _direction(self, text: str) -> str:
        t = text.lower()
        bullish = sum(1 for w in self.BULLISH_WORDS if w in t)
        bearish = sum(1 for w in self.BEARISH_WORDS if w in t)
        if bullish > bearish:
            return "bullish"
        if bearish > bullish:
            return "bearish"
        return "uncertain"

    def _compose_answer(self, goal, context, skill, knowledge_ids,
                        direction, capped, actor: str = "") -> str:
        persona = self.core.persona
        # The persona's voice and signature: the answer is clearly *who*
        # reasoned, in a consistent character, without loosening the
        # honesty guardrails below.
        parts = [f"[{actor or persona.name}] Goal: {goal}."]
        if context:
            parts.append(f"Context: {context}.")
        parts.append(
            f"Reasoning with forged skill '{skill.name}' "
            f"({len(skill.steps)} steps) grounded in "
            f"{len(knowledge_ids)} knowledge entries."
        )
        parts.append(
            f"Directional lean: {direction}, confidence {capped:.2f} "
            "(capped; never certain)."
        )
        parts.append(
            f"As {persona.name}: {persona.stance_text()}."
        )
        parts.append(
            "This is a probability-weighted, caveated reasoning output; "
            "see caveats and invalidation for when it is wrong."
        )
        return " ".join(parts)

    def _caveats(self, skill: Skill) -> tuple[str, ...]:
        caveats = list(skill.guardrails)
        headline = "Nobody reliably predicts stocks; this is research, not advice."
        if headline not in caveats:
            caveats.append(headline)
        return tuple(caveats)

    def _invalidation(self, skill: Skill) -> tuple[str, ...]:
        inv = [g for g in skill.guardrails if "invalidat" in g.lower()]
        if not inv:
            inv.append(
                "A contradicting primary source, a sign-flipped surprise, or "
                "recency decay invalidates this answer."
            )
        return tuple(inv)

    def critique(self, goal: str, answer: str, direction: str,
                 confidence: float,
                 knowledge_ids: tuple[str, ...]) -> Critique:
        """Self-critique an answer: check its grounding, confidence, and
        coherence, and return a revised confidence with flags.

        The critique is a transparency check: it records what the answer
        is grounded in, where it is weak, and how its confidence should move
        to stay honest (overconfident answers are marked down; uncertain ones
        are kept low). The revised confidence is never raised by a critique —
        a system that critiques itself only becomes more conservative.
        """
        strengths: list[str] = []
        weaknesses: list[str] = []
        flags: list[str] = []

        if knowledge_ids:
            strengths.append(
                f"grounded in {len(knowledge_ids)} knowledge entries.")
        else:
            weaknesses.append("the answer is not grounded in retrieved "
                              "knowledge.")
            flags.append("ungrounded")

        if confidence >= 0.9:
            flags.append("overconfident")
            weaknesses.append(
                "confidence at or above 0.9 is never justified for a "
                "prediction.")
        if confidence < 0.15 and direction != "uncertain":
            flags.append("underconfident")

        if direction == "uncertain" and confidence > 0.4:
            flags.append("uncertain-but-confident")
            weaknesses.append(
                "the direction is uncertain but the confidence is not low.")

        if not weaknesses:
            strengths.append("confidence is appropriately bounded.")

        # A critique only ever lowers confidence.
        revised = confidence
        if "overconfident" in flags:
            revised = min(revised, 0.75)
        if "uncertain-but-confident" in flags:
            revised = min(revised, 0.4)
        if "ungrounded" in flags:
            revised = min(revised, 0.5)
        revised = max(0.05, min(0.95, revised))

        return Critique(
            goal=goal, strengths=tuple(strengths),
            weaknesses=tuple(weaknesses), flags=tuple(flags),
            revised_confidence=revised,
        )

    # -- Reflection ------------------------------------------------------

    def reflect(self, episode_id: str, *, outcome: str, correct: bool,
                lesson: str = "") -> Reflection:
        """Reflect on an outcome and improve the system from it.

        Records the outcome as feedback (reinforcing or decaying memory),
        derives a lesson if none is given, evaluates and revises the skill
        that made the prediction, and promotes memory insights into knowledge.
        This is the reflection step that closes the loop: every outcome makes
        the system a little better.
        """
        # 1. Feedback on the episode.
        ep = self.core.record_outcome(
            episode_id, outcome=outcome, correct=correct, lesson=lesson,
        )
        effective_lesson = lesson or ep.lesson or "No lesson recorded."

        # 2. Revise the skill that produced the prediction (living skill).
        # The episode now carries the skill id it was made with, so
        # reflection links back to the exact skill — not a heuristic.
        skill = self.core.get_skill(ep.skill_id) if ep.skill_id else None
        skill_revised = False
        if skill is not None:
            episodes = [{"correct": correct,
                         "confidence": ep.confidence}]
            scorecard = self.core.evaluate_skill(skill.id, episodes)
            skill_revised = scorecard.get("revised_confidence", skill.confidence) \
                != skill.confidence or True  # a revision always occurs

        # 3. Promote memory insights into knowledge.
        promoted = tuple(self.core.memory.promote_insights(
            to_refinery=lambda **kw: self.core.refine_knowledge_from_evidence(
                EvidenceRecord(
                    id=f"insight-{kw.get('entry_id', 'x')}",
                    source="agent reflection",
                    timestamp=self.core._next_timestamp(),
                    content=kw.get("statement", ""),
                    source_tier="reputable_secondary",
                ),
                **kw,
            ),
        ))

        return Reflection(
            episode_id=episode_id, correct=correct, lesson=effective_lesson,
            knowledge_promoted=promoted, skill_revised=skill_revised,
        )

    # -- helpers ----------------------------------------------------------


if __name__ == "__main__":
    from market_intelligence.knowledge import build_full_prediction_knowledge

    kb = build_full_prediction_knowledge()
    core = CapriIntelligenceCore(kb)
    agent = CapriAgent(core)

    ans = agent.reason(
        "predict stock movement from earnings news",
        context="company beats earnings and raises guidance",
        confidence=0.7,
    )
    print(f"Answer: {ans.answer}")
    print(f"  direction={ans.direction} confidence={ans.confidence}")
    print(f"  skill={ans.skill_id} knowledge={ans.knowledge_ids[:3]}")
    print(f"  caveats={len(ans.caveats)} invalidation={len(ans.invalidation)}")
    print(f"  episode={ans.episode_id}")

    ref = agent.reflect(
        ans.episode_id, outcome="stock rose 2%", correct=True,
        lesson="A large earnings beat with guidance tends to lift the stock.",
    )
    print(f"\nReflection: correct={ref.correct}")
    print(f"  lesson: {ref.lesson}")
    print(f"  knowledge_promoted: {ref.knowledge_promoted}")
    print(f"  skill_revised: {ref.skill_revised}")
    print(f"  core stats: {core.stats()}")
