"""S163: AI/ML model security.

Encodes the model-security object model: model deployments, training
data poisoning signals, membership-inference / model-extraction
attack posture, prompt-injection guardrails, jailbreak exposure,
and AI-model risk scoring.

Dependency-free (stdlib only).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Tuple

__all__ = [
    "ModelDeployment",
    "TrainingDataSet",
    "AttackProbe",
    "ModelSecurityError",
    "PoisoningVerdict",
    "PrivacyVerdict",
    "PromptGuardVerdict",
    "AIModelRisk",
    "check_poisoning",
    "check_model_privacy",
    "check_prompt_guard",
    "score_ai_model_risk",
]


class ModelSecurityError(ValueError):
    """Raised on invalid AI-model-security model input."""


@dataclass(frozen=True)
class ModelDeployment:
    model_id: str
    version: str
    public_facing: bool
    fine_tuned_on_user_data: bool = False
    has_output_filter: bool = True

    def __post_init__(self) -> None:
        if not self.model_id:
            raise ModelSecurityError("model_id is required")
        if not self.version:
            raise ModelSecurityError("version is required")


@dataclass(frozen=True)
class TrainingDataSet:
    dataset_id: str
    size: int
    provenance_verified: bool
    curation_reviewed: bool


@dataclass(frozen=True)
class AttackProbe:
    probe_id: str
    kind: str
    succeeded: bool

    def __post_init__(self) -> None:
        if self.kind not in ("membership-inference",
                             "model-extraction", "jailbreak",
                             "prompt-injection", "inversion"):
            raise ModelSecurityError("invalid attack probe kind")


@dataclass(frozen=True)
class PoisoningVerdict:
    safe: bool
    reasons: Tuple[str, ...] = ()


@dataclass(frozen=True)
class PrivacyVerdict:
    protected: bool
    reasons: Tuple[str, ...] = ()


@dataclass(frozen=True)
class PromptGuardVerdict:
    safe: bool
    reasons: Tuple[str, ...] = ()


@dataclass(frozen=True)
class AIModelRisk:
    score: float
    level: str
    factors: Tuple[str, ...] = ()


def check_poisoning(dataset: TrainingDataSet,
                   anomalous_fraction: float = 0.0) -> PoisoningVerdict:
    """Check training-data poisoning posture: provenance, curation,
    and anomaly rate."""
    reasons: List[str] = []
    if not dataset.provenance_verified:
        reasons.append("training-provenance-unverified")
    if not dataset.curation_reviewed:
        reasons.append("training-curation-not-reviewed")
    if anomalous_fraction >= 0.05:
        reasons.append("training-anomaly-rate-high")
    if dataset.size < 10:
        reasons.append("training-dataset-tiny")
    return PoisoningVerdict(safe=not reasons, reasons=tuple(reasons))


def check_model_privacy(deployment: ModelDeployment,
                        probes: Tuple[AttackProbe, ...]) -> PrivacyVerdict:
    """Check model privacy against attack probes and data posture."""
    reasons: List[str] = []
    for probe in probes:
        if probe.succeeded:
            reasons.append(f"attack-succeeded:{probe.kind}")
    if deployment.fine_tuned_on_user_data and \
            any(p.succeeded for p in probes):
        reasons.append("user-data-leakage-confirmed")
    return PrivacyVerdict(protected=not reasons, reasons=tuple(reasons))


def check_prompt_guard(deployment: ModelDeployment,
                       injection_blocked: bool,
                       jailbreak_blocked: bool) -> PromptGuardVerdict:
    """Check prompt-injection and jailbreak guardrail posture."""
    reasons: List[str] = []
    if not deployment.has_output_filter:
        reasons.append("no-output-filter")
    if not injection_blocked:
        reasons.append("prompt-injection-not-blocked")
    if not jailbreak_blocked:
        reasons.append("jailbreak-not-blocked")
    return PromptGuardVerdict(safe=not reasons, reasons=tuple(reasons))


def score_ai_model_risk(deployment: ModelDeployment,
                        poisoning: PoisoningVerdict,
                        privacy: PrivacyVerdict,
                        prompt_guard: PromptGuardVerdict) -> AIModelRisk:
    """Score AI-model risk from deployment, poisoning, privacy, and
    prompt-guard posture."""
    score = 0.0
    factors: List[str] = []
    if not privacy.protected:
        score += 30.0
        factors.extend(privacy.reasons)
    if not prompt_guard.safe:
        score += 25.0
        factors.extend(prompt_guard.reasons)
    if not poisoning.safe:
        score += 25.0
        factors.extend(poisoning.reasons)
    if deployment.public_facing and not prompt_guard.safe:
        score += 10.0
        factors.append("public-facing-unguarded")
    if deployment.public_facing and not privacy.protected:
        score += 10.0
        factors.append("public-facing-unprotected")
    score = min(score, 100.0)
    if score >= 70:
        level = "critical"
    elif score >= 40:
        level = "high"
    elif score >= 20:
        level = "medium"
    else:
        level = "low"
    return AIModelRisk(score, level, tuple(factors))
