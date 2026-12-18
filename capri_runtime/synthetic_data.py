"""Synthetic data security (S137): synthetic-data generation
modeling, privacy-leakage checks, utility evaluation, and
synthetic-data risk scoring.

A dependency-free reference model of the synthetic-data layer,
encoded as tested primitives (stdlib only) so it can be trained
against offline.

Covers:
- Synthetic datasets: generated datasets with provenance
- Generation config: generation parameters and methods
- Privacy leakage: membership-inference-style leakage checks
- Utility evaluation: statistical-similarity utility scoring
- Drift detection: synthetic vs source distribution drift
- Synthetic-data risk scoring: privacy, utility, and drift factors
"""

from __future__ import annotations

import statistics
from dataclasses import dataclass, field

__all__ = [
    "SyntheticDataError",
    "SyntheticDataset",
    "GenerationConfig",
    "LeakageVerdict",
    "check_leakage",
    "UtilityVerdict",
    "evaluate_utility",
    "DriftVerdict",
    "detect_drift",
    "SyntheticRisk",
    "score_synthetic_risk",
]


class SyntheticDataError(Exception):
    """Raised on invalid synthetic-data inputs."""


@dataclass
class SyntheticDataset:
    """A synthetic dataset."""

    name: str
    records: list[dict] = field(default_factory=list)
    source_name: str = ""
    generated_by: str = ""


@dataclass
class GenerationConfig:
    """A synthetic-data generation configuration."""

    method: str = "gan"        # gan, diffusion, parametric
    privacy_budget: float = 1.0
    max_records: int = 10_000

    def __post_init__(self) -> None:
        if self.method not in ("gan", "diffusion", "parametric"):
            raise SyntheticDataError(f"unknown method: {self.method}")


@dataclass
class LeakageVerdict:
    """Result of a privacy-leakage check."""

    leaking: bool
    reasons: list[str] = field(default_factory=list)


def check_leakage(dataset: SyntheticDataset,
                  unique_ratio: float = 0.9) -> LeakageVerdict:
    """Check synthetic data for privacy leakage indicators."""
    reasons: list[str] = []
    if not dataset.records:
        return LeakageVerdict(False, ["empty-dataset"])
    id_counts: dict = {}
    for record in dataset.records:
        record_id = str(record.get("id", ""))
        if record_id:
            id_counts[record_id] = id_counts.get(record_id, 0) + 1
    if id_counts:
        ratio = len(id_counts) / len(dataset.records)
        if ratio < unique_ratio:
            reasons.append("near-identical-records")
    if dataset.source_name and dataset.generated_by == "":
        reasons.append("unattributed-generation")
    return LeakageVerdict(bool(reasons), reasons)


@dataclass
class UtilityVerdict:
    """Result of a utility evaluation."""

    useful: bool
    score: float
    reasons: list[str] = field(default_factory=list)


def evaluate_utility(synthetic: SyntheticDataset,
                     source: SyntheticDataset,
                     min_similarity: float = 0.6) -> UtilityVerdict:
    """Evaluate synthetic-data utility via distribution similarity."""
    if not synthetic.records or not source.records:
        return UtilityVerdict(False, 0.0, ["empty-datasets"])
    def _mean(records, key):
        vals = [r.get(key, 0) for r in records if isinstance(r.get(key, 0), (int, float))]
        return statistics.mean(vals) if vals else 0.0
    keys: set[str] = set()
    for r in synthetic.records[:10]:
        for k in r.keys():
            if isinstance(r.get(k, None), (int, float)) and k != "id":
                keys.add(k)
    key = sorted(keys)[0] if keys else None
    if key is None:
        return UtilityVerdict(False, 0.0, ["no-numeric-fields"])
    syn_mean = _mean(synthetic.records, key)
    src_mean = _mean(source.records, key)
    if src_mean == 0:
        similarity = 1.0 if syn_mean == 0 else 0.0
    else:
        similarity = 1.0 - min(abs(syn_mean - src_mean) / abs(src_mean), 1.0)
    reasons: list[str] = []
    if similarity < min_similarity:
        reasons.append("distribution-mismatch")
    return UtilityVerdict(similarity >= min_similarity, similarity, reasons)


@dataclass
class DriftVerdict:
    """Result of drift detection."""

    drifted: bool
    reasons: list[str] = field(default_factory=list)


def detect_drift(synthetic: SyntheticDataset,
                 source: SyntheticDataset,
                 threshold: float = 0.5) -> DriftVerdict:
    """Detect distribution drift between synthetic and source data."""
    utility = evaluate_utility(synthetic, source)
    if utility.score < threshold:
        return DriftVerdict(True, utility.reasons or ["drift-detected"])
    return DriftVerdict(False, ["no-drift"])


@dataclass
class SyntheticRisk:
    """A synthetic-data risk assessment."""

    score: float
    level: str
    factors: list[str] = field(default_factory=list)


def score_synthetic_risk(dataset: SyntheticDataset,
                         config: GenerationConfig,
                         leakage: LeakageVerdict,
                         utility: UtilityVerdict) -> SyntheticRisk:
    """Score synthetic-data risk from leakage, utility, and config."""
    score = 0.0
    factors: list[str] = []
    if leakage.leaking:
        score += 40.0
        factors.extend(leakage.reasons)
    if not utility.useful:
        score += 30.0
        factors.extend(utility.reasons)
    if config.privacy_budget > 1.0:
        score += 15.0
        factors.append("high-privacy-budget")
    if len(dataset.records) > config.max_records:
        score += 15.0
        factors.append("records-over-limit")
    score = min(score, 100.0)
    if score >= 70:
        level = "critical"
    elif score >= 40:
        level = "high"
    elif score >= 20:
        level = "medium"
    else:
        level = "low"
    return SyntheticRisk(score, level, factors)
