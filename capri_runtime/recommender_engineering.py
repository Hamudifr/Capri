"""
S264 — Recommender engineering.

Recommender engineering governs recommendation systems: candidate
generation, ranking models, the user-feedback loop, and cold-start
handling. This module models the engineering posture of a recommender
config and a recommender run, and a composite recommender risk score.

Dependency-free, stdlib-only; deterministic and side-effect free.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


class RecommenderEngineeringError(Exception):
    """Raised for invalid recommender-engineering inputs."""


@dataclass(frozen=True)
class RecommenderConfig:
    """A recommender configuration with its pipeline posture."""
    config_id: str
    candidate_generation_configured: bool
    ranking_model_selected: bool
    feedback_loop_configured: bool
    cold_start_handling_configured: bool


    def __post_init__(self) -> None:
        if not self.config_id or not self.config_id.strip():
            raise RecommenderEngineeringError("RecommenderConfig requires a config_id")


@dataclass(frozen=True)
class RecommenderRun:
    """A recommender run with its output and quality posture."""
    run_id: str
    config: RecommenderConfig
    recommendations_verified: bool
    ranking_quality_checked: bool
    feedback_checked: bool


    def __post_init__(self) -> None:
        if not self.run_id or not self.run_id.strip():
            raise RecommenderEngineeringError("RecommenderRun requires a run_id")


@dataclass(frozen=True)
class RecommenderOperation:
    """A recommender operation combining a config and a recommender run."""
    operation_id: str
    run: RecommenderRun
    diversity_checked: bool
    bias_checked: bool


    def __post_init__(self) -> None:
        if not self.operation_id or not self.operation_id.strip():
            raise RecommenderEngineeringError("RecommenderOperation requires an operation_id")


@dataclass(frozen=True)
class RecommenderConfigVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class RecommenderRunVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class RecommenderRisk:
    score: float
    level: str
    factors: List[str] = field(default_factory=list)


def check_config(config: RecommenderConfig) -> RecommenderConfigVerdict:
    reasons: List[str] = []
    if not config.candidate_generation_configured:
        reasons.append("generation-unconfigured")
    if not config.ranking_model_selected:
        reasons.append("ranking-unselected")
    if not config.feedback_loop_configured:
        reasons.append("feedback-unconfigured")
    if not config.cold_start_handling_configured:
        reasons.append("cold-start-unconfigured")
    return RecommenderConfigVerdict(not reasons, reasons)


def check_run(run: RecommenderRun) -> RecommenderRunVerdict:
    reasons: List[str] = []
    if not run.recommendations_verified:
        reasons.append("recommendations-unverified")
    if not run.ranking_quality_checked:
        reasons.append("quality-unchecked")
    if not run.feedback_checked:
        reasons.append("feedback-unchecked")
    return RecommenderRunVerdict(not reasons, reasons)


def score_recommender_risk(
    operation: RecommenderOperation, config_verdict: RecommenderConfigVerdict,
    run_verdict: RecommenderRunVerdict, recommendation_failure: bool = False,
) -> RecommenderRisk:
    """Score a recommender operation's engineering risk (0-100)."""
    score = 0.0
    factors: List[str] = []
    if recommendation_failure:
        score += 30.0
        factors.append("recommendation-failure")
    for reason in config_verdict.reasons:
        score += 20.0
        factors.append(reason)
    for reason in run_verdict.reasons:
        score += 20.0
        factors.append(reason)
    if not operation.diversity_checked:
        score += 15.0
        factors.append("diversity-unchecked")
    if not operation.bias_checked:
        score += 10.0
        factors.append("bias-unchecked")
    score = min(score, 100.0)
    if score >= 70.0:
        level = "critical"
    elif score >= 40.0:
        level = "high"
    elif score >= 20.0:
        level = "medium"
    else:
        level = "low"
    return RecommenderRisk(score, level, factors)


__all__ = [
    "RecommenderConfig",
    "RecommenderRun",
    "RecommenderOperation",
    "RecommenderEngineeringError",
    "RecommenderConfigVerdict",
    "RecommenderRunVerdict",
    "RecommenderRisk",
    "check_config",
    "check_run",
    "score_recommender_risk",
]
