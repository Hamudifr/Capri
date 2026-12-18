"""
S259 — Planning engineering.

Planning engineering governs autonomous planners: goal decomposition,
action space definition, search strategy, and plan validation with
replanning. This module models the engineering posture of a planner
config and a planner run, and a composite planning risk score.

Dependency-free, stdlib-only; deterministic and side-effect free.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


class PlanningEngineeringError(Exception):
    """Raised for invalid planning-engineering inputs."""


@dataclass(frozen=True)
class PlannerConfig:
    """A planner configuration with its search and validation posture."""
    config_id: str
    goal_decomposed: bool
    action_space_defined: bool
    search_strategy_set: bool
    plan_validation_configured: bool


    def __post_init__(self) -> None:
        if not self.config_id or not self.config_id.strip():
            raise PlanningEngineeringError("PlannerConfig requires a config_id")


@dataclass(frozen=True)
class PlannerRun:
    """A planner run with its generation and validation posture."""
    run_id: str
    config: PlannerConfig
    plan_generated: bool
    plan_validated: bool
    replanning_checked: bool


    def __post_init__(self) -> None:
        if not self.run_id or not self.run_id.strip():
            raise PlanningEngineeringError("PlannerRun requires a run_id")


@dataclass(frozen=True)
class PlannerOperation:
    """A planner operation combining a config and a planner run."""
    operation_id: str
    run: PlannerRun
    goal_verified: bool
    cost_bounded: bool


    def __post_init__(self) -> None:
        if not self.operation_id or not self.operation_id.strip():
            raise PlanningEngineeringError("PlannerOperation requires an operation_id")


@dataclass(frozen=True)
class PlanningConfigVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class PlanningRunVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class PlanningRisk:
    score: float
    level: str
    factors: List[str] = field(default_factory=list)


def check_config(config: PlannerConfig) -> PlanningConfigVerdict:
    reasons: List[str] = []
    if not config.goal_decomposed:
        reasons.append("goal-undecomposed")
    if not config.action_space_defined:
        reasons.append("actions-undefined")
    if not config.search_strategy_set:
        reasons.append("search-unset")
    if not config.plan_validation_configured:
        reasons.append("validation-unconfigured")
    return PlanningConfigVerdict(not reasons, reasons)


def check_run(run: PlannerRun) -> PlanningRunVerdict:
    reasons: List[str] = []
    if not run.plan_generated:
        reasons.append("plan-ungenerated")
    if not run.plan_validated:
        reasons.append("plan-unvalidated")
    if not run.replanning_checked:
        reasons.append("replanning-unchecked")
    return PlanningRunVerdict(not reasons, reasons)


def score_planning_risk(
    operation: PlannerOperation, config_verdict: PlanningConfigVerdict,
    run_verdict: PlanningRunVerdict, plan_failure: bool = False,
) -> PlanningRisk:
    """Score a planner operation's engineering risk (0-100)."""
    score = 0.0
    factors: List[str] = []
    if plan_failure:
        score += 30.0
        factors.append("plan-failure")
    for reason in config_verdict.reasons:
        score += 20.0
        factors.append(reason)
    for reason in run_verdict.reasons:
        score += 20.0
        factors.append(reason)
    if not operation.goal_verified:
        score += 15.0
        factors.append("goal-unverified")
    if not operation.cost_bounded:
        score += 10.0
        factors.append("cost-unbounded")
    score = min(score, 100.0)
    if score >= 70.0:
        level = "critical"
    elif score >= 40.0:
        level = "high"
    elif score >= 20.0:
        level = "medium"
    else:
        level = "low"
    return PlanningRisk(score, level, factors)


__all__ = [
    "PlannerConfig",
    "PlannerRun",
    "PlannerOperation",
    "PlanningEngineeringError",
    "PlanningConfigVerdict",
    "PlanningRunVerdict",
    "PlanningRisk",
    "check_config",
    "check_run",
    "score_planning_risk",
]
