"""
S243 — Context engineering.

Context engineering governs how an LLM's context window is assembled
and managed: retrieval-augmented context, compression, windowing, and
the assembly of prompt context. This module models the engineering
posture of a context config and a context assembly, and a composite
context-engineering risk score.

Dependency-free, stdlib-only; deterministic and side-effect free.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


class ContextEngineeringError(Exception):
    """Raised for invalid context-engineering inputs."""


@dataclass(frozen=True)
class ContextConfig:
    """A context configuration with its windowing and assembly posture."""
    config_id: str
    window_budget_set: bool
    compression_configured: bool
    retrieval_augmented: bool
    eviction_policy_set: bool


    def __post_init__(self) -> None:
        if not self.config_id or not self.config_id.strip():
            raise ContextEngineeringError("ContextConfig requires a config_id")


@dataclass(frozen=True)
class ContextAssembly:
    """A context assembly with its content and ordering posture."""
    assembly_id: str
    config: ContextConfig
    relevance_ranked: bool
    instruction_prioritized: bool
    truncated_verified: bool
    recency_applied: bool


    def __post_init__(self) -> None:
        if not self.assembly_id or not self.assembly_id.strip():
            raise ContextEngineeringError("ContextAssembly requires an assembly_id")


@dataclass(frozen=True)
class ContextOperation:
    """A context operation combining a config and an assembly."""
    operation_id: str
    assembly: ContextAssembly
    relevance_verified: bool
    budget_respected: bool


    def __post_init__(self) -> None:
        if not self.operation_id or not self.operation_id.strip():
            raise ContextEngineeringError("ContextOperation requires an operation_id")


@dataclass(frozen=True)
class ContextConfigVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class AssemblyVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class ContextRisk:
    score: float
    level: str
    factors: List[str] = field(default_factory=list)


def check_config(config: ContextConfig) -> ContextConfigVerdict:
    reasons: List[str] = []
    if not config.window_budget_set:
        reasons.append("window-budget-unset")
    if not config.compression_configured:
        reasons.append("compression-unconfigured")
    if not config.retrieval_augmented:
        reasons.append("retrieval-unaugmented")
    if not config.eviction_policy_set:
        reasons.append("eviction-policy-unset")
    return ContextConfigVerdict(not reasons, reasons)


def check_assembly(assembly: ContextAssembly) -> AssemblyVerdict:
    reasons: List[str] = []
    if not assembly.relevance_ranked:
        reasons.append("relevance-unranked")
    if not assembly.instruction_prioritized:
        reasons.append("instruction-unprioritized")
    if not assembly.truncated_verified:
        reasons.append("truncation-unverified")
    if not assembly.recency_applied:
        reasons.append("recency-unapplied")
    return AssemblyVerdict(not reasons, reasons)


def score_context_risk(
    operation: ContextOperation, config_verdict: ContextConfigVerdict,
    assembly_verdict: AssemblyVerdict, context_loss: bool = False,
) -> ContextRisk:
    """Score a context operation's engineering risk (0-100)."""
    score = 0.0
    factors: List[str] = []
    if context_loss:
        score += 30.0
        factors.append("context-loss")
    for reason in config_verdict.reasons:
        score += 20.0
        factors.append(reason)
    for reason in assembly_verdict.reasons:
        score += 20.0
        factors.append(reason)
    if not operation.relevance_verified:
        score += 15.0
        factors.append("relevance-unverified")
    if not operation.budget_respected:
        score += 10.0
        factors.append("budget-exceeded")
    score = min(score, 100.0)
    if score >= 70.0:
        level = "critical"
    elif score >= 40.0:
        level = "high"
    elif score >= 20.0:
        level = "medium"
    else:
        level = "low"
    return ContextRisk(score, level, factors)


__all__ = [
    "ContextConfig",
    "ContextAssembly",
    "ContextOperation",
    "ContextEngineeringError",
    "ContextConfigVerdict",
    "AssemblyVerdict",
    "ContextRisk",
    "check_config",
    "check_assembly",
    "score_context_risk",
]
