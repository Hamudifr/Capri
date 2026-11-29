"""Capri self-correction: counter overclaiming, then improve from it.

This module invents the **Self-Corrector** — the loop that makes the
verification layer actually do something. It wraps the agent's reasoning:

1. **Reason** to an answer.
2. **Verify** the answer's claims against their cited evidence.
3. **Correct**: if any claim is unsupported, partial, or overconfident,
   revise the answer — lower its confidence to what the evidence supports,
   and attach an explicit correction note naming what was wrong.
4. **Learn**: every correction becomes a durable lesson, promoted into
   knowledge, so the system is less likely to make the same overclaim again.

This is the "counter it, then improve over it" layer: verification is the
counter, and the correction-to-knowledge loop is the improvement. It only
ever pulls answers back toward what the evidence supports — it never inflates
confidence, so it cannot make overclaiming worse.

Only the Python standard library is used. Research/teaching layer under
``research/``; not a production runtime path and not advice.
"""

from __future__ import annotations

import re
import zlib
from dataclasses import dataclass

from capri_intelligence.claims import (
    Claim,
    ClaimVerifier,
    VerificationReport,
    claim_id_for,
    subject_tags_for,
)
from capri_intelligence.core import CapriIntelligenceCore
from capri_intelligence.knowledge_refinery import EvidenceRecord
from capri_intelligence.reasoning import AgentAnswer


@dataclass
class SelfCorrectionResult:
    """The outcome of a reason-verify-correct cycle."""

    answer: AgentAnswer
    reports: tuple[VerificationReport, ...]
    corrected: bool
    corrections: tuple[str, ...]

    def to_dict(self) -> dict:
        return {
            "schema": "capri-self-correction/v1",
            "answer": self.answer.to_dict(),
            "reports": [r.to_dict() for r in self.reports],
            "corrected": self.corrected,
            "corrections": list(self.corrections),
        }


class SelfCorrector:
    """Reason, verify claims, correct the answer, and learn from it.

    Wraps a ``CapriAgent``. ``reason_checked()`` produces a verified answer;
    when a claim fails verification the answer is revised (confidence lowered
    to the evidence's support, a correction note appended) and the correction
    is recorded. ``learn()`` distills the recorded corrections into knowledge
    so repeated mistakes become guardrails.
    """

    # Statuses that trigger a correction.
    FLAGGED = ("unsupported", "partial", "overconfident")

    def __init__(self, core: CapriIntelligenceCore) -> None:
        self.core = core
        self.agent = core.agent
        self.verifier = ClaimVerifier(core.knowledge)
        self.corrections: list[dict] = []
        self._learned: set[str] = set()

    def reason_checked(self, goal: str, *, context: str = "",
                       confidence: float = 0.6,
                       with_critique: bool = False) -> SelfCorrectionResult:
        """Reason to an answer, verify it, and correct it if needed."""
        answer = self.agent.reason(
            goal, context=context, confidence=confidence,
            with_critique=with_critique)
        answer, reports, corrections = self._correct(answer)
        return SelfCorrectionResult(
            answer=answer, reports=reports, corrected=bool(corrections),
            corrections=corrections)

    def check(self, answer: AgentAnswer) -> tuple[AgentAnswer, tuple, tuple]:
        """Verify an already-produced answer and correct it if needed.

        Returns ``(answer, reports, corrections)``. Unlike
        ``reason_checked``, this does not re-reason — it verifies the
        claims of an existing answer, so other layers (the runner, the
        council) can check an answer they produced themselves.
        """
        return self._correct(answer)

    def _correct(self, answer: AgentAnswer) -> tuple[AgentAnswer, tuple, tuple]:
        """Verify the answer's claims and correct it in place if flagged."""
        claims = self._claims_for(answer)
        reports = tuple(self.verifier.verify(c) for c in claims)

        flagged = [r for r in reports if r.status in self.FLAGGED]
        if not flagged:
            return answer, reports, ()

        # Correct: lower confidence to the weakest suggested value and note
        # exactly what was flagged.
        corrected_conf = answer.confidence
        corrections: list[str] = []
        for report in flagged:
            corrected_conf = min(corrected_conf, report.suggested_confidence)
            note = (
                f"Corrected: claim '{report.statement[:60]}' is "
                f"{report.status} ({'; '.join(report.problems) or 'weak support'}).")
            corrections.append(note)
        corrected_conf = max(0.05, min(0.95, corrected_conf))

        corrected_answer = AgentAnswer(
            goal=answer.goal, answer=answer.answer, direction=answer.direction,
            confidence=corrected_conf, skill_id=answer.skill_id,
            knowledge_ids=answer.knowledge_ids, caveats=answer.caveats
            + (f"Correction applied: {len(corrections)} claim(s) flagged "
               "and confidence reduced to match the evidence.",),
            invalidation=answer.invalidation, episode_id=answer.episode_id,
        )

        for report in flagged:
            self.corrections.append({
                "goal": answer.goal,
                "statement": report.statement,
                "status": report.status,
                "problems": list(report.problems),
                "lesson": self._lesson_for(report),
            })

        return corrected_answer, reports, tuple(corrections)

    def learn(self) -> list[str]:
        """Promote recorded corrections into durable knowledge.

        Turns what the system got wrong and corrected into knowledge entries
        (via the refinery), so recurring overclaims become guardrails rather
        than repeated mistakes. Returns the promoted entry ids.
        """
        promoted: list[str] = []
        for corr in self.corrections:
            key = corr["statement"][:40]
            if key in self._learned:
                continue
            self._learned.add(key)
            statement = (
                f"Correction learned: a '{corr['status']}' claim on "
                f"'{corr['statement'][:80]}' was corrected to match its "
                "evidence."
            )
            norm = re.sub(r"[^a-z0-9]+", "-", f"{corr['status']} {key}".lower())
            digest = zlib.crc32(norm.encode("utf-8")) & 0xFFFF
            promoted.append(self.core.refine_knowledge_from_evidence(
                EvidenceRecord(
                    id=f"correction-{corr['status']}-{digest:04x}",
                    source="self-correction",
                    timestamp=self.core._next_timestamp(),
                    content=corr["lesson"],
                    source_tier="reputable_secondary",
                    tags=("self_correction", corr["status"]),
                ),
                statement=statement,
                detail=(
                    f"Derived from a correction where the claim was "
                    f"{corr['status']}; {'; '.join(corr['problems']) or 'weak support'}."),
                topic="self_correction", kind="rule",
                entry_id=f"correction.{corr['status']}.{len(promoted)}",
            ))
        return promoted

    # -- helpers ----------------------------------------------------------

    def _claims_for(self, answer: AgentAnswer) -> list[Claim]:
        """Extract the claim(s) asserted by an answer, with cited evidence."""
        statement = self._claim_statement(answer)
        return [Claim(
            id=claim_id_for(answer.goal, statement),
            statement=statement,
            confidence=answer.confidence,
            evidence_ids=answer.knowledge_ids,
            source="agent",
            tags=subject_tags_for(answer.goal),
        )]

    def _claim_statement(self, answer: AgentAnswer) -> str:
        return f"{answer.direction} on {answer.goal}"

    def _lesson_for(self, report: VerificationReport) -> str:
        if report.status == "unsupported":
            return "Claims must cite evidence that actually supports them; "
            "unsupported claims are rejected."
        if report.status == "overconfident":
            return "Keep confidence at or below the support the evidence "
            "actually provides."
        return "Only assert what the cited evidence supports."

    def corrections_summary(self) -> dict:
        """Summarize recorded corrections for inspection."""
        by_status: dict[str, int] = {}
        for corr in self.corrections:
            by_status[corr["status"]] = by_status.get(corr["status"], 0) + 1
        return {
            "total": len(self.corrections),
            "by_status": by_status,
        }


if __name__ == "__main__":
    from market_intelligence.knowledge import build_full_prediction_knowledge

    kb = build_full_prediction_knowledge()
    core = CapriIntelligenceCore(kb)
    corrector = SelfCorrector(core)

    # A well-grounded answer should verify; a confident ungrounded one not.
    ok = corrector.reason_checked(
        "predict stock movement from earnings news",
        context="company beats earnings and raises guidance",
        confidence=0.7)
    print(f"Grounded answer: corrected={ok.corrected}")
    for r in ok.reports:
        print(f"  claim -> {r.status} (support {r.support_ratio:.2f})")

    # Force an overconfident claim by asking with very high confidence and a
    # goal with little matching knowledge.
    risky = corrector.reason_checked(
        "predict stock movement from obscure market noise",
        context="unclear", confidence=0.95)
    print(f"\nRisky answer: corrected={risky.corrected}")
    for c in risky.corrections:
        print(f"  {c}")
    print(f"  corrected confidence -> {risky.answer.confidence}")

    print(f"\nCorrections recorded: {corrector.corrections_summary()}")
    print(f"Learned into knowledge: {len(corrector.learn())} entries")
