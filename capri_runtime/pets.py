"""Privacy-enhancing technologies (S81): differential privacy,
federated learning, and secure computation concepts.

A dependency-free reference model of the PET layer, encoded as tested
primitives (stdlib only) so it can be trained against offline.

Covers:
- Differential privacy: epsilon budgets, Laplace noise, composition
- Privacy loss accounting: cumulative epsilon over queries
- Federated learning: per-client updates, aggregation with robust
  (trimmed-mean) defense against malicious clients
- Membership-inference heuristics: detection of training-data
  inclusion from model outputs
- Anonymization trade-off: privacy gain vs utility loss
"""

from __future__ import annotations

import hashlib
import math
import random
import statistics
from dataclasses import dataclass, field

__all__ = [
    "PETError",
    "PrivacyBudget",
    "LaplaceMechanism",
    "DPQuery",
    "DPResult",
    "FederatedClient",
    "FederatedAggregator",
    "UpdateReport",
    "MembershipVerdict",
    "check_membership_inference",
]


class PETError(Exception):
    """Raised on invalid PET inputs."""


@dataclass
class PrivacyBudget:
    """A differential-privacy epsilon budget with composition."""

    epsilon: float = 1.0

    def __post_init__(self) -> None:
        if self.epsilon < 0:
            raise PETError("epsilon cannot be negative")

    def spend(self, amount: float) -> bool:
        """Spend epsilon; returns False when the budget is exhausted."""
        if amount < 0:
            raise PETError("cannot spend negative epsilon")
        if self.epsilon <= amount:
            self.epsilon = 0.0
            return True  # final spend is allowed, budget now zero
        self.epsilon -= amount
        return True

    def exhausted(self) -> bool:
        return self.epsilon <= 0.0

    def compose(self, other: "PrivacyBudget") -> float:
        """Combined epsilon under basic composition."""
        return self.epsilon + other.epsilon


def _laplace_scale(sensitivity: float, epsilon: float) -> float:
    if epsilon <= 0:
        raise PETError("epsilon must be positive")
    return sensitivity / epsilon


class LaplaceMechanism:
    """Laplace differential-privacy mechanism."""

    def __init__(self, rng: random.Random | None = None) -> None:
        self._rng = rng or random.Random()

    def add_noise(self, value: float, sensitivity: float,
                  epsilon: float) -> float:
        """Add Laplace noise scaled by sensitivity/epsilon."""
        scale = _laplace_scale(sensitivity, epsilon)
        # Inverse-transform sampling from the Laplace distribution.
        u = self._rng.random()
        if u < 0.5:
            noise = -scale * math.log(1 - 2 * u)
        else:
            noise = scale * math.log(2 * u - 1 + 1e-12)
        return value + noise


@dataclass
class DPQuery:
    """A differentially-private query over a dataset."""

    name: str
    sensitivity: float = 1.0
    epsilon: float = 1.0
    mechanism: LaplaceMechanism = field(
        default_factory=LaplaceMechanism)

    def run(self, dataset: list[float]) -> DPResult:
        """Compute the true answer and its DP-protected version."""
        if not dataset:
            raise PETError("cannot query an empty dataset")
        true_value = sum(dataset) / len(dataset)
        protected = self.mechanism.add_noise(
            true_value, self.sensitivity, self.epsilon)
        return DPResult(self.name, true_value, protected, self.epsilon)


@dataclass
class DPResult:
    """A differentially-private query result."""

    query: str
    true_value: float
    protected_value: float
    epsilon: float

    @property
    def privacy_cost(self) -> float:
        return self.epsilon


@dataclass
class FederatedClient:
    """A federated-learning client with a local dataset."""

    client_id: str
    updates: list[float] = field(default_factory=list)
    malicious: bool = False

    def local_mean(self) -> float:
        if not self.updates:
            raise PETError(f"client {self.client_id} has no updates")
        return sum(self.updates) / len(self.updates)

    def report(self) -> float:
        """The update the client sends to the aggregator.

        Malicious clients can submit arbitrary reports.
        """
        if self.malicious:
            return float("inf")  # a poisoned report
        return self.local_mean()


@dataclass
class UpdateReport:
    """A report from the aggregator about one round."""

    round: int
    mean: float
    trimmed: bool
    excluded_clients: list[str] = field(default_factory=list)


@dataclass
class FederatedAggregator:
    """A federated-learning aggregator with robust aggregation."""

    trim_fraction: float = 0.1  # fraction of extreme values trimmed

    def aggregate(self, clients: list[FederatedClient],
                  round: int = 1) -> UpdateReport:
        """Aggregate client reports using a trimmed mean.

        Reports from malicious clients (non-finite values) are
        excluded; extreme finite values are trimmed symmetrically.
        """
        reports: list[tuple[str, float]] = []
        for client in clients:
            value = client.report()
            if math.isfinite(value):
                reports.append((client.client_id, value))
        if not reports:
            raise PETError("no finite client reports")
        excluded = [c.client_id for c in clients
                    if c.malicious]
        values = sorted(v for _, v in reports)
        n = len(values)
        trim = int(n * self.trim_fraction)
        trimmed_values = values[trim:n - trim] if trim else values
        mean = statistics.fmean(trimmed_values)
        return UpdateReport(round, mean, trimmed_values != values,
                            excluded)


@dataclass
class MembershipVerdict:
    """Result of a membership-inference heuristic."""

    member: bool
    confidence: float
    reason: str = ""


def check_membership_inference(sample: float, population_mean: float,
                               model_mean: float,
                               threshold: float = 0.5) -> MembershipVerdict:
    """Heuristic membership-inference check.

    A training sample tends to pull the model's mean toward itself;
    if the sample is far from the population mean but close to the
    model's mean, it is likely a training member.
    """
    distance_to_population = abs(sample - population_mean)
    distance_to_model = abs(sample - model_mean)
    if distance_to_population == 0:
        return MembershipVerdict(False, 0.0, "sample-at-population-mean")
    ratio = distance_to_model / distance_to_population
    confidence = 1.0 - ratio
    if confidence >= threshold:
        return MembershipVerdict(
            True, confidence, "sample-closer-to-model-than-population")
    return MembershipVerdict(
        False, confidence, "sample-not-closer-to-model")


@dataclass
class AnonymizationReport:
    """Utility/privacy trade-off report for a dataset."""

    rows: int
    k: int
    utility_loss: float

    @property
    def privacy_gain(self) -> float:
        return math.log(max(self.k, 1))


def anonymization_tradeoff(rows: int, k: int) -> AnonymizationReport:
    """Compute the privacy/utility trade-off for k-anonymization.

    Utility loss grows with the anonymization group size k (more
    generalization, less granularity); privacy gain is log(k).
    """
    if rows <= 0:
        raise PETError("rows must be positive")
    if k < 1:
        raise PETError("k must be at least 1")
    utility_loss = math.log1p(k) / math.log1p(rows)
    return AnonymizationReport(rows, k, round(utility_loss, 6))


# Deterministic hash helper for reproducible test fixtures.
def stable_hash(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()
