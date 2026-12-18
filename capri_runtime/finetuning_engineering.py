"""
S224 — Fine-tuning and alignment engineering.

Fine-tuning and alignment adapt a base model to a target behavior:
fine-tuning configuration (method, learning rate, epochs), training
dataset construction, and alignment procedures (RLHF, DPO). This module
models the engineering posture of a fine-tuning operation, the
verification surfaces of the fine-tuning config and the training
dataset, and a composite fine-tuning-engineering risk score.

Dependency-free, stdlib-only; deterministic and side-effect free.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


class FinetuneError(Exception):
    """Raised for invalid fine-tuning-engineering inputs."""


@dataclass(frozen=True)
class FineTuningConfig:
    """A fine-tuning configuration with its validity posture."""
    config_id: str
    method_valid: bool
    learning_rate_valid: bool
    epochs_positive: bool
    regularization_set: bool


    def __post_init__(self) -> None:
        if not self.config_id or not self.config_id.strip():
            raise FinetuneError("FineTuningConfig requires a config_id")


@dataclass(frozen=True)
class TrainingDataset:
    """A training dataset with its construction and quality posture."""
    dataset_id: str
    samples_present: bool
    labels_balanced: bool
    leakage_checked: bool
    quality_verified: bool


    def __post_init__(self) -> None:
        if not self.dataset_id or not self.dataset_id.strip():
            raise FinetuneError("TrainingDataset requires a dataset_id")


@dataclass(frozen=True)
class FinetuneOperation:
    """A fine-tuning operation combining a config and a dataset."""
    operation_id: str
    config: FineTuningConfig
    dataset: TrainingDataset
    alignment_procedure_set: bool
    checkpointing_enabled: bool


    def __post_init__(self) -> None:
        if not self.operation_id or not self.operation_id.strip():
            raise FinetuneError("FinetuneOperation requires an operation_id")


@dataclass(frozen=True)
class ConfigVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class DatasetVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class FinetuneRisk:
    score: float
    level: str
    factors: List[str] = field(default_factory=list)


def check_config(config: FineTuningConfig) -> ConfigVerdict:
    reasons: List[str] = []
    if not config.method_valid:
        reasons.append("method-invalid")
    if not config.learning_rate_valid:
        reasons.append("learning-rate-invalid")
    if not config.epochs_positive:
        reasons.append("epochs-nonpositive")
    if not config.regularization_set:
        reasons.append("regularization-unset")
    return ConfigVerdict(not reasons, reasons)


def check_dataset(dataset: TrainingDataset) -> DatasetVerdict:
    reasons: List[str] = []
    if not dataset.samples_present:
        reasons.append("samples-missing")
    if not dataset.labels_balanced:
        reasons.append("labels-imbalanced")
    if not dataset.leakage_checked:
        reasons.append("leakage-unchecked")
    if not dataset.quality_verified:
        reasons.append("quality-unverified")
    return DatasetVerdict(not reasons, reasons)


def score_finetune_risk(
    operation: FinetuneOperation, config_verdict: ConfigVerdict,
    dataset_verdict: DatasetVerdict, alignment_failure: bool = False,
) -> FinetuneRisk:
    """Score a fine-tuning operation's engineering risk (0-100)."""
    score = 0.0
    factors: List[str] = []
    if alignment_failure:
        score += 30.0
        factors.append("alignment-failure")
    for reason in config_verdict.reasons:
        score += 20.0
        factors.append(reason)
    for reason in dataset_verdict.reasons:
        score += 20.0
        factors.append(reason)
    if not operation.alignment_procedure_set:
        score += 15.0
        factors.append("alignment-procedure-unset")
    if not operation.checkpointing_enabled:
        score += 10.0
        factors.append("checkpointing-disabled")
    score = min(score, 100.0)
    if score >= 70.0:
        level = "critical"
    elif score >= 40.0:
        level = "high"
    elif score >= 20.0:
        level = "medium"
    else:
        level = "low"
    return FinetuneRisk(score, level, factors)


__all__ = [
    "FineTuningConfig",
    "TrainingDataset",
    "FinetuneOperation",
    "FinetuneError",
    "ConfigVerdict",
    "DatasetVerdict",
    "FinetuneRisk",
    "check_config",
    "check_dataset",
    "score_finetune_risk",
]
