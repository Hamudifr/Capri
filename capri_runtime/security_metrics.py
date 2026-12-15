"""Security metrics & quantitative risk (S57): measuring and pricing risk.

A dependency-free reference model of the security-metrics and risk
management layer, encoded as tested primitives (stdlib only) so it can be
trained against offline.

Covers:
- Metric computation: mean/median times (detection, containment,
  resolution), alert volume trends, coverage ratios
- Quantitative risk: Single Loss Expectancy (SLE), Annualized Loss
  Expectancy (ALE), risk treatment decisions
- Risk register: assets, threats, vulnerabilities, likelihood/impact
  scoring, residual risk after controls
- Risk heat map: likelihood x impact -> severity band
"""

from __future__ import annotations

import statistics
from dataclasses import dataclass, field


class MetricsError(ValueError):
    """Raised for invalid metrics inputs."""


# ---------------------------------------------------------------------------
# Metric computation
# ---------------------------------------------------------------------------

def mean_time(values: list[float]) -> float:
    """Mean of a time series (e.g., detection times in seconds)."""
    if not values:
        raise MetricsError("mean_time requires at least one value")
    return sum(values) / len(values)


def median_time(values: list[float]) -> float:
    """Median of a time series (robust against outliers)."""
    if not values:
        raise MetricsError("median_time requires at least one value")
    return statistics.median(values)


@dataclass
class MetricsSnapshot:
    """A point-in-time metrics snapshot."""

    mttd: float = 0.0        # mean time to detect
    mttc: float = 0.0        # mean time to contain
    mttr: float = 0.0        # mean time to resolve
    alert_volume: int = 0    # alerts in the window
    detections: int = 0      # incidents detected

    @property
    def slack(self) -> bool:
        """True when response capacity is comfortable."""
        return self.alert_volume <= 50 or self.mttr <= 3600.0


def compute_metrics(detection_times: list[float], containment_times: list[float],
                    resolution_times: list[float], alert_volume: int) -> MetricsSnapshot:
    """Build a metrics snapshot from raw time series."""
    return MetricsSnapshot(
        mttd=mean_time(detection_times),
        mttc=mean_time(containment_times),
        mttr=mean_time(resolution_times),
        alert_volume=alert_volume,
        detections=len(detection_times),
    )


# ---------------------------------------------------------------------------
# Quantitative risk
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Asset:
    """An asset with a quantified value."""

    name: str
    value: float  # quantified value (currency)


@dataclass
class Risk:
    """A quantitative risk record."""

    name: str
    asset: Asset
    threat: str
    vulnerability: str
    frequency: float  # expected occurrences per year (ARO)
    exposure_factor: float  # fraction of asset value lost per event (0..1)
    controls: list[str] = field(default_factory=list)

    @property
    def sle(self) -> float:
        """Single Loss Expectancy: asset value x exposure factor."""
        return self.asset.value * self.exposure_factor

    @property
    def ale(self) -> float:
        """Annualized Loss Expectancy: SLE x annual frequency."""
        return self.sle * self.frequency

    def apply_controls(self, reduction: float) -> None:
        """Apply a control that reduces the ALE by ``reduction`` fraction
        (0..1)."""
        if not 0.0 <= reduction <= 1.0:
            raise MetricsError("control reduction must be within 0..1")
        self.controls.append(f"control:-{reduction:.0%}")
        # Re-encoded: effective ALE after control.
        self._ale_override = self.ale * (1.0 - reduction)

    @property
    def residual_ale(self) -> float:
        """ALE after applied controls."""
        return getattr(self, "_ale_override", self.ale)

    @property
    def treatment(self) -> str:
        """Risk treatment decision from residual ALE."""
        if self.residual_ale >= 10000.0:
            return "mitigate"
        if self.residual_ale >= 1000.0:
            return "accept_with_monitoring"
        return "accept"


def heat_map_band(likelihood: int, impact: int) -> str:
    """Risk band from a 1..5 likelihood x impact grid.

    likelihood/impact must be 1..5. Bands: critical/high/medium/low.
    """
    if not 1 <= likelihood <= 5 or not 1 <= impact <= 5:
        raise MetricsError("likelihood and impact must be 1..5")
    score = likelihood * impact
    if score >= 20:
        return "critical"
    if score >= 12:
        return "high"
    if score >= 6:
        return "medium"
    return "low"


@dataclass
class RiskRegister:
    """A register of risks with aggregate statistics."""

    risks: list[Risk] = field(default_factory=list)

    def add(self, risk: Risk) -> None:
        self.risks.append(risk)

    def total_ale(self) -> float:
        """Total annualized loss expectancy across all risks."""
        return sum(risk.residual_ale for risk in self.risks)

    def top_risks(self, count: int = 3) -> list[Risk]:
        """The highest residual-ALE risks, ranked."""
        return sorted(self.risks, key=lambda r: r.residual_ale, reverse=True)[:count]

    def band_counts(self) -> dict[str, int]:
        """Count of risks per heat-map band (using likelihood/impact
        implied by ALE thresholds)."""
        counts = {"critical": 0, "high": 0, "medium": 0, "low": 0}
        for risk in self.risks:
            if risk.residual_ale >= 10000.0:
                counts["critical"] += 1
            elif risk.residual_ale >= 1000.0:
                counts["high"] += 1
            elif risk.residual_ale >= 100.0:
                counts["medium"] += 1
            else:
                counts["low"] += 1
        return counts
