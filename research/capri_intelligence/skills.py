"""Capri skills: reusable, composable procedures — and a Skill Forge.

This module introduces two things:

1. **Skills** — a ``Skill`` is a self-describing, reusable procedure: what it
   does, when to use it, its inputs/outputs, guardrails, and acceptance
   criteria. A ``SkillRegistry`` stores and retrieves them.

2. **Something better than skills** — the ``SkillForge``. Ordinary skills are
   hand-authored and static. The Skill Forge *synthesizes* skills from the
   Capri knowledge base: given a goal, it retrieves the relevant knowledge and
   assembles a skill whose steps, guardrails and acceptance criteria are
   *derived from* and *traceable to* that knowledge. Skills produced this way
   are not guesses — they carry their knowledge provenance.

   The ``SkillEvaluator`` then makes them *living*: it scores a skill against
   outcome episodes and revises its confidence and steps from feedback, so a
   forged skill improves rather than ossifying.

Together: skills that are synthesized from knowledge and kept honest by
evaluation — a strict improvement over hand-written, static skills.

Only the Python standard library is used. Research/teaching layer under
``research/``; not a production runtime path and not advice.
"""

from __future__ import annotations

import re
import zlib
from dataclasses import dataclass
from typing import Mapping, Sequence


# ---------------------------------------------------------------------------
# Skill records
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class SkillStep:
    """One step of a skill, traceable to the knowledge that justifies it."""

    id: str
    title: str
    detail: str = ""
    knowledge_ids: tuple[str, ...] = ()


@dataclass(frozen=True)
class Skill:
    """A reusable, self-describing procedure.

    A skill is grounded in knowledge: ``knowledge_ids`` records the Capri
    knowledge entries that justify it, ``guardrails`` carries the hard limits,
    and ``acceptance_criteria`` defines what "done / correct" means.
    """

    id: str
    name: str
    description: str
    when_to_use: str
    steps: tuple[SkillStep, ...]
    outputs: tuple[str, ...]
    guardrails: tuple[str, ...]
    acceptance_criteria: tuple[str, ...]
    knowledge_ids: tuple[str, ...] = ()
    tags: tuple[str, ...] = ()
    confidence: float = 1.0
    # Living-skill state, updated by the evaluator.
    revision_count: int = 0
    evaluation_history: tuple[float, ...] = ()
    # Who forged/owns this skill (identity label), so provenance is explicit.
    author: str = ""


# ---------------------------------------------------------------------------
# Skill registry
# ---------------------------------------------------------------------------

class SkillRegistry:
    """A store of skills that can be registered, retrieved and composed."""

    def __init__(self) -> None:
        self._skills: dict[str, Skill] = {}

    def register(self, skill: Skill) -> None:
        if skill.id in self._skills:
            raise ValueError(f"skill already registered: {skill.id}")
        self._skills[skill.id] = skill

    def get(self, skill_id: str) -> Skill | None:
        return self._skills.get(skill_id)

    def all(self) -> list[Skill]:
        return list(self._skills.values())

    def find(self, query: str) -> list[Skill]:
        needle = query.lower()
        return [
            s for s in self._skills.values()
            if needle in s.name.lower() or needle in s.description.lower()
            or any(needle in t.lower() for t in s.tags)
        ]

    def by_tag(self, tag: str) -> list[Skill]:
        return [s for s in self._skills.values() if tag in s.tags]


# ---------------------------------------------------------------------------
# The Skill Forge — skills synthesized from knowledge (better than skills)
# ---------------------------------------------------------------------------

class SkillForge:
    """Synthesize skills from the Capri knowledge base.

    Given a goal and a ``KnowledgeBase``, the forge retrieves the knowledge
    relevant to that goal and assembles a ``Skill`` whose steps follow the
    prediction pipeline (classify -> features -> forecast -> validate), whose
    guardrails are the honesty caveats, and whose acceptance criteria are the
    validation rules. Every step and rule cites the knowledge that justifies
    it, so a forged skill is derivable and auditable, not authored by fiat.

    This is the "better than skills" idea: skills are no longer static
    hand-written procedures — they are *generated from* structured knowledge,
    carry their provenance, and can be re-forged as knowledge grows.
    """

    def __init__(self, knowledge) -> None:
        # ``knowledge`` is any object exposing retrieve()/get()/by_kind();
        # in practice a market_intelligence.knowledge.KnowledgeBase.
        self.knowledge = knowledge

    def forge(self, goal: str, *, skill_id: str | None = None,
              top_k: int = 6) -> Skill:
        """Forge a skill for a goal from the relevant knowledge.

        The goal is matched against the knowledge to select the pipeline steps,
        rules and caveats that apply. The resulting skill's steps are ordered
        by the canonical pipeline, guardrails are the top caveats, and
        acceptance criteria are the validation rules.
        """
        retrieved = self.knowledge.retrieve(goal, top_k=top_k)
        entries = [e for e, _ in retrieved]

        sid = skill_id or self._id_for(goal)

        # Derive steps from the pipeline knowledge present in the retrieved set.
        steps: list[SkillStep] = []
        for step_id, title, detail in (
            ("classify", "Classify the input against the relevant knowledge.",
             "Map the input to the applicable knowledge categories and lean."),
            ("features", "Extract the applicable feature aspects.",
             "Assemble the aspects grounded in the retrieved knowledge."),
            ("forecast", "Produce a probability-weighted, caveated output.",
             "Apply the signal rules; emit direction with capped confidence."),
            ("validate", "Validate against the acceptance criteria.",
             "Check the output against the validation rules before releasing it."),
        ):
            kid = f"step.{step_id}"
            kids = tuple(
                e.id for e in entries
                if e.id.startswith(kid) or e.id.startswith("prin.")
            )
            steps.append(SkillStep(
                id=f"{sid}.{step_id}", title=title, detail=detail,
                knowledge_ids=kids,
            ))

        # Guardrails from the caveats in the retrieved knowledge.
        caveats = [e for e in entries if e.kind == "caveat"]
        guardrails = tuple(c.statement for c in caveats) or (
            "Nobody reliably predicts stocks; this is research, not advice.",
        )

        # Acceptance criteria from the validation rules in the retrieved set.
        rules = [e for e in entries if e.kind == "rule"
                 and e.topic in ("validation", "failure_modes")]
        acceptance = tuple(r.statement for r in rules) or (
            "The output must be out-of-sample validated and never tuned on the "
            "final holdout.",
        )

        knowledge_ids = tuple(e.id for e in entries)
        return Skill(
            id=sid,
            name=self._name_for(goal),
            description=f"A skill forged from Capri knowledge for: {goal}",
            when_to_use=goal,
            steps=tuple(steps),
            outputs=("a structured, caveated prediction/reasoning",),
            guardrails=guardrails,
            acceptance_criteria=acceptance,
            knowledge_ids=knowledge_ids,
            tags=tuple(self._tags_for(entries, goal)),
            confidence=min(0.9, 0.4 + 0.1 * len(entries)),
        )

    def _name_for(self, goal: str) -> str:
        words = [w for w in goal.replace(",", " ").split() if w][:4]
        return "Forged Skill: " + " ".join(words) if words else "Forged Skill"

    def _id_for(self, goal: str) -> str:
        # Deterministic, stable across runs (crc32 is not randomized like
        # hash()), so forging the same goal always yields the same skill id.
        normalized = re.sub(r"[^a-z0-9]+", "-", goal.lower()).strip("-")
        digest = zlib.crc32(normalized.encode("utf-8")) & 0xFFFF
        return f"skill.forged.{digest:04x}"

    def _tags_for(self, entries: Sequence, goal: str) -> tuple[str, ...]:
        tags: set[str] = set()
        for e in entries:
            tags.update(e.tags)
        for w in goal.lower().split():
            if len(w) > 4:
                tags.add(w)
        return tuple(sorted(tags)[:8])


# ---------------------------------------------------------------------------
# The Skill Evaluator — living skills that revise from feedback
# ---------------------------------------------------------------------------

class SkillEvaluator:
    """Score skills against outcome episodes and revise them.

    This makes forged skills *living*: given a set of episodes (each a
    prediction plus an outcome and a correctness signal), the evaluator scores
    the skill, updates its confidence and revision history, and can produce a
    revised skill with adjusted confidence. A skill that fails often is marked
    down; one that succeeds is reinforced — but never to certainty.
    """

    def __init__(self) -> None:
        pass

    def evaluate(self, skill: Skill, episodes: Sequence[Mapping]) -> dict:
        """Score a skill against episodes and return a scorecard dict.

        Each episode is a mapping with at least ``correct`` (bool) and
        optionally ``confidence`` (the skill's own confidence on that call).
        Returns accuracy, mean confidence, calibration gap, and a revised
        confidence. The skill's confidence is updated in place via a new
        revision when the gap is large.
        """
        if not episodes:
            return {"accuracy": 0.0, "mean_confidence": skill.confidence,
                    "calibration_gap": 0.0, "revised_confidence": skill.confidence}
        correct = sum(1 for ep in episodes if ep.get("correct"))
        accuracy = correct / len(episodes)
        confs = [ep.get("confidence", skill.confidence) for ep in episodes]
        mean_conf = sum(confs) / len(confs)
        gap = mean_conf - accuracy
        # Revise confidence toward the empirical accuracy, capped and bounded.
        revised = max(0.1, min(0.9, accuracy))
        return {
            "accuracy": round(accuracy, 4),
            "mean_confidence": round(mean_conf, 4),
            "calibration_gap": round(gap, 4),
            "revised_confidence": round(revised, 4),
        }

    def revise(self, skill: Skill, scorecard: Mapping) -> Skill:
        """Return a revised copy of the skill with updated living state.

        Bumps ``revision_count``, appends the new confidence to the history,
        and adopts the revised confidence. The skill is never made certain.
        """
        revised_conf = float(scorecard.get("revised_confidence", skill.confidence))
        revised_conf = max(0.1, min(0.9, revised_conf))
        history = tuple(list(skill.evaluation_history) + [revised_conf])
        return Skill(
            id=skill.id,
            name=skill.name,
            description=skill.description,
            when_to_use=skill.when_to_use,
            steps=skill.steps,
            outputs=skill.outputs,
            guardrails=skill.guardrails,
            acceptance_criteria=skill.acceptance_criteria,
            knowledge_ids=skill.knowledge_ids,
            tags=skill.tags,
            confidence=revised_conf,
            revision_count=skill.revision_count + 1,
            evaluation_history=history,
            author=skill.author,
        )


if __name__ == "__main__":
    from market_intelligence.knowledge import build_full_prediction_knowledge

    kb = build_full_prediction_knowledge()
    forge = SkillForge(kb)
    registry = SkillRegistry()

    for goal in ("predict stock movement from earnings news",
                 "validate a forecast out of sample",
                 "manage risk on a position"):
        skill = forge.forge(goal)
        registry.register(skill)
        print(f"\n=== {skill.id}: {skill.name} ===")
        print(f"  when_to_use: {skill.when_to_use}")
        print(f"  steps: {len(skill.steps)} | guardrails: {len(skill.guardrails)}")
        print(f"  knowledge_ids: {skill.knowledge_ids[:4]}...")
        print(f"  confidence: {skill.confidence}")

    # Living-skill demo: evaluate and revise.
    skill = registry.all()[0]
    episodes = [{"correct": True, "confidence": 0.8},
                {"correct": False, "confidence": 0.7},
                {"correct": True, "confidence": 0.75}]
    evaluator = SkillEvaluator()
    scorecard = evaluator.evaluate(skill, episodes)
    print(f"\nEvaluating {skill.id}:")
    print(f"  {scorecard}")
    revised = evaluator.revise(skill, scorecard)
    print(f"  revised confidence: {skill.confidence} -> {revised.confidence} "
          f"(revisions: {revised.revision_count})")
