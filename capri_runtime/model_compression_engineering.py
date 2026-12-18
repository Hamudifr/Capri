"""
S229 — Model compression and distillation engineering.

Model compression reduces a model's size and latency without
sacrificing accuracy: quantization, pruning, knowledge distillation,
and their verification. This module models the engineering posture of
a compression plan and a compressed artifact, and a composite
compression-engineering risk score.

Dependency-free, stdlib-only; deterministic and side-effect free.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


class CompressionError(Exception):
    """Raised for invalid model-compression-engineering inputs."""


@dataclass(frozen=True)
class CompressionPlan:
    """A compression plan with its method and accuracy posture."""
    plan_id: str
    method_valid: bool
    ratio_targeted: bool
    accuracy_retained: bool
    pruning_structured: bool


    def __post_init__(self) -> None:
        if not self.plan_id or not self.plan_id.strip():
            raise CompressionError("CompressionPlan requires a plan_id")


@dataclass(frozen=True)
class CompressedArtifact:
    """A compressed artifact with its verification posture."""
    artifact_id: str
    size_verified: bool
    latency_verified: bool
    accuracy_verified: bool
    deployment_ready: bool


    def __post_init__(self) -> None:
        if not self.artifact_id or not self.artifact_id.strip():
            raise CompressionError("CompressedArtifact requires an artifact_id")


@dataclass(frozen=True)
class CompressionJob:
    """A compression job combining a plan and a resulting artifact."""
    job_id: str
    plan: CompressionPlan
    artifact: CompressedArtifact
    verification_run: bool
    regression_checked: bool


    def __post_init__(self) -> None:
        if not self.job_id or not self.job_id.strip():
            raise CompressionError("CompressionJob requires a job_id")


@dataclass(frozen=True)
class PlanVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class ArtifactVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class CompressionRisk:
    score: float
    level: str
    factors: List[str] = field(default_factory=list)


def check_plan(plan: CompressionPlan) -> PlanVerdict:
    reasons: List[str] = []
    if not plan.method_valid:
        reasons.append("method-invalid")
    if not plan.ratio_targeted:
        reasons.append("ratio-untargeted")
    if not plan.accuracy_retained:
        reasons.append("accuracy-unretained")
    if not plan.pruning_structured:
        reasons.append("pruning-unstructured")
    return PlanVerdict(not reasons, reasons)


def check_artifact(artifact: CompressedArtifact) -> ArtifactVerdict:
    reasons: List[str] = []
    if not artifact.size_verified:
        reasons.append("size-unverified")
    if not artifact.latency_verified:
        reasons.append("latency-unverified")
    if not artifact.accuracy_verified:
        reasons.append("accuracy-unverified")
    if not artifact.deployment_ready:
        reasons.append("deployment-unready")
    return ArtifactVerdict(not reasons, reasons)


def score_compression_risk(
    job: CompressionJob, plan_verdict: PlanVerdict,
    artifact_verdict: ArtifactVerdict, accuracy_loss: bool = False,
) -> CompressionRisk:
    """Score a compression job's engineering risk (0-100)."""
    score = 0.0
    factors: List[str] = []
    if accuracy_loss:
        score += 30.0
        factors.append("accuracy-loss")
    for reason in plan_verdict.reasons:
        score += 20.0
        factors.append(reason)
    for reason in artifact_verdict.reasons:
        score += 20.0
        factors.append(reason)
    if not job.verification_run:
        score += 15.0
        factors.append("verification-unrun")
    if not job.regression_checked:
        score += 10.0
        factors.append("regression-unchecked")
    score = min(score, 100.0)
    if score >= 70.0:
        level = "critical"
    elif score >= 40.0:
        level = "high"
    elif score >= 20.0:
        level = "medium"
    else:
        level = "low"
    return CompressionRisk(score, level, factors)


__all__ = [
    "CompressionPlan",
    "CompressedArtifact",
    "CompressionJob",
    "CompressionError",
    "PlanVerdict",
    "ArtifactVerdict",
    "CompressionRisk",
    "check_plan",
    "check_artifact",
    "score_compression_risk",
]
