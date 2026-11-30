"""
S233 — Data engineering for AI (ML data pipelines).

Data engineering for AI governs the pipelines that produce training,
evaluation, and inference data: dataset quality, labeling,
validation, and drift detection. This module models the engineering
posture of a data pipeline and a dataset, and a composite
data-engineering risk score.

Dependency-free, stdlib-only; deterministic and side-effect free.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


class DataEngineeringError(Exception):
    """Raised for invalid data-engineering inputs."""


@dataclass(frozen=True)
class DatasetQuality:
    """A dataset's quality posture: coverage, balance, and integrity."""
    dataset_id: str
    coverage_verified: bool
    balance_verified: bool
    integrity_verified: bool
    drift_checked: bool


    def __post_init__(self) -> None:
        if not self.dataset_id or not self.dataset_id.strip():
            raise DataEngineeringError("DatasetQuality requires a dataset_id")


@dataclass(frozen=True)
class LabelingConfig:
    """A labeling configuration with its specification posture."""
    config_id: str
    schema_defined: bool
    inter_annotator_verified: bool
    label_distribution_checked: bool
    label_budget_set: bool


    def __post_init__(self) -> None:
        if not self.config_id or not self.config_id.strip():
            raise DataEngineeringError("LabelingConfig requires a config_id")


@dataclass(frozen=True)
class DataPipeline:
    """A data pipeline combining a dataset and a labeling config."""
    pipeline_id: str
    dataset: DatasetQuality
    labeling: LabelingConfig
    validation_configured: bool
    drift_monitoring_active: bool


    def __post_init__(self) -> None:
        if not self.pipeline_id or not self.pipeline_id.strip():
            raise DataEngineeringError("DataPipeline requires a pipeline_id")


@dataclass(frozen=True)
class DatasetVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class LabelingVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class DataEngineeringRisk:
    score: float
    level: str
    factors: List[str] = field(default_factory=list)


def check_dataset(dataset: DatasetQuality) -> DatasetVerdict:
    reasons: List[str] = []
    if not dataset.coverage_verified:
        reasons.append("coverage-unverified")
    if not dataset.balance_verified:
        reasons.append("balance-unverified")
    if not dataset.integrity_verified:
        reasons.append("integrity-unverified")
    if not dataset.drift_checked:
        reasons.append("drift-unchecked")
    return DatasetVerdict(not reasons, reasons)


def check_labeling(labeling: LabelingConfig) -> LabelingVerdict:
    reasons: List[str] = []
    if not labeling.schema_defined:
        reasons.append("label-schema-undefined")
    if not labeling.inter_annotator_verified:
        reasons.append("annotation-unverified")
    if not labeling.label_distribution_checked:
        reasons.append("label-distribution-unchecked")
    if not labeling.label_budget_set:
        reasons.append("label-budget-unset")
    return LabelingVerdict(not reasons, reasons)


def score_data_engineering_risk(
    pipeline: DataPipeline, dataset_verdict: DatasetVerdict,
    labeling_verdict: LabelingVerdict, data_corruption: bool = False,
) -> DataEngineeringRisk:
    """Score a data-pipeline engineering risk (0-100)."""
    score = 0.0
    factors: List[str] = []
    if data_corruption:
        score += 30.0
        factors.append("data-corruption")
    for reason in dataset_verdict.reasons:
        score += 20.0
        factors.append(reason)
    for reason in labeling_verdict.reasons:
        score += 20.0
        factors.append(reason)
    if not pipeline.validation_configured:
        score += 15.0
        factors.append("validation-unconfigured")
    if not pipeline.drift_monitoring_active:
        score += 10.0
        factors.append("drift-monitoring-inactive")
    score = min(score, 100.0)
    if score >= 70.0:
        level = "critical"
    elif score >= 40.0:
        level = "high"
    elif score >= 20.0:
        level = "medium"
    else:
        level = "low"
    return DataEngineeringRisk(score, level, factors)


__all__ = [
    "DatasetQuality",
    "LabelingConfig",
    "DataPipeline",
    "DataEngineeringError",
    "DatasetVerdict",
    "LabelingVerdict",
    "DataEngineeringRisk",
    "check_dataset",
    "check_labeling",
    "score_data_engineering_risk",
]
