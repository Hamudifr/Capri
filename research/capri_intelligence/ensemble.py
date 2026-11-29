"""Capri skill ensemble: a consensus meta-skill better than any single skill.

Individual forged skills are good, but no single skill is always the right
one for a goal, and they can disagree. This module invents the **Skill
Ensemble**: it forges several candidate skills for a goal, scores each by its
simulated reliability (backtested against memory), weights them, and blends
their signals into a single **consensus** prediction.

The ensemble is the "something better than skills" layer at the top of the
skill hierarchy: instead of committing to one skill, it *combines* skills.
Its meta-confidence reflects both how reliable its members are and how much
they disagree — a strongly-disagreeing ensemble is a signal to be less
certain, not more.

Only the Python standard library is used. Research/teaching layer under
``research/``; not a production runtime path and not advice.
"""

from __future__ import annotations

import re
import zlib
from dataclasses import dataclass
from typing import Sequence

from capri_intelligence.core import CapriIntelligenceCore
from capri_intelligence.simulation import SkillSimulator
from capri_intelligence.skills import Skill, SkillStep


@dataclass(frozen=True)
class EnsembleMember:
    """One skill contributing to a consensus, with its reliability weight."""

    skill_id: str
    name: str
    reliability: float
    confidence: float
    direction: str

    def to_dict(self) -> dict:
        return {
            "skill_id": self.skill_id, "name": self.name,
            "reliability": round(self.reliability, 3),
            "confidence": round(self.confidence, 3),
            "direction": self.direction,
        }


@dataclass
class EnsemblePrediction:
    """The consensus output of the ensemble."""

    goal: str
    direction: str
    confidence: float
    members: tuple[EnsembleMember, ...]
    disagreement: float
    rationale: str
    knowledge_ids: tuple[str, ...]

    def to_dict(self) -> dict:
        return {
            "schema": "capri-ensemble/v1",
            "goal": self.goal,
            "direction": self.direction,
            "confidence": round(self.confidence, 3),
            "disagreement": round(self.disagreement, 3),
            "rationale": self.rationale,
            "knowledge_ids": list(self.knowledge_ids),
            "members": [m.to_dict() for m in self.members],
        }


class SkillEnsemble:
    """Combine forged skills into a reliability-weighted consensus.

    ``predict()`` forges a small set of candidate skills for a goal (the goal
    plus a couple of complementary framings), backtests each against memory,
    and blends their directional signals weighted by reliability. The result
    is a consensus that is more dependable than any single member, with a
    disagreement-aware confidence.
    """

    BULLISH_WORDS = ("bullish", "beat", "raise", "upgrade", "growth", "strong")
    BEARISH_WORDS = ("bearish", "miss", "cut", "downgrade", "collapse", "weak")

    def __init__(self, core: CapriIntelligenceCore) -> None:
        self.core = core
        self.simulator = SkillSimulator(core.memory)

    def predict(self, goal: str, *, context: str = "",
                confidence: float = 0.6,
                skills: Sequence[Skill] | None = None) -> EnsemblePrediction:
        """Produce a consensus prediction for a goal.

        If ``skills`` is given, those skills are the members; otherwise the
        ensemble forges a few candidate skills for the goal itself.
        """
        if skills is None:
            skills = self._candidate_skills(goal)

        members: list[EnsembleMember] = []
        for skill in skills:
            report = self.simulator.simulate(skill)
            # Reliability: accuracy blended with robustness. A skill with no
            # history is given a neutral, low-but-not-zero weight.
            reliability = report.accuracy
            if report.episodes_used == 0:
                reliability = 0.3
            else:
                reliability = 0.5 * report.accuracy + 0.5 * (
                    1.0 - report.calibration_gap
                )
            direction = self._direction(goal + " " + context)
            members.append(EnsembleMember(
                skill_id=skill.id, name=skill.name,
                reliability=reliability, confidence=confidence,
                direction=direction,
            ))

        if not members:
            return EnsemblePrediction(
                goal=goal, direction="uncertain",
                confidence=min(confidence, 0.4), members=(),
                disagreement=0.0,
                rationale="No candidate skills could be forged for this goal.",
                knowledge_ids=(),
            )

        blended = self._blend(members)
        knowledge_ids = tuple(sorted({
            kid for skill in skills for kid in skill.knowledge_ids
        }))
        rationale = self._rationale(members, blended)
        return EnsemblePrediction(
            goal=goal, direction=blended["direction"],
            confidence=blended["confidence"], members=tuple(members),
            disagreement=blended["disagreement"], rationale=rationale,
            knowledge_ids=knowledge_ids,
        )

    # -- Candidate skills -------------------------------------------------

    def _candidate_skills(self, goal: str) -> list[Skill]:
        """Forge a small, diverse set of skills for a goal."""
        variants = (
            goal,
            f"classify and predict the market for {goal}",
            f"validate and risk-adjust the forecast for {goal}",
        )
        skills: list[Skill] = []
        seen: set[str] = set()
        for variant in variants:
            skill = self.core.forge_skill(variant)
            if skill.id not in seen:
                seen.add(skill.id)
                skills.append(skill)
        return skills

    # -- Blending ---------------------------------------------------------

    def _blend(self, members: list[EnsembleMember]) -> dict:
        total_weight = sum(m.reliability for m in members) or 1.0
        votes = {"bullish": 0.0, "bearish": 0.0, "uncertain": 0.0}
        weighted_conf = 0.0
        for m in members:
            weight = m.reliability
            votes[m.direction] += weight * m.confidence
            weighted_conf += weight * m.confidence
        direction = max(votes, key=lambda d: (votes[d], d))

        mean_conf = weighted_conf / total_weight
        # Disagreement: spread of member confidences, normalized to [0, 1].
        confs = [m.confidence for m in members]
        spread = max(confs) - min(confs)
        disagreement = min(1.0, spread)

        # Meta-confidence: reliability-weighted confidence, discounted by
        # disagreement, and never certain.
        confidence = mean_conf * (1.0 - 0.5 * disagreement)
        confidence = max(0.05, min(0.95, confidence))
        if direction == "uncertain":
            confidence = min(confidence, 0.4)
        return {"direction": direction, "confidence": confidence,
                "disagreement": disagreement}

    def _direction(self, text: str) -> str:
        t = text.lower()
        bullish = sum(1 for w in self.BULLISH_WORDS if w in t)
        bearish = sum(1 for w in self.BEARISH_WORDS if w in t)
        if bullish > bearish:
            return "bullish"
        if bearish > bullish:
            return "bearish"
        return "uncertain"

    def _rationale(self, members: list[EnsembleMember],
                   blended: dict) -> str:
        ranked = sorted(members, key=lambda m: m.reliability, reverse=True)
        top = ranked[0]
        parts = [
            f"Consensus of {len(members)} skills, led by '{top.name}' "
            f"(reliability {top.reliability:.2f}).",
        ]
        if blended["disagreement"] > 0.4:
            parts.append(
                "Members disagree substantially, so confidence is discounted."
            )
        else:
            parts.append("Members broadly agree.")
        return " ".join(parts)

    # -- Consensus meta-skill -------------------------------------------

    def build_consensus_skill(self, goal: str,
                              members: Sequence[EnsembleMember]) -> Skill:
        """Build a single meta-skill that represents the ensemble.

        The consensus skill is the union of the members' steps, with a blended
        confidence. It is the "better than skills" object: one skill that
        carries the combined procedure and provenance of the ensemble.
        """
        if not members:
            raise ValueError("cannot build a consensus skill from no members")
        steps: list[SkillStep] = []
        seen_steps: set[str] = set()
        knowledge: set[str] = set()
        guardrails: set[str] = set()
        acceptance: set[str] = set()
        for skill in self._skills_for_members(goal, members):
            for step in skill.steps:
                if step.id not in seen_steps:
                    seen_steps.add(step.id)
                    steps.append(step)
            guardrails.update(skill.guardrails)
            acceptance.update(skill.acceptance_criteria)
            knowledge.update(skill.knowledge_ids)

        confidence = min(
            0.9,
            sum(m.reliability * m.confidence for m in members)
            / max(1.0, sum(m.reliability for m in members)),
        )
        return Skill(
            id=self._meta_id(goal), name=f"Consensus: {goal}",
            description="A consensus meta-skill assembled from an ensemble "
                        "of forged skills.",
            when_to_use=goal, steps=tuple(steps),
            outputs=("a consensus, reliability-weighted prediction",),
            guardrails=tuple(sorted(guardrails)),
            acceptance_criteria=tuple(sorted(acceptance)),
            knowledge_ids=tuple(sorted(knowledge)),
            tags=("consensus", "ensemble"),
            confidence=round(confidence, 3),
        )

    def _skills_for_members(self, goal: str,
                            members: Sequence[EnsembleMember]) -> list[Skill]:
        by_id = {s.id: s for s in self.core.registry.all()}
        return [by_id[m.skill_id] for m in members if m.skill_id in by_id]

    def _meta_id(self, goal: str) -> str:
        normalized = re.sub(r"[^a-z0-9]+", "-", goal.lower()).strip("-")
        digest = zlib.crc32(f"consensus:{normalized}".encode("utf-8")) & 0xFFFF
        return f"skill.consensus.{digest:04x}"


if __name__ == "__main__":
    from market_intelligence.knowledge import build_full_prediction_knowledge

    kb = build_full_prediction_knowledge()
    core = CapriIntelligenceCore(kb)
    ensemble = SkillEnsemble(core)

    pred = ensemble.predict(
        "predict stock movement from earnings news",
        context="company beats earnings and raises guidance",
        confidence=0.7,
    )
    print(f"Consensus: {pred.direction} @ {pred.confidence:.2f}")
    print(f"  members: {len(pred.members)} | disagreement {pred.disagreement:.2f}")
    print(f"  rationale: {pred.rationale}")

    meta = ensemble.build_consensus_skill(
        "predict stock movement from earnings news", pred.members)
    print(f"\nConsensus skill {meta.id}: {meta.name}")
    print(f"  steps={len(meta.steps)} confidence={meta.confidence}")
