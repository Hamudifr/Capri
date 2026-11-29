"""Capri agent council: deliberate across roles to beat a single agent.

A single agent reasoning alone carries its own blind spots: it leans one way,
misses its own weak claims, and can overstate. This module invents the
**Agent Council** — several agent *roles* reason on the same goal from
different angles, **cross-criticize** each other's claims, and a **judge**
synthesizes a final verdict whose confidence reflects how well the claims
survived review.

The roles are deliberately complementary:

- the **analyst** forecasts the direction;
- the **skeptic** challenges it and asks what could be wrong;
- the **risk** role bounds the confidence.

Each role reasons through the same Capri agent (forging its own skill), then
every role's claim is verified against the knowledge it cited. The judge
weights each role's vote by how well its claim held up, blends the direction,
and discounts confidence by disagreement and by how many claims were
criticized. This is the "better than one agent" layer: adversarial review
makes a single biased answer harder to slip through.

Only the Python standard library is used. Research/teaching layer under
``research/``; not a production runtime path and not advice.
"""

from __future__ import annotations

from dataclasses import dataclass

from capri_intelligence.claims import (
    Claim,
    ClaimVerifier,
    claim_id_for,
    subject_tags_for,
)
from capri_intelligence.core import CapriIntelligenceCore
from capri_intelligence.reasoning import AgentAnswer


# Complementary deliberation roles: (role, framing suffix).
ROLES = (
    ("analyst", "forecast the direction and confidence"),
    ("skeptic", "challenge the direction and find what could be wrong"),
    ("risk", "risk-adjust and bound the confidence"),
)


@dataclass(frozen=True)
class CouncilMember:
    """One role's contribution to the deliberation."""

    role: str
    direction: str
    confidence: float
    claim_status: str
    claim_score: float
    knowledge_ids: tuple[str, ...]

    def to_dict(self) -> dict:
        return {
            "role": self.role,
            "direction": self.direction,
            "confidence": round(self.confidence, 3),
            "claim_status": self.claim_status,
            "claim_score": round(self.claim_score, 3),
            "knowledge_ids": list(self.knowledge_ids),
        }


@dataclass
class CouncilVerdict:
    """The judge's synthesized conclusion from the deliberation."""

    goal: str
    direction: str
    confidence: float
    members: tuple[CouncilMember, ...]
    criticisms: tuple[str, ...]
    disagreement: float
    rationale: str
    answer: str

    def to_dict(self) -> dict:
        return {
            "schema": "capri-council-verdict/v1",
            "goal": self.goal,
            "direction": self.direction,
            "confidence": round(self.confidence, 3),
            "disagreement": round(self.disagreement, 3),
            "rationale": self.rationale,
            "answer": self.answer,
            "members": [m.to_dict() for m in self.members],
            "criticisms": list(self.criticisms),
        }

    def to_answer(self) -> AgentAnswer:
        """Project the verdict as a single AgentAnswer."""
        return AgentAnswer(
            goal=self.goal, answer=self.answer, direction=self.direction,
            confidence=self.confidence, skill_id="council",
            knowledge_ids=tuple(sorted({
                kid for m in self.members for kid in m.knowledge_ids
            })),
            caveats=(
                "Synthesized by an agent council after cross-critical review; "
                "confidence reflects review outcomes.",
            ),
            invalidation=(
                "A majority of roles flipping direction, or a contradicting "
                "primary source, invalidates this verdict.",
            ),
            episode_id="",
        )


class AgentCouncil:
    """Deliberate across roles, cross-criticize, and judge a verdict.

    Wraps the core's agent. ``deliberate()`` runs each role, verifies every
    role's claim against the knowledge it cited, and synthesizes a verdict
    weighted by how well each claim survived review. The judge only ever
    lowers confidence from the members' agreement — it cannot inflate it.
    """

    def __init__(self, core: CapriIntelligenceCore) -> None:
        self.core = core
        self.agent = core.agent
        self.verifier = ClaimVerifier(core.knowledge)
        # Every role is a named contributor, so each member's contribution is
        # attributable — the council's members are exactly the "multiple LLMs"
        # whose work must never be confused with one another.
        self._recorders = {
            role: core.actor(f"capri-{role}") for role, _ in ROLES
        }
        self._judge_rec = core.actor("capri-judge")

    def deliberate(self, goal: str, *, context: str = "",
                   confidence: float = 0.6) -> CouncilVerdict:
        """Run the council and return the judge's synthesized verdict."""
        members: list[CouncilMember] = []
        criticisms: list[str] = []
        answers: list[AgentAnswer] = []

        for role, framing in ROLES:
            answer = self.agent.reason(
                f"{role}: {goal} — {framing}",
                context=context, confidence=confidence,
                actor=f"capri-{role}")
            answers.append(answer)
            claim = self._claim_for(answer, role)
            report = self.verifier.verify(claim)
            self._recorders[role].record(
                "deliberate", goal,
                f"capri-{role} reasoned: {answer.direction} @ "
                f"{answer.confidence:.2f} (claim {report.status})",
                direction=answer.direction,
                claim_status=report.status)
            if report.status != "verified":
                note = (
                    f"{role}'s claim flagged {report.status}: "
                    f"{'; '.join(report.problems) or 'weak support'}."
                )
                criticisms.append(note)
            members.append(CouncilMember(
                role=role, direction=answer.direction,
                confidence=answer.confidence,
                claim_status=report.status, claim_score=report.score,
                knowledge_ids=answer.knowledge_ids,
            ))

        blended = self._judge(members, criticisms)
        answer_text = self._compose(goal, context, blended, members)
        self._judge_rec.record(
            "judge", goal,
            f"capri-judge synthesized verdict: {blended['direction']} @ "
            f"{blended['confidence']:.2f}")
        return CouncilVerdict(
            goal=goal, direction=blended["direction"],
            confidence=blended["confidence"], members=tuple(members),
            criticisms=tuple(criticisms),
            disagreement=blended["disagreement"],
            rationale=blended["rationale"], answer=answer_text,
        )

    # -- Judging ----------------------------------------------------------

    def _judge(self, members: list[CouncilMember],
               criticisms: list[str]) -> dict:
        # Weight each role's vote by how well its claim survived review:
        # verified claims count fully; weaker claims count less.
        weights: dict[str, float] = {}
        for m in members:
            if m.claim_status == "verified":
                weights[m.direction] = weights.get(m.direction, 0.0) + 1.0
            else:
                weights[m.direction] = (
                    weights.get(m.direction, 0.0) + 0.5 * m.claim_score
                )
        direction = max(weights, key=lambda d: (weights[d], d))

        # Disagreement: spread of role directions.
        directions = {m.direction for m in members}
        disagreement = min(1.0, len(directions) / len(members))

        # Confidence: weighted mean of member confidence, discounted by
        # disagreement and by the share of criticized claims.
        mean_conf = (sum(m.confidence for m in members) / len(members)
                     if members else 0.0)
        criticized = len(criticisms) / len(members) if members else 0.0
        conf = mean_conf * (1.0 - 0.5 * disagreement) \
            * (1.0 - 0.3 * criticized)
        conf = max(0.05, min(0.95, conf))
        if direction == "uncertain":
            conf = min(conf, 0.4)

        rationale = (
            f"Council of {len(members)} roles; {len(criticisms)} claim(s) "
            f"criticized. Winning direction '{direction}' weighted by claim "
            "survival; confidence discounted by disagreement and criticism."
        )
        return {"direction": direction, "confidence": conf,
                "disagreement": disagreement, "rationale": rationale}

    def _compose(self, goal, context, blended, members) -> str:
        roles = ", ".join(f"{m.role}({m.claim_status})" for m in members)
        parts = [f"Council verdict on: {goal}."]
        if context:
            parts.append(f"Context: {context}.")
        parts.append(
            f"Members: {roles}. Directional lean: {blended['direction']}, "
            f"confidence {blended['confidence']:.2f} (discounted by "
            f"disagreement and review)."
        )
        if blended["disagreement"] > 0.5:
            parts.append("The roles disagreed substantially, so confidence "
                         "is held low.")
        return " ".join(parts)

    # -- helpers ----------------------------------------------------------

    def _claim_for(self, answer: AgentAnswer, role: str) -> Claim:
        statement = f"{answer.direction} on {answer.goal}"
        return Claim(
            id=claim_id_for(answer.goal, statement),
            statement=statement, confidence=answer.confidence,
            evidence_ids=answer.knowledge_ids, source=f"council.{role}",
            tags=subject_tags_for(answer.goal),
        )


if __name__ == "__main__":
    from market_intelligence.knowledge import build_full_prediction_knowledge

    kb = build_full_prediction_knowledge()
    core = CapriIntelligenceCore(kb)
    council = AgentCouncil(core)

    verdict = council.deliberate(
        "predict stock movement from earnings news",
        context="company beats earnings and raises guidance",
        confidence=0.7)
    print(f"Council verdict: {verdict.direction} @ {verdict.confidence:.2f}")
    print(f"  disagreement: {verdict.disagreement:.2f}")
    print(f"  rationale: {verdict.rationale}")
    print(f"  members: {[(m.role, m.direction, m.claim_status) for m in verdict.members]}")
    print(f"  criticisms: {verdict.criticisms}")
