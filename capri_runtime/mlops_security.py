"""S173: MLOps and AI-operations security.

Encodes the MLOps object model: training-pipeline integrity, model
registry governance, inference-serving posture, model-version
provenance, and MLOps risk scoring.

Dependency-free (stdlib only).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Tuple

__all__ = [
    "TrainingPipeline",
    "ModelRegistryEntry",
    "InferenceService",
    "MLOpsError",
    "PipelineVerdict",
    "RegistryVerdict",
    "ServingVerdict",
    "MLOpsRisk",
    "check_pipeline",
    "check_registry_entry",
    "check_serving",
    "score_mlops_risk",
]


class MLOpsError(ValueError):
    """Raised on invalid MLOps-model input."""


@dataclass(frozen=True)
class TrainingPipeline:
    pipeline_id: str
    signed: bool
    data_provenance_verified: bool
    reproducible: bool

    def __post_init__(self) -> None:
        if not self.pipeline_id:
            raise MLOpsError("pipeline_id is required")


@dataclass(frozen=True)
class ModelRegistryEntry:
    model_id: str
    version: str
    signed: bool
    approval_required: bool
    approved: bool


@dataclass(frozen=True)
class InferenceService:
    service_id: str
    model_version: str
    access_controlled: bool
    input_validated: bool
    logging_enabled: bool


@dataclass(frozen=True)
class PipelineVerdict:
    safe: bool
    reasons: Tuple[str, ...] = ()


@dataclass(frozen=True)
class RegistryVerdict:
    safe: bool
    reasons: Tuple[str, ...] = ()


@dataclass(frozen=True)
class ServingVerdict:
    safe: bool
    reasons: Tuple[str, ...] = ()


@dataclass(frozen=True)
class MLOpsRisk:
    score: float
    level: str
    factors: Tuple[str, ...] = ()


def check_pipeline(pipeline: TrainingPipeline) -> PipelineVerdict:
    """Check a training pipeline's signing, data, and reproducibility
    posture."""
    reasons: List[str] = []
    if not pipeline.signed:
        reasons.append("pipeline-unsigned")
    if not pipeline.data_provenance_verified:
        reasons.append("pipeline-data-unverified")
    if not pipeline.reproducible:
        reasons.append("pipeline-not-reproducible")
    return PipelineVerdict(safe=not reasons, reasons=tuple(reasons))


def check_registry_entry(entry: ModelRegistryEntry) -> RegistryVerdict:
    """Check a model-registry entry's signing and approval posture."""
    reasons: List[str] = []
    if not entry.signed:
        reasons.append("model-unsigned")
    if entry.approval_required and not entry.approved:
        reasons.append("model-unapproved")
    return RegistryVerdict(safe=not reasons, reasons=tuple(reasons))


def check_serving(service: InferenceService) -> ServingVerdict:
    """Check an inference service's access, validation, and logging
    posture."""
    reasons: List[str] = []
    if not service.access_controlled:
        reasons.append("serving-access-uncontrolled")
    if not service.input_validated:
        reasons.append("serving-input-unvalidated")
    if not service.logging_enabled:
        reasons.append("serving-logging-disabled")
    return ServingVerdict(safe=not reasons, reasons=tuple(reasons))


def score_mlops_risk(pipeline: PipelineVerdict,
                     registry: RegistryVerdict,
                     serving: ServingVerdict,
                     registry_compromised: bool) -> MLOpsRisk:
    """Score MLOps risk from pipeline, registry, serving, and
    registry-compromise posture."""
    score = 0.0
    factors: List[str] = []
    if registry_compromised:
        score += 30.0
        factors.append("registry-compromised")
    if not registry.safe:
        score += 30.0
        factors.extend(registry.reasons)
    if not pipeline.safe:
        score += 25.0
        factors.extend(pipeline.reasons)
    if not serving.safe:
        score += 15.0
        factors.extend(serving.reasons)
    score = min(score, 100.0)
    if score >= 70:
        level = "critical"
    elif score >= 40:
        level = "high"
    elif score >= 20:
        level = "medium"
    else:
        level = "low"
    return MLOpsRisk(score, level, tuple(factors))
