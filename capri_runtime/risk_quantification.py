"""Risk quantification (S92): FAIR-style loss-event modeling,
exposure factors, aggregated risk, and risk appetite.

A dependency-free reference model of quantitative cyber risk,
encoded as tested primitives (stdlib only) so it can be trained
against offline.

Covers:
- Loss events: threat-event and vulnerability frequencies
- Magnitude: direct + indirect loss components
- Exposure factors: how much of the loss an organization realizes
- Distributions: simple discrete distributions for frequency/magnitude
- Aggregation: correlated and independent risk pooling
- Risk appetite: tolerance thresholds and breach reporting
"""

from __future__ import annotations

from dataclasses import dataclass, field

__all__ = [
    "RiskQuantError",
    "Distribution",
    "LossEvent",
    "LossMagnitude",
    "RiskQuantifier",
    "RiskPool",
    "RiskAppetite",
    "RiskDecision",
]


class RiskQuantError(Exception):
    """Raised on invalid risk-quantification inputs."""


@dataclass
class Distribution:
    """A discrete probability distribution over (value, probability)."""

    outcomes: list[tuple[float, float]] = field(default_factory=list)

    def add(self, value: float, probability: float) -> None:
        if probability < 0:
            raise RiskQuantError("probability must be >= 0")
        self.outcomes.append((value, probability))

    def expected(self) -> float:
        return sum(v * p for v, p in self.outcomes)

    def probability_at_least(self, threshold: float) -> float:
        return sum(p for v, p in self.outcomes if v >= threshold)


@dataclass
class LossEvent:
    """A single loss event with frequency and magnitude."""

    name: str
    frequency: float          # expected events per year
    magnitude: float          # expected loss per event
    exposure_factor: float = 1.0   # fraction of loss realized (0..1)

    def __post_init__(self) -> None:
        if self.frequency < 0:
            raise RiskQuantError("frequency must be >= 0")
        if self.magnitude < 0:
            raise RiskQuantError("magnitude must be >= 0")
        if not 0.0 <= self.exposure_factor <= 1.0:
            raise RiskQuantError("exposure factor must be in [0, 1]")

    def annual_loss(self) -> float:
        """Expected annualized loss: frequency × magnitude × exposure."""
        return self.frequency * self.magnitude * self.exposure_factor


@dataclass
class LossMagnitude:
    """A loss magnitude model with components."""

    name: str
    direct: float = 0.0        # direct costs (replacement, incident)
    indirect: float = 0.0      # indirect costs (reputation, downtime)

    def total(self) -> float:
        return self.direct + self.indirect


@dataclass
class RiskQuantifier:
    """A quantitative risk model over loss events."""

    events: dict[str, LossEvent] = field(default_factory=dict)

    def add(self, event: LossEvent) -> None:
        self.events[event.name] = event

    def annualized_loss(self, event_name: str) -> float:
        event = self.events.get(event_name)
        if event is None:
            raise RiskQuantError(f"unknown event: {event_name}")
        return event.annual_loss()

    def aggregate_annual_loss(self, correlated: bool = False,
                              correlation: float = 0.0) -> float:
        """Aggregate annual loss across events.

        - correlated=False: plain sum (independent events).
        - correlated=True: apply a correlation factor so that perfectly
          correlated losses add fully and independent ones scale by
          correlation.
        """
        if correlated:
            if not 0.0 <= correlation <= 1.0:
                raise RiskQuantError("correlation must be in [0, 1]")
            total = sum(e.annual_loss() for e in self.events.values())
            # Shared-loss component + independent component.
            return total * correlation + total * (1 - correlation) * 0.5
        return sum(e.annual_loss() for e in self.events.values())

    def top_events(self, limit: int = 3) -> list[LossEvent]:
        return sorted(self.events.values(),
                      key=lambda e: e.annual_loss(),
                      reverse=True)[:limit]


@dataclass
class RiskPool:
    """A pool of risk positions for aggregation reporting."""

    name: str
    quantifier: RiskQuantifier
    correlation: float = 0.0

    def pool_exposure(self) -> float:
        return self.quantifier.aggregate_annual_loss(
            correlated=True, correlation=self.correlation)


@dataclass
class RiskAppetite:
    """An organization's risk appetite/tolerance."""

    threshold: float          # max acceptable annualized loss
    name: str = "default"

    def within_appetite(self, annual_loss: float) -> bool:
        return annual_loss <= self.threshold

    def breach_amount(self, annual_loss: float) -> float:
        return max(0.0, annual_loss - self.threshold)


@dataclass
class RiskDecision:
    """Result of a risk-appetite decision."""

    acceptable: bool
    amount: float
    reason: str


def evaluate_risk(pool: RiskPool,
                  appetite: RiskAppetite) -> RiskDecision:
    """Evaluate a risk pool against an appetite threshold."""
    exposure = pool.pool_exposure()
    if appetite.within_appetite(exposure):
        return RiskDecision(True, exposure, "within-appetite")
    return RiskDecision(False, exposure,
                        f"exceeds-appetite-by-{appetite.breach_amount(exposure):.0f}")
