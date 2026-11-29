"""Capri claim verification: a system that counters overclaiming.

The sharpest failure mode of a reasoning system is to assert something it
cannot actually back up — a claim stated confidently with no supporting
evidence, or with evidence that does not really say it. This module invents
the **Claim Verifier**: it takes a ``Claim`` (a statement plus the knowledge
entries cited as its support) and checks, against the actual knowledge base,
whether the evidence genuinely supports the claim.

Verification is deliberately strict and transparent:

- A claim with **no cited evidence** is ``UNSUPPORTED`` — the single most
  direct counter to hallucination: you cannot make a claim that cites nothing.
- A claim whose cited evidence does not overlap the claim's content is
  ``UNSUPPORTED`` (the evidence does not actually say the claim).
- A claim that is partly supported but overstates its certainty is
  ``OVERCONFIDENT``, and the verifier returns a *lower* suggested confidence.
- A claim fully grounded and appropriately calibrated is ``VERIFIED``.

The verifier never raises a claim's confidence — like the agent's
self-critique, it only ever pulls claims back toward what their evidence
actually supports. This is the "counter it" layer; the self-corrector built
on top turns every rejection into a lesson, which is the "improve over it"
part.

Only the Python standard library is used. Research/teaching layer under
``research/``; not a production runtime path and not advice.
"""

from __future__ import annotations

import re
import zlib
from dataclasses import dataclass


# Claim statuses, ordered from most to least trustworthy.
VERIFIED = "verified"
PARTIAL = "partial"
OVERCONFIDENT = "overconfident"
UNSUPPORTED = "unsupported"


@dataclass(frozen=True)
class Claim:
    """A statement asserted by the system, with the evidence cited for it."""

    id: str
    statement: str
    confidence: float
    evidence_ids: tuple[str, ...]
    source: str = "agent"
    # Subject tags describing what the claim is *about*, derived from the
    # goal/query independently of the evidence. Used to check that the
    # cited evidence actually covers the claim's subject.
    tags: tuple[str, ...] = ()

    def to_dict(self) -> dict:
        return {
            "schema": "capri-claim/v1",
            "id": self.id,
            "statement": self.statement,
            "confidence": round(self.confidence, 3),
            "evidence_ids": list(self.evidence_ids),
            "source": self.source,
            "tags": list(self.tags),
        }


@dataclass
class VerificationReport:
    """The verifier's judgment on a claim."""

    claim_id: str
    statement: str
    status: str
    score: float
    support_ratio: float
    problems: tuple[str, ...]
    evidence_used: tuple[str, ...]
    suggested_confidence: float

    @property
    def passed(self) -> bool:
        return self.status == VERIFIED

    def to_dict(self) -> dict:
        return {
            "schema": "capri-verification/v1",
            "claim_id": self.claim_id,
            "statement": self.statement,
            "status": self.status,
            "score": round(self.score, 3),
            "support_ratio": round(self.support_ratio, 3),
            "problems": list(self.problems),
            "evidence_used": list(self.evidence_used),
            "suggested_confidence": round(self.suggested_confidence, 3),
        }


class ClaimVerifier:
    """Verify claims against the knowledge base they cite.

    The verifier checks that each cited evidence id exists and that its
    content actually relates to the claim. It computes a support ratio (how
    much of the cited evidence supports the claim), a score, and a status,
    and always returns a suggested confidence that is at most the claim's own
    — verification only constrains, never inflates.
    """

    # Minimum token overlap for one evidence entry to count as supporting.
    SUPPORT_THRESHOLD = 0.3

    def __init__(self, knowledge) -> None:
        # ``knowledge`` is a KnowledgeBase (or anything with .get(id)).
        self.knowledge = knowledge

    def verify(self, claim: Claim) -> VerificationReport:
        """Verify a claim against its cited evidence."""
        problems: list[str] = []
        used: list[str] = []
        supporting = 0

        if not claim.evidence_ids:
            problems.append("claim cites no evidence")
        else:
            for eid in claim.evidence_ids:
                entry = self.knowledge.get(eid)
                if entry is None:
                    problems.append(f"cited evidence not found: {eid}")
                    continue
                used.append(eid)
                if self._relevant(claim, entry):
                    supporting += 1

        cited = len(claim.evidence_ids) or 1
        support_ratio = supporting / cited

        if not claim.evidence_ids or supporting == 0:
            status = UNSUPPORTED
            score = 0.0
        elif support_ratio >= 0.8 and claim.confidence <= support_ratio + 0.2:
            status = VERIFIED
            # Small penalty for any slack between confidence and support.
            score = support_ratio * (1.0 - max(0.0, claim.confidence
                                               - support_ratio))
        else:
            # Partial support, or overclaiming on thin support.
            over = claim.confidence - support_ratio
            if over > 0.2 and support_ratio < 1.0:
                status = OVERCONFIDENT
                problems.append(
                    f"confidence {claim.confidence:.2f} exceeds support "
                    f"{support_ratio:.2f}")
            else:
                status = PARTIAL
            score = support_ratio * (1.0 - min(1.0, max(0.0, over)))

        if support_ratio < 1.0 and status == VERIFIED:
            status = PARTIAL
            problems.append("not all cited evidence supports the claim")

        # Suggested confidence: capped at the support ratio, never raised.
        suggested = min(claim.confidence, round(support_ratio, 3))
        if status == UNSUPPORTED:
            suggested = min(suggested, 0.1)

        if status == UNSUPPORTED and not problems:
            problems.append("claim is not supported by its evidence")

        return VerificationReport(
            claim_id=claim.id, statement=claim.statement, status=status,
            score=round(score, 3), support_ratio=round(support_ratio, 3),
            problems=tuple(problems), evidence_used=tuple(used),
            suggested_confidence=suggested,
        )

    def _relevant(self, claim: Claim, entry) -> bool:
        """Is this evidence entry relevant to the claim's subject?

        Relevance is checked against the structured signals first (shared
        tags, shared topic) and falls back to statement token overlap, so a
        claim is supported when the evidence actually covers the same subject
        rather than merely sharing some loose wording.
        """
        if claim.tags:
            tag_set = set(claim.tags)
            if tag_set & set(entry.tags):
                return True
            if entry.topic and entry.topic.lower() in tag_set:
                return True
        return self._overlap(claim.statement, entry.statement)

    def _overlap(self, a: str, b: str) -> bool:
        ta = set(re.findall(r"[a-z0-9]+", a.lower()))
        tb = set(re.findall(r"[a-z0-9]+", b.lower()))
        if not ta or not tb:
            return False
        return len(ta & tb) / len(ta) >= self.SUPPORT_THRESHOLD


_STOPWORDS = frozenset(
    "the a an and or of to from in on for with at by as is are was were be "
    "been being this that these those it its".split())


def subject_tags_for(text: str, *, limit: int = 6) -> tuple[str, ...]:
    """Extract the subject tags of a goal/query: its content words.

    Content words (len > 3, not stopwords) describe what the claim is about,
    independently of which evidence happens to be cited — which is what makes
    them usable to check that cited evidence covers the claim's subject.
    """
    words = [w for w in re.findall(r"[a-z0-9]+", text.lower())
             if len(w) > 3 and w not in _STOPWORDS]
    # Dedupe while preserving order, cap to limit.
    seen: list[str] = []
    for w in words:
        if w not in seen:
            seen.append(w)
        if len(seen) >= limit:
            break
    return tuple(seen)


def claim_id_for(goal: str, statement: str) -> str:
    """Deterministic claim id (stable across runs, unlike hash())."""
    normalized = re.sub(r"[^a-z0-9]+", "-", f"{goal} {statement}".lower())
    digest = zlib.crc32(normalized.encode("utf-8")) & 0xFFFF
    return f"claim.{digest:04x}"


if __name__ == "__main__":
    from market_intelligence.knowledge import build_full_prediction_knowledge

    kb = build_full_prediction_knowledge()
    verifier = ClaimVerifier(kb)

    # A claim grounded in a real earnings-principle entry.
    e = kb.retrieve("earnings surprise catalyst", top_k=1)[0][0]
    grounded = Claim(
        id=claim_id_for("earnings", e.statement),
        statement=e.statement, confidence=0.7, evidence_ids=(e.id,),
        tags=subject_tags_for("earnings surprise catalyst"))
    print("Grounded claim ->", verifier.verify(grounded).status)

    # A claim that cites nothing — the classic hallucination shape.
    ungrounded = Claim(
        id=claim_id_for("x", "a guaranteed doubling in one week"),
        statement="A guaranteed doubling in one week",
        confidence=0.9, evidence_ids=())
    report = verifier.verify(ungrounded)
    print("Ungrounded claim ->", report.status, "| problems:", report.problems)

    # A claim citing evidence that does not support its subject.
    mismatched = Claim(
        id=claim_id_for("y", "stocks always rise on Tuesdays"),
        statement="Stocks always rise on Tuesdays", confidence=0.8,
        evidence_ids=(e.id,), tags=subject_tags_for("stocks always rise"))
    print("Mismatched claim ->", verifier.verify(mismatched).status)
