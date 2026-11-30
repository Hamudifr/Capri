"""
S244 — Mixture-of-experts engineering.

Mixture-of-experts engineering governs sparse models that route
inputs to specialized expert sub-networks: routing design, expert
capacity, load balancing, and expert training. This module models the
engineering posture of an MoE config and an MoE run, and a composite
mixture-of-experts risk score.

Dependency-free, stdlib-only; deterministic and side-effect free.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


class MixtureOfExpertsError(Exception):
    """Raised for invalid mixture-of-experts-engineering inputs."""


@dataclass(frozen=True)
class MoeConfig:
    """An MoE configuration with its routing and capacity posture."""
    config_id: str
    num_experts_set: bool
    routing_designed: bool
    expert_capacity_set: bool
    load_balancing_configured: bool


    def __post_init__(self) -> None:
        if not self.config_id or not self.config_id.strip():
            raise MixtureOfExpertsError("MoeConfig requires a config_id")


@dataclass(frozen=True)
class MoeRun:
    """An MoE run with its routing and balance measurement posture."""
    run_id: str
    config: MoeConfig
    routing_verified: bool
    balance_measured: bool
    capacity_verified: bool


    def __post_init__(self) -> None:
        if not self.run_id or not self.run_id.strip():
            raise MixtureOfExpertsError("MoeRun requires a run_id")


@dataclass(frozen=True)
class MoeOperation:
    """An MoE operation combining a config and a run."""
    operation_id: str
    run: MoeRun
    expert_utilization_checked: bool
    collapse_guarded: bool


    def __post_init__(self) -> None:
        if not self.operation_id or not self.operation_id.strip():
            raise MixtureOfExpertsError("MoeOperation requires an operation_id")


@dataclass(frozen=True)
class MoeConfigVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class MoeRunVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class MoeRisk:
    score: float
    level: str
    factors: List[str] = field(default_factory=list)


def check_config(config: MoeConfig) -> MoeConfigVerdict:
    reasons: List[str] = []
    if not config.num_experts_set:
        reasons.append("expert-count-unset")
    if not config.routing_designed:
        reasons.append("routing-undesigned")
    if not config.expert_capacity_set:
        reasons.append("expert-capacity-unset")
    if not config.load_balancing_configured:
        reasons.append("load-balancing-unconfigured")
    return MoeConfigVerdict(not reasons, reasons)


def check_run(run: MoeRun) -> MoeRunVerdict:
    reasons: List[str] = []
    if not run.routing_verified:
        reasons.append("routing-unverified")
    if not run.balance_measured:
        reasons.append("balance-unmeasured")
    if not run.capacity_verified:
        reasons.append("capacity-unverified")
    return MoeRunVerdict(not reasons, reasons)


def score_moe_risk(
    operation: MoeOperation, config_verdict: MoeConfigVerdict,
    run_verdict: MoeRunVerdict, imbalance: bool = False,
) -> MoeRisk:
    """Score a mixture-of-experts operation's engineering risk (0-100)."""
    score = 0.0
    factors: List[str] = []
    if imbalance:
        score += 30.0
        factors.append("expert-imbalance")
    for reason in config_verdict.reasons:
        score += 20.0
        factors.append(reason)
    for reason in run_verdict.reasons:
        score += 20.0
        factors.append(reason)
    if not operation.expert_utilization_checked:
        score += 15.0
        factors.append("utilization-unchecked")
    if not operation.collapse_guarded:
        score += 10.0
        factors.append("collapse-unguarded")
    score = min(score, 100.0)
    if score >= 70.0:
        level = "critical"
    elif score >= 40.0:
        level = "high"
    elif score >= 20.0:
        level = "medium"
    else:
        level = "low"
    return MoeRisk(score, level, factors)


__all__ = [
    "MoeConfig",
    "MoeRun",
    "MoeOperation",
    "MixtureOfExpertsError",
    "MoeConfigVerdict",
    "MoeRunVerdict",
    "MoeRisk",
    "check_config",
    "check_run",
    "score_moe_risk",
]
