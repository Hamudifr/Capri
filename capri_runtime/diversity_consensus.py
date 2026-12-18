"""Diversity-of-thought consensus verification for the proof stack.

Self-consistency (:mod:`capri_runtime.self_consistency`) samples a *single*
verifier N times and takes a majority. That helps when the verifier is
stochastic, but it cannot tell you whether a verdict is robust across
*perspectives*: three passes of one numeric checker all agreeing is the same
single perspective repeated, not three independent viewpoints. Research on
multi-agent debate and "diversity of thought" shows that **heterogeneous**
verifiers (different roles, methods, or blind spots) are strictly more robust
than homogeneous ones, because disagreement or agreement across independent
perspectives carries information a single perspective cannot.

This module implements a **diversity-of-thought consensus**: a
:class:`DiversityConsensusVerifier` takes a tuple of *distinct* verifiers,
runs each once, and aggregates their verdicts with a diversity-aware
confidence. Soundness properties, enforced here:

* **Majority decides status**: the consensus status is the strict majority of
  the verifiers' statuses. VERIFIED only when a majority of *distinct*
  verifiers verified; a minority that verified downgrades to PARTIAL.
* **Diversity-aware confidence**: a claim verified by a single verifier
  (narrow support) is capped at a low confidence ceiling regardless of how
  confident that one verifier is; a claim verified by two or more distinct
  verifiers (broad support) can reach the claim's full confidence. This makes
  the breadth of independent agreement a measurable robustness signal.
* **Never inflate**: confidence is always capped at the claim's own
  confidence and never exceeds what the majority supported.
* **Ties downgrade**: an even split yields PARTIAL.

Composes with self-consistency: any verifier in the ensemble may itself be a
``SelfConsistencyVerifier``, combining both techniques.

Deterministic given the underlying verifiers; stdlib-only.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass

from .proof import (
    PARTIAL,
    PROOF_STATUSES,
    REFUTED,
    VERIFIED,
    ProofClaim,
    ProofReport,
    ProofVerifier,
    _report,
)


class DiversityConsensusError(ValueError):
    """Raised for invalid diversity-consensus inputs."""


# Confidence ceiling when only a single distinct verifier supports a
# verified verdict (narrow support). Broad support (two or more distinct
# verifiers agreeing) is not capped below the claim's own confidence.
_NARROW_SUPPORT_CEILING = 0.5


@dataclass(frozen=True, slots=True)
class DiversityConsensusDetail:
    """The per-verifier breakdown behind a diversity-consensus verdict."""

    verifier_count: int
    status_counts: tuple[tuple[str, int], ...]
    distinct_verifiers_verified: int
    majority_status: str
    consensus_confidence: float

    def __post_init__(self) -> None:
        if isinstance(self.verifier_count, bool) or not isinstance(self.verifier_count, int) or self.verifier_count < 1:
            raise DiversityConsensusError("verifier_count must be a positive integer")
        if type(self.status_counts) is not tuple:
            raise DiversityConsensusError("status_counts must be a tuple")
        for status, count in self.status_counts:
            if status not in PROOF_STATUSES:
                raise DiversityConsensusError(f"unsupported status in breakdown: {status}")
            if isinstance(count, bool) or not isinstance(count, int) or count < 0:
                raise DiversityConsensusError("status counts must be non-negative integers")
        if isinstance(self.distinct_verifiers_verified, bool) or not isinstance(self.distinct_verifiers_verified, int) or self.distinct_verifiers_verified < 0:
            raise DiversityConsensusError("distinct_verifiers_verified must be a non-negative integer")
        if self.majority_status not in PROOF_STATUSES:
            raise DiversityConsensusError("majority_status must be a valid proof status")
        if isinstance(self.consensus_confidence, bool) or not isinstance(self.consensus_confidence, (int, float)) or not 0.0 <= float(self.consensus_confidence) <= 1.0:
            raise DiversityConsensusError("consensus_confidence must be between zero and one")

    @property
    def status_counts_dict(self) -> dict[str, int]:
        return dict(self.status_counts)


def _call_verifier(verifier, claim: ProofClaim, ctx: dict, index: int) -> ProofReport:
    verify = getattr(verifier, "verify", None)
    if callable(verify):
        report = verify(claim, ctx)
    elif callable(verifier):
        report = verifier(claim, ctx)
    else:
        raise DiversityConsensusError("each verifier must be callable or expose verify(claim, ctx)")
    if not isinstance(report, ProofReport):
        raise DiversityConsensusError("each verifier must return a ProofReport")
    return report


def _distinct_name(verifier, index: int) -> str:
    name = getattr(verifier, "name", None)
    return str(name) if name else f"verifier-{index}"


class DiversityConsensusVerifier:
    """Aggregate distinct verifiers with a diversity-aware confidence.

    Drop-in for the :class:`capri_runtime.proof.ProofVerifier` protocol: it
    exposes ``name`` and ``verify(claim, ctx) -> ProofReport``. Each verifier
    in the ensemble is invoked once; the consensus status is the majority,
    and the confidence rewards breadth of independent support.
    """

    def __init__(self, verifiers) -> None:
        verifiers = tuple(verifiers)
        if not verifiers:
            raise DiversityConsensusError("verifiers must be a non-empty tuple")
        if any(
            not (callable(v) or hasattr(v, "verify")) for v in verifiers
        ):
            raise DiversityConsensusError("each verifier must be callable or expose verify(claim, ctx)")
        self._verifiers = verifiers
        self.name = "diversity-consensus"

    def _run(self, claim: ProofClaim, ctx: dict) -> tuple[ProofReport, ...]:
        return tuple(
            _call_verifier(v, claim, ctx, i) for i, v in enumerate(self._verifiers)
        )

    def _aggregate(
        self, claim: ProofClaim, reports: tuple[ProofReport, ...]
    ) -> tuple[str, float, int]:
        counts = Counter(r.status for r in reports)
        top_status, top_count = counts.most_common(1)[0]
        n = len(reports)
        # Strict majority of distinct verifiers for VERIFIED or REFUTED.
        if top_count > n / 2 and top_status in (VERIFIED, REFUTED):
            consensus_status = top_status
        else:
            consensus_status = PARTIAL
        # Distinct verifiers that contributed a verified verdict.
        distinct_verified = len({
            _distinct_name(v, i)
            for i, (v, r) in enumerate(zip(self._verifiers, reports))
            if r.status == VERIFIED
        })
        verified_scores = [r.score for r in reports if r.status == VERIFIED]
        if consensus_status == VERIFIED and verified_scores:
            mean_score = sum(verified_scores) / len(verified_scores)
            if distinct_verified >= 2:
                # Broad support: multiple independent perspectives agree.
                ceiling = claim.confidence
            else:
                # Narrow support: a single perspective, however confident.
                ceiling = min(claim.confidence, _NARROW_SUPPORT_CEILING)
            consensus_confidence = min(ceiling, round(mean_score, 3))
        elif consensus_status == REFUTED:
            consensus_confidence = 0.0
        else:
            consensus_confidence = (
                min(claim.confidence, round(sum(verified_scores) / len(verified_scores), 3))
                if verified_scores else 0.0
            )
        return consensus_status, consensus_confidence, distinct_verified

    def verify(self, claim: ProofClaim, ctx: dict) -> ProofReport:
        """Return the consensus report over the ensemble of distinct verifiers."""
        reports = self._run(claim, ctx)
        consensus_status, consensus_confidence, _ = self._aggregate(claim, reports)
        return _report(
            claim, self.name, consensus_status, consensus_confidence,
            evidence_used=claim.evidence,
        )

    def verify_detailed(self, claim: ProofClaim, ctx: dict) -> tuple[ProofReport, DiversityConsensusDetail]:
        """Return the consensus report plus the per-verifier breakdown."""
        reports = self._run(claim, ctx)
        consensus_status, consensus_confidence, distinct_verified = self._aggregate(claim, reports)
        counts = Counter(r.status for r in reports)
        detail = DiversityConsensusDetail(
            verifier_count=len(self._verifiers),
            status_counts=tuple(sorted(counts.items())),
            distinct_verifiers_verified=distinct_verified,
            majority_status=consensus_status,
            consensus_confidence=consensus_confidence,
        )
        report = _report(
            claim, self.name, consensus_status, consensus_confidence,
            evidence_used=claim.evidence,
        )
        return report, detail


__all__ = [
    "DiversityConsensusError",
    "DiversityConsensusDetail",
    "DiversityConsensusVerifier",
]
