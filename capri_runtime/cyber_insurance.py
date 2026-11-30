"""Cyber insurance & risk transfer (S108): policy modeling,
coverage limits, claim scenarios, sublimits, and retention.

A dependency-free reference model of the cyber-insurance layer,
encoded as tested primitives (stdlib only) so it can be trained
against offline.

Covers:
- Policies: limits, deductibles, retention, and coverage parts
- Coverage parts: per-risk coverage (breach response, data loss,
  business interruption, regulatory)
- Sublimits: sub-caps per coverage part and per claim type
- Claim scenarios: loss events mapped to coverage and payouts
- Aggregation: annual aggregate limits and erosion
- Gap analysis: exposure vs coverage gaps
"""

from __future__ import annotations

from dataclasses import dataclass, field

__all__ = [
    "InsuranceError",
    "CoveragePart",
    "CyberPolicy",
    "ClaimType",
    "ClaimScenario",
    "ClaimPayout",
    "PolicyEvaluator",
    "AggregateLimit",
    "GapAnalysis",
    "analyze_gaps",
]


class InsuranceError(Exception):
    """Raised on invalid insurance-model inputs."""


@dataclass
class CoveragePart:
    """A coverage part of a policy."""

    name: str            # breach-response, data-loss, business-interruption
    limit: float
    sublimit: float | None = None

    def __post_init__(self) -> None:
        if self.limit < 0:
            raise InsuranceError("limit must be >= 0")
        if self.sublimit is not None and self.sublimit > self.limit:
            raise InsuranceError("sublimit cannot exceed limit")


@dataclass
class CyberPolicy:
    """A cyber-insurance policy."""

    policy_id: str
    carrier: str
    aggregate_limit: float
    deductible: float = 0.0
    retention: float = 0.0
    parts: list[CoveragePart] = field(default_factory=list)
    _eroded: float = field(default=0.0, init=False, repr=False)

    def __post_init__(self) -> None:
        if self.aggregate_limit < 0:
            raise InsuranceError("aggregate limit must be >= 0")

    def add_part(self, part: CoveragePart) -> None:
        self.parts.append(part)

    def part_for(self, name: str) -> CoveragePart | None:
        for part in self.parts:
            if part.name == name:
                return part
        return None

    def remaining_aggregate(self) -> float:
        return max(0.0, self.aggregate_limit - self._eroded)

    def erode(self, amount: float) -> None:
        self._eroded = min(self.aggregate_limit, self._eroded + amount)


class ClaimType:
    BREAK_RESPONSE = "breach-response"
    DATA_LOSS = "data-loss"
    BUSINESS_INTERRUPTION = "business-interruption"
    REGULATORY = "regulatory"


@dataclass
class ClaimScenario:
    """A loss scenario presented to the policy."""

    claim_type: str
    loss_amount: float

    def __post_init__(self) -> None:
        valid = {ClaimType.BREAK_RESPONSE, ClaimType.DATA_LOSS,
                 ClaimType.BUSINESS_INTERRUPTION, ClaimType.REGULATORY}
        if self.claim_type not in valid:
            raise InsuranceError(f"unknown claim type: {self.claim_type}")
        if self.loss_amount < 0:
            raise InsuranceError("loss amount must be >= 0")


@dataclass
class ClaimPayout:
    """The payout for a claim scenario."""

    scenario: ClaimScenario
    covered: bool
    payout: float
    reason: str


@dataclass
class PolicyEvaluator:
    """Evaluates claim scenarios against a policy."""

    policy: CyberPolicy

    def evaluate(self, scenario: ClaimScenario) -> ClaimPayout:
        """Evaluate a claim scenario against the policy.

        Payout is capped by the coverage part limit (or sublimit),
        reduced by the deductible, and bounded by the remaining
        aggregate limit.
        """
        part = self.policy.part_for(scenario.claim_type)
        if part is None:
            return ClaimPayout(scenario, False, 0.0,
                               "no-coverage-part")
        cap = part.sublimit if part.sublimit is not None else part.limit
        covered_amount = min(scenario.loss_amount, cap)
        after_deductible = max(0.0, covered_amount - self.policy.deductible)
        payout = min(after_deductible, self.policy.remaining_aggregate())
        if payout <= 0:
            self.policy.erode(0.0)
            return ClaimPayout(scenario, False, 0.0,
                               "deductible-or-aggregate-exhausted")
        self.policy.erode(payout)
        return ClaimPayout(scenario, True, payout, "covered")


@dataclass
class AggregateLimit:
    """Aggregate-limit tracking over a policy period."""

    limit: float
    eroded: float = 0.0

    def remaining(self) -> float:
        return max(0.0, self.limit - self.eroded)

    def add_erosion(self, amount: float) -> float:
        self.eroded = min(self.limit, self.eroded + amount)
        return self.remaining()


@dataclass
class GapAnalysis:
    """A coverage-gap analysis."""

    exposure: float
    covered: float
    gap: float

    @property
    def gap_ratio(self) -> float:
        if self.exposure == 0:
            return 0.0
        return self.gap / self.exposure


def analyze_gaps(exposure: float, policy: CyberPolicy,
                 claim_type: str = ClaimType.BREAK_RESPONSE
                 ) -> GapAnalysis:
    """Analyze the gap between a loss exposure and policy coverage."""
    part = policy.part_for(claim_type)
    covered = part.limit if part is not None else 0.0
    gap = max(0.0, exposure - covered)
    return GapAnalysis(exposure, covered, gap)
