"""Capri calibration: turn raw confidence into honest, evidence-calibrated
confidence.

Everything in the loop emits a confidence number, but a raw number is only
honest if it matches the empirical accuracy of the predictions made at that
level. This module invents the **Calibrator**: it learns, from a history of
(confidence, correct) outcomes, the relationship between a claimed confidence
and the actual success rate, and re-expresses new confidences so they are
*calibrated* — a confidence of 0.7 means "about 70% of these are right".

The calibrator is the honesty layer for the whole system: it takes the
confidence numbers produced by skills, the agent and the ensemble, and makes
them mean what they say, which matters because an uncalibrated confidence is
the fastest way for a reasoning system to mislead.

Only the Python standard library is used. Research/teaching layer under
``research/``; not a production runtime path and not advice.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence


@dataclass(frozen=True)
class CalibrationPoint:
    """One bin of the calibration curve: a confidence band and its accuracy."""

    center: float
    samples: int
    accuracy: float


class Calibrator:
    """Learn a confidence->accuracy mapping and calibrate new confidences.

    ``fit()`` is given a sequence of ``(confidence, correct)`` outcomes. They
    are bucketed into confidence bands; each band's empirical accuracy becomes
    the calibrated value for confidences in that band. New confidences are
    mapped through the curve, interpolating between bands when a band is
    empty so a sparse history still yields a smooth, honest estimate.
    """

    def __init__(self, n_bins: int = 10) -> None:
        if n_bins < 2:
            raise ValueError("n_bins must be >= 2")
        self.n_bins = n_bins
        self._sums: list[float] = [0.0] * n_bins
        self._counts: list[int] = [0] * n_bins

    # -- Learning ---------------------------------------------------------

    def fit(self, outcomes: Sequence[tuple[float, bool]]) -> "Calibrator":
        """Fit the calibration curve from (confidence, correct) outcomes."""
        for confidence, correct in outcomes:
            idx = self._bin_index(confidence)
            self._sums[idx] += 1.0 if correct else 0.0
            self._counts[idx] += 1
        return self

    def _bin_index(self, confidence: float) -> int:
        conf = max(0.0, min(0.999999, float(confidence)))
        idx = int(conf * self.n_bins)
        return min(idx, self.n_bins - 1)

    def _accuracy(self, idx: int) -> float:
        if self._counts[idx] == 0:
            return 0.0
        return self._sums[idx] / self._counts[idx]

    # -- Calibration -----------------------------------------------------

    def calibrate(self, confidence: float) -> float:
        """Return the calibrated confidence for a raw confidence value.

        If the calibrator has no fitted data, it returns the value unchanged
        (it cannot claim calibration it has not learned). Otherwise it maps the
        value through the empirical curve, interpolating between neighboring
        bands when the exact band has no samples.
        """
        if sum(self._counts) == 0:
            return float(confidence)

        idx = self._bin_index(confidence)
        if self._counts[idx] > 0:
            return round(self._accuracy(idx), 3)

        # Interpolate between the nearest non-empty bands on either side.
        left = next((j for j in range(idx - 1, -1, -1)
                     if self._counts[j] > 0), None)
        right = next((j for j in range(idx + 1, self.n_bins)
                      if self._counts[j] > 0), None)
        if left is not None and right is not None:
            span = right - left
            t = (idx - left) / span if span else 0.5
            return round(self._accuracy(left) * (1 - t)
                         + self._accuracy(right) * t, 3)
        if left is not None:
            return round(self._accuracy(left), 3)
        if right is not None:
            return round(self._accuracy(right), 3)
        return float(confidence)

    def is_calibrated(self) -> bool:
        """True once at least one outcome has been fit."""
        return sum(self._counts) > 0

    # -- Access -----------------------------------------------------------

    def points(self) -> list[CalibrationPoint]:
        """Return the fitted calibration curve as ordered points."""
        return [
            CalibrationPoint(
                center=round((i + 0.5) / self.n_bins, 3),
                samples=self._counts[i],
                accuracy=round(self._accuracy(i), 3),
            )
            for i in range(self.n_bins)
        ]

    def to_dict(self) -> dict:
        return {
            "schema": "capri-calibrator/v1",
            "n_bins": self.n_bins,
            "calibrated": self.is_calibrated(),
            "points": [
                {"confidence_center": p.center, "samples": p.samples,
                 "accuracy": p.accuracy}
                for p in self.points()
            ],
        }


if __name__ == "__main__":
    cal = Calibrator()
    # 0.7-confidence calls are right 70% of the time; 0.4-confidence 40%.
    cal.fit([
        (0.7, True), (0.7, False), (0.7, True), (0.7, True), (0.7, True),
        (0.4, False), (0.4, True), (0.4, False), (0.4, False),
    ])
    print("Calibration curve:")
    for p in cal.points():
        if p.samples:
            print(f"  conf~{p.center}: {p.accuracy:.2f} "
                  f"(n={p.samples})")
    print("\nCalibrate:")
    for c in (0.7, 0.4, 0.5):
        print(f"  raw {c} -> calibrated {cal.calibrate(c)}")
    print(f"\nUnfitted calibrator leaves value unchanged: "
          f"{Calibrator().calibrate(0.7)}")
