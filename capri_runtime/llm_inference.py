"""
S219 — LLM inference and serving engineering.

Large-language-model inference is governed by sampling configuration,
the serving stack (model loading, KV-cache, batching, quantization),
and per-request routing and budget enforcement. This module models the
engineering posture of an LLM inference operation, the verification
surfaces of sampling config and serving service, and a composite
inference-engineering risk score.

Dependency-free, stdlib-only; deterministic and side-effect free.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


class LlmInferenceError(Exception):
    """Raised for invalid LLM-inference inputs."""


@dataclass(frozen=True)
class SamplingConfig:
    """An LLM sampling configuration with its sanity posture."""
    sampling_id: str
    temperature_valid: bool
    top_p_valid: bool
    max_tokens_positive: bool
    repetition_penalty_valid: bool


    def __post_init__(self) -> None:
        if not self.sampling_id or not self.sampling_id.strip():
            raise LlmInferenceError("SamplingConfig requires a sampling_id")


@dataclass(frozen=True)
class InferenceService:
    """An LLM serving stack with its engineering posture."""
    service_id: str
    model_loaded: bool
    kv_cache_enabled: bool
    batching_enabled: bool
    quantization_enabled: bool


    def __post_init__(self) -> None:
        if not self.service_id or not self.service_id.strip():
            raise LlmInferenceError("InferenceService requires a service_id")


@dataclass(frozen=True)
class InferenceRequest:
    """An LLM inference request combining a config and a service."""
    request_id: str
    sampling: SamplingConfig
    service: InferenceService
    request_routed: bool
    budget_enforced: bool


    def __post_init__(self) -> None:
        if not self.request_id or not self.request_id.strip():
            raise LlmInferenceError("InferenceRequest requires a request_id")


@dataclass(frozen=True)
class SamplingVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class ServiceVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class InferenceRisk:
    score: float
    level: str
    factors: List[str] = field(default_factory=list)


def check_sampling(sampling: SamplingConfig) -> SamplingVerdict:
    reasons: List[str] = []
    if not sampling.temperature_valid:
        reasons.append("temperature-invalid")
    if not sampling.top_p_valid:
        reasons.append("top-p-invalid")
    if not sampling.max_tokens_positive:
        reasons.append("max-tokens-nonpositive")
    if not sampling.repetition_penalty_valid:
        reasons.append("repetition-penalty-invalid")
    return SamplingVerdict(not reasons, reasons)


def check_service(service: InferenceService) -> ServiceVerdict:
    reasons: List[str] = []
    if not service.model_loaded:
        reasons.append("model-not-loaded")
    if not service.kv_cache_enabled:
        reasons.append("kv-cache-disabled")
    if not service.batching_enabled:
        reasons.append("batching-disabled")
    if not service.quantization_enabled:
        reasons.append("quantization-disabled")
    return ServiceVerdict(not reasons, reasons)


def score_inference_risk(
    request: InferenceRequest, sampling_verdict: SamplingVerdict,
    service_verdict: ServiceVerdict, failure: bool = False,
) -> InferenceRisk:
    """Score an LLM inference request's engineering risk (0-100)."""
    score = 0.0
    factors: List[str] = []
    if failure:
        score += 30.0
        factors.append("inference-failure")
    for reason in sampling_verdict.reasons:
        score += 20.0
        factors.append(reason)
    for reason in service_verdict.reasons:
        score += 20.0
        factors.append(reason)
    if not request.request_routed:
        score += 15.0
        factors.append("request-not-routed")
    if not request.budget_enforced:
        score += 10.0
        factors.append("budget-not-enforced")
    score = min(score, 100.0)
    if score >= 70.0:
        level = "critical"
    elif score >= 40.0:
        level = "high"
    elif score >= 20.0:
        level = "medium"
    else:
        level = "low"
    return InferenceRisk(score, level, factors)


__all__ = [
    "SamplingConfig",
    "InferenceService",
    "InferenceRequest",
    "LlmInferenceError",
    "SamplingVerdict",
    "ServiceVerdict",
    "InferenceRisk",
    "check_sampling",
    "check_service",
    "score_inference_risk",
]
