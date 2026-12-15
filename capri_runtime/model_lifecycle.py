"""
S234 — Model lifecycle and MLOps engineering.

Model lifecycle engineering governs the full MLOps journey of a
deployed model: registry, versioning, deployment, rollback, and
monitoring. This module models the engineering posture of a model
registry and a deployment, and a composite model-lifecycle risk
score.

Dependency-free, stdlib-only; deterministic and side-effect free.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


class ModelLifecycleError(Exception):
    """Raised for invalid model-lifecycle-engineering inputs."""


@dataclass(frozen=True)
class ModelRegistry:
    """A model registry with its tracking and versioning posture."""
    registry_id: str
    model_catalogued: bool
    version_tracked: bool
    metadata_complete: bool
    lineage_recorded: bool


    def __post_init__(self) -> None:
        if not self.registry_id or not self.registry_id.strip():
            raise ModelLifecycleError("ModelRegistry requires a registry_id")


@dataclass(frozen=True)
class DeploymentConfig:
    """A deployment configuration with its routing and rollback posture."""
    config_id: str
    deployment_configured: bool
    routing_configured: bool
    rollback_configured: bool
    monitoring_configured: bool


    def __post_init__(self) -> None:
        if not self.config_id or not self.config_id.strip():
            raise ModelLifecycleError("DeploymentConfig requires a config_id")


@dataclass(frozen=True)
class ModelLifecycle:
    """A model lifecycle combining a registry and a deployment config."""
    lifecycle_id: str
    registry: ModelRegistry
    deployment: DeploymentConfig
    promotion_gated: bool
    deprecation_planned: bool


    def __post_init__(self) -> None:
        if not self.lifecycle_id or not self.lifecycle_id.strip():
            raise ModelLifecycleError("ModelLifecycle requires a lifecycle_id")


@dataclass(frozen=True)
class RegistryVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class DeploymentVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class LifecycleRisk:
    score: float
    level: str
    factors: List[str] = field(default_factory=list)


def check_registry(registry: ModelRegistry) -> RegistryVerdict:
    reasons: List[str] = []
    if not registry.model_catalogued:
        reasons.append("model-uncatalogued")
    if not registry.version_tracked:
        reasons.append("version-untracked")
    if not registry.metadata_complete:
        reasons.append("metadata-incomplete")
    if not registry.lineage_recorded:
        reasons.append("lineage-unrecorded")
    return RegistryVerdict(not reasons, reasons)


def check_deployment(deployment: DeploymentConfig) -> DeploymentVerdict:
    reasons: List[str] = []
    if not deployment.deployment_configured:
        reasons.append("deployment-unconfigured")
    if not deployment.routing_configured:
        reasons.append("routing-unconfigured")
    if not deployment.rollback_configured:
        reasons.append("rollback-unconfigured")
    if not deployment.monitoring_configured:
        reasons.append("monitoring-unconfigured")
    return DeploymentVerdict(not reasons, reasons)


def score_lifecycle_risk(
    lifecycle: ModelLifecycle, registry_verdict: RegistryVerdict,
    deployment_verdict: DeploymentVerdict, failed_deployment: bool = False,
) -> LifecycleRisk:
    """Score a model-lifecycle engineering risk (0-100)."""
    score = 0.0
    factors: List[str] = []
    if failed_deployment:
        score += 30.0
        factors.append("failed-deployment")
    for reason in registry_verdict.reasons:
        score += 20.0
        factors.append(reason)
    for reason in deployment_verdict.reasons:
        score += 20.0
        factors.append(reason)
    if not lifecycle.promotion_gated:
        score += 15.0
        factors.append("promotion-ungated")
    if not lifecycle.deprecation_planned:
        score += 10.0
        factors.append("deprecation-unplanned")
    score = min(score, 100.0)
    if score >= 70.0:
        level = "critical"
    elif score >= 40.0:
        level = "high"
    elif score >= 20.0:
        level = "medium"
    else:
        level = "low"
    return LifecycleRisk(score, level, factors)


__all__ = [
    "ModelRegistry",
    "DeploymentConfig",
    "ModelLifecycle",
    "ModelLifecycleError",
    "RegistryVerdict",
    "DeploymentVerdict",
    "LifecycleRisk",
    "check_registry",
    "check_deployment",
    "score_lifecycle_risk",
]
