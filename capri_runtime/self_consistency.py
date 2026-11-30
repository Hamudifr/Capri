"""Self-consistency verification for the proof stack.

The proof stack (:mod:`capri_runtime.proof`) trusts a *single* verification
pass per claim. That is the classic one-shot weakness: one unlucky or
unreliable path can let an unsound claim through (or refute a sound one),
because a single sample carries no signal about how robust the verdict is.

This module applies the **self-consistency** technique (Wang et al., 2022 —
generate multiple independent reasoning/verification paths and take a majority
vote) to the proof primitives. A :class:`SelfConsistencyVerifier` wraps any
verifier (a ``ProofVerifier`` protocol object or a plain callable) and runs
``samples`` independent passes, then derives a consensus verdict from the
majority. Soundness properties, enforced here:

* **Majority decides**: the consensus status is the majority of the sample
  statuses. A claim is only marked VERIFIED when a majority of independent
  passes verified it; a minority that verified is downgraded to PARTIAL.
* **Never inflate**: the consensus suggested confidence is the mean score of
  the *verified* samples, capped at the claim's own confidence — it never
  exceeds what the majority actually supported.
* **Ties downgrade**: an even split (no strict majority) yields PARTIAL, not
  a coin-flip toward VERIFIED.

Deterministic given the underlying verifier; stdlib-only.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass

from .proof import (
    PARTIAL,
    PROOF_STATUSES,
    REFUTED,
    UNVERIFIABLE,
    VERIFIED,
    ProofClaim,
    ProofReport,
    ProofVerifier,
    _report,
)


class SelfConsistencyError(ValueError):
    """Raised for invalid self-consistency inputs."""


@dataclass(frozen=True, slots=True)
class SelfConsistencyDetail:
    """The per-sample breakdown behind a self-consistency consensus."""

    samples: int
    status_counts: tuple[tuple[str, int], ...]
    majority_status: str
    verified_sample_scores: tuple[float, ...]
    consensus_confidence: float

    def __post_init__(self) -> None:
        if isinstance(self.samples, bool) or not isinstance(self.samples, int) or self.samples < 1:
            raise SelfConsistencyError("samples must be a positive integer")
        if type(self.status_counts) is not tuple:
            raise SelfConsistencyError("status_counts must be a tuple")
        for status, count in self.status_counts:
            if status not in PROOF_STATUSES:
                raise SelfConsistencyError(f"unsupported status in breakdown: {status}")
            if isinstance(count, bool) or not isinstance(count, int) or count < 0:
                raise SelfConsistencyError("status counts must be non-negative integers")
        if self.majority_status not in PROOF_STATUSES:
            raise SelfConsistencyError("majority_status must be a valid proof status")
        if isinstance(self.consensus_confidence, bool) or not isinstance(self.consensus_confidence, (int, float)) or not 0.0 <= float(self.consensus_confidence) <= 1.0:
            raise SelfConsistencyError("consensus_confidence must be between zero and one")

    @property
    def verified_share(self) -> float:
        """Fraction of samples that verified (0.0-1.0)."""
        total = self.samples
        verified = self.status_counts_dict.get(VERIFIED, 0)
        return verified / total if total else 0.0

    @property
    def status_counts_dict(self) -> dict[str, int]:
        return dict(self.status_counts)


def _consensus(
    claim: ProofClaim,
    sample_reports: tuple[ProofReport, ...],
    sample_count: int,
) -> tuple[str, float]:
    """Derive the consensus status and confidence from the sample reports.

    Majority wins; ties and minority-verified outcomes downgrade to PARTIAL.
    Confidence is the mean of the *verified* sample scores, capped at the
    claim's own confidence.
    """
    counts = Counter(r.status for r in sample_reports)
    # Strict majority required for VERIFIED or REFUTED; otherwise PARTIAL.
    top_status, top_count = counts.most_common(1)[0]
    if top_count > sample_count / 2 and top_status in (VERIFIED, REFUTED):
        consensus_status = top_status
    else:
        consensus_status = PARTIAL
    verified_scores = [r.score for r in sample_reports if r.status == VERIFIED]
    if consensus_status == VERIFIED and verified_scores:
        consensus_confidence = min(claim.confidence, round(sum(verified_scores) / len(verified_scores), 3))
    elif consensus_status == REFUTED:
        # A refuted consensus carries no real support.
        consensus_confidence = 0.0
    else:
        consensus_confidence = min(claim.confidence, round(sum(verified_scores) / len(verified_scores), 3)) if verified_scores else 0.0
    return consensus_status, consensus_confidence


class SelfConsistencyVerifier:
    """Run multiple independent verification passes and take a majority vote.

    Drop-in for the :class:`capri_runtime.proof.ProofVerifier` protocol: it
    exposes ``name`` and ``verify(claim, ctx) -> ProofReport``. The underlying
    verifier may be a ``ProofVerifier`` (has ``.verify``) or any callable
    ``(claim, ctx) -> ProofReport``; each pass is invoked independently so a
    stochastic verifier contributes independent samples.
    """

    def __init__(self, verifier, *, samples: int = 3) -> None:
        if isinstance(samples, bool) or not isinstance(samples, int) or not 1 <= samples <= 64:
            raise SelfConsistencyError("samples must be an integer from 1 through 64")
        self._verifier = verifier
        self._samples = samples
        inner = getattr(verifier, "name", "verifier")
        self.name = f"self-consistency:{inner}"

    def _call_once(self, claim: ProofClaim, ctx: dict, index: int) -> ProofReport:
        verify = getattr(self._verifier, "verify", None)
        if callable(verify):
            report = verify(claim, ctx)
        elif callable(self._verifier):
            report = self._verifier(claim, ctx)
        else:
            raise SelfConsistencyError("verifier must be callable or expose verify(claim, ctx)")
        if not isinstance(report, ProofReport):
            raise SelfConsistencyError("verifier must return a ProofReport")
        return report

    def verify(self, claim: ProofClaim, ctx: dict) -> ProofReport:
        """Return the consensus report over ``samples`` independent passes."""
        reports = tuple(self._call_once(claim, ctx, i) for i in range(self._samples))
        consensus_status, consensus_confidence = _consensus(claim, reports, self._samples)
        return _report(
            claim, self.name, consensus_status, consensus_confidence,
            evidence_used=claim.evidence,
        )

    def verify_detailed(self, claim: ProofClaim, ctx: dict) -> tuple[ProofReport, SelfConsistencyDetail]:
        """Return the consensus report plus the per-sample breakdown."""
        reports = tuple(self._call_once(claim, ctx, i) for i in range(self._samples))
        consensus_status, consensus_confidence = _consensus(claim, reports, self._samples)
        counts = Counter(r.status for r in reports)
        breakdown = SelfConsistencyDetail(
            samples=self._samples,
            status_counts=tuple(sorted(counts.items())),
            majority_status=consensus_status,
            verified_sample_scores=tuple(r.score for r in reports if r.status == VERIFIED),
            consensus_confidence=consensus_confidence,
        )
        report = _report(
            claim, self.name, consensus_status, consensus_confidence,
            evidence_used=claim.evidence,
        )
        return report, breakdown


__all__ = [
    "SelfConsistencyError",
    "SelfConsistencyDetail",
    "SelfConsistencyVerifier",
]
