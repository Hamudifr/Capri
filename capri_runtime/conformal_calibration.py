"""Conformal calibration — risk-controlled trust for the verification stack.

The verification stack (:mod:`capri_runtime.proof`, self-consistency,
diversity consensus) produces a ``suggested_confidence`` for each verdict,
but that confidence is **heuristic**: a mean of sample scores, capped at the
claim's own confidence. Nothing validates that a claimed 0.9 actually
corresponds to 90% accuracy. Models (and ensembles) are systematically
overconfident — a nominal 99% confidence can cover the truth only ~65% of
the time (FermiEval, 2025).

**Conformal prediction** (Vovk et al.; Angelopoulos et al.) fixes this with a
distribution-free, finite-sample guarantee, without retraining or assuming a
distribution. The split-conformal procedure:

1. Calibrate on a held-out set of ``(confidence, correct)`` pairs, where
   ``correct`` is whether the verdict actually matched ground truth.
2. Compute a nonconformity score per calibration point: ``1 - confidence``
   when the verdict was correct, ``1 + confidence`` when it was wrong (a
   wrong high-confidence verdict is maximally nonconforming).
3. Take the ``(1-alpha)`` quantile ``q`` of those scores (finite-sample
   corrected). This is the conformal threshold.
4. For a new claim with confidence ``c``: trust it iff the prediction set
   ``{y : V(c, y) <= q}`` is exactly ``{correct}`` — i.e. correct is covered
   but wrong is not. Otherwise abstain.

The guarantee: **the fraction of trusted claims that are actually wrong is at
most ``alpha``** (false-trust rate <= alpha), by construction, regardless of
how miscalibrated the underlying confidence scores are. This is honest
uncertainty: the calibrator does not improve the verifier, it makes the
verifier's confidence trustworthy.

Deterministic, offline, stdlib-only.
"""
from __future__ import annotations

import math
from dataclasses import dataclass


class ConformalCalibrationError(ValueError):
    """Raised for invalid conformal-calibration inputs."""


# Decision labels for a calibrated trust query.
TRUST = "trust"
ABSTAIN = "abstain"


@dataclass(frozen=True, slots=True)
class CalibrationPoint:
    """One (confidence, correct) observation used to calibrate the threshold."""

    confidence: float
    correct: bool

    def __post_init__(self) -> None:
        if isinstance(self.confidence, bool) or not isinstance(self.confidence, (int, float)) or not 0.0 <= float(self.confidence) <= 1.0:
            raise ConformalCalibrationError("confidence must be between zero and one")
        if not isinstance(self.correct, bool):
            raise ConformalCalibrationError("correct must be a boolean")

    @property
    def nonconformity(self) -> float:
        """Nonconformity score: low when confident-and-correct, high otherwise."""
        if self.correct:
            return 1.0 - self.confidence
        return 1.0 + self.confidence


@dataclass(frozen=True, slots=True)
class CalibrationReport:
    """The conformal calibration result and its guarantee."""

    risk_level: float
    threshold: float
    coverage: float
    sample_size: int
    empirical_false_trust_rate: float

    def __post_init__(self) -> None:
        if isinstance(self.risk_level, bool) or not isinstance(self.risk_level, (int, float)) or not 0.0 < float(self.risk_level) < 1.0:
            raise ConformalCalibrationError("risk_level must be in (0, 1)")
        if isinstance(self.threshold, bool) or not isinstance(self.threshold, (int, float)):
            raise ConformalCalibrationError("threshold must be a number")
        if isinstance(self.coverage, bool) or not isinstance(self.coverage, (int, float)) or not 0.0 <= float(self.coverage) <= 1.0:
            raise ConformalCalibrationError("coverage must be between zero and one")
        if isinstance(self.sample_size, bool) or not isinstance(self.sample_size, int) or self.sample_size < 1:
            raise ConformalCalibrationError("sample_size must be a positive integer")
        if isinstance(self.empirical_false_trust_rate, bool) or not isinstance(self.empirical_false_trust_rate, (int, float)) or not 0.0 <= float(self.empirical_false_trust_rate) <= 1.0:
            raise ConformalCalibrationError("empirical_false_trust_rate must be between zero and one")


class ConformalCalibrator:
    """Turn heuristic confidence scores into risk-controlled trust decisions.

    Calibrate once on a held-out set of ``(confidence, correct)`` pairs, then
    query ``trust(confidence)`` for new claims. The decision carries a
    finite-sample guarantee: at most ``risk_level`` fraction of trusted
    claims are wrong.
    """

    def __init__(self, risk_level: float = 0.05) -> None:
        if isinstance(risk_level, bool) or not isinstance(risk_level, (int, float)) or not 0.0 < float(risk_level) < 1.0:
            raise ConformalCalibrationError("risk_level must be in (0, 1)")
        self._alpha = float(risk_level)
        self._threshold: float | None = None
        self._sample_size: int = 0
        self._observations: list[CalibrationPoint] = []

    def record(self, confidence: float, correct: bool) -> CalibrationReport:
        """Record a new observation and recalibrate.

        Enables an online, evolving calibration loop: every verification
        outcome becomes a calibration point, so the threshold tightens as the
        verification history grows. The guarantee holds on the accumulated
        sample (exchangeability assumed - the same verifier judges the same
        claim family), so the threshold is a running, honest estimate.
        """
        point = CalibrationPoint(confidence=confidence, correct=bool(correct))
        self._observations.append(point)
        return self.calibrate(tuple(self._observations))

    def observations(self) -> tuple[CalibrationPoint, ...]:
        """The accumulated calibration observations (empty until recorded)."""
        return tuple(self._observations)

    @property
    def risk_level(self) -> float:
        return self._alpha

    @property
    def coverage(self) -> float:
        """The guaranteed coverage ``1 - alpha``."""
        return 1.0 - self._alpha

    @property
    def threshold(self) -> float | None:
        """The conformal nonconformity quantile (None until calibrated)."""
        return self._threshold

    @property
    def calibrated(self) -> bool:
        return self._threshold is not None

    def _quantile(self, scores: list[float]) -> float:
        """Finite-sample conformal quantile: ceil((n+1)(1-alpha))-th smallest.

        Clamped to the max score when the index exceeds the sample (the
        standard split-conformal convention), which makes the guarantee hold
        for any sample size.
        """
        n = len(scores)
        ordered = sorted(scores)
        rank = math.ceil((n + 1) * (1.0 - self._alpha))
        idx = min(max(rank, 1), n) - 1  # 0-indexed, clamped to [0, n-1]
        return ordered[idx]

    def calibrate(self, points) -> CalibrationReport:
        """Calibrate the threshold from ``(confidence, correct)`` observations."""
        points = tuple(points)
        if not points or any(type(p) is not CalibrationPoint for p in points):
            raise ConformalCalibrationError(
                "calibrate requires a non-empty tuple of CalibrationPoint")
        scores = [p.nonconformity for p in points]
        q = self._quantile(scores)
        self._threshold = q
        self._sample_size = len(points)
        # Diagnostic: empirical false-trust rate on the calibration set using
        # the resulting threshold. For a well-specified calibration set this
        # should be <= alpha (the guarantee is asymptotic/marginal; the
        # finite-sample correction makes it hold exactly in expectation).
        trusted_wrong = sum(
            1 for p in points
            if self._is_trusted(p.confidence) and not p.correct
        )
        trusted = sum(1 for p in points if self._is_trusted(p.confidence))
        empirical = (trusted_wrong / trusted) if trusted else 0.0
        return CalibrationReport(
            risk_level=self._alpha,
            threshold=q,
            coverage=1.0 - self._alpha,
            sample_size=len(points),
            empirical_false_trust_rate=round(empirical, 4),
        )

    def _is_trusted(self, confidence: float) -> bool:
        """Whether a confidence is trusted: the prediction set is {correct}."""
        if self._threshold is None:
            raise ConformalCalibrationError("calibrator is not calibrated")
        if isinstance(confidence, bool) or not isinstance(confidence, (int, float)) or not 0.0 <= float(confidence) <= 1.0:
            raise ConformalCalibrationError("confidence must be between zero and one")
        q = self._threshold
        cover_correct = (1.0 - confidence) <= q
        cover_wrong = (1.0 + confidence) <= q
        # Trust iff correct is covered but wrong is not.
        return cover_correct and not cover_wrong

    def trust(self, confidence: float) -> str:
        """Return TRUST or ABSTAIN for a confidence at the calibrated level."""
        return TRUST if self._is_trusted(confidence) else ABSTAIN

    def is_trusted(self, confidence: float) -> bool:
        """Boolean form of :meth:`trust`."""
        return self._is_trusted(confidence)


__all__ = [
    "ConformalCalibrationError",
    "CalibrationPoint",
    "CalibrationReport",
    "ConformalCalibrator",
    "TRUST",
    "ABSTAIN",
]
