"""
S252 — Graph-neural-network engineering.

Graph-neural-network engineering governs models that learn over
graph-structured data: message passing, aggregation, pooling, and
graph-task verification. This module models the engineering posture of
a graph-neural config and a graph run, and a composite
graph-neural risk score.

Dependency-free, stdlib-only; deterministic and side-effect free.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


class GraphNeuralEngineeringError(Exception):
    """Raised for invalid graph-neural-engineering inputs."""


@dataclass(frozen=True)
class GraphNeuralConfig:
    """A graph-neural configuration with its message-passing posture."""
    config_id: str
    message_passing_configured: bool
    aggregation_set: bool
    pooling_configured: bool
    graph_structure_handled: bool


    def __post_init__(self) -> None:
        if not self.config_id or not self.config_id.strip():
            raise GraphNeuralEngineeringError("GraphNeuralConfig requires a config_id")


@dataclass(frozen=True)
class GraphNeuralRun:
    """A graph run with its task and quality posture."""
    run_id: str
    config: GraphNeuralConfig
    task_verified: bool
    message_passing_verified: bool
    over_smoothing_checked: bool


    def __post_init__(self) -> None:
        if not self.run_id or not self.run_id.strip():
            raise GraphNeuralEngineeringError("GraphNeuralRun requires a run_id")


@dataclass(frozen=True)
class GraphNeuralOperation:
    """A graph-neural operation combining a config and a run."""
    operation_id: str
    run: GraphNeuralRun
    node_task_verified: bool
    edge_task_verified: bool


    def __post_init__(self) -> None:
        if not self.operation_id or not self.operation_id.strip():
            raise GraphNeuralEngineeringError("GraphNeuralOperation requires an operation_id")


@dataclass(frozen=True)
class GraphNeuralConfigVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class GraphNeuralRunVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class GraphNeuralRisk:
    score: float
    level: str
    factors: List[str] = field(default_factory=list)


def check_config(config: GraphNeuralConfig) -> GraphNeuralConfigVerdict:
    reasons: List[str] = []
    if not config.message_passing_configured:
        reasons.append("message-passing-unconfigured")
    if not config.aggregation_set:
        reasons.append("aggregation-unset")
    if not config.pooling_configured:
        reasons.append("pooling-unconfigured")
    if not config.graph_structure_handled:
        reasons.append("structure-unhandled")
    return GraphNeuralConfigVerdict(not reasons, reasons)


def check_run(run: GraphNeuralRun) -> GraphNeuralRunVerdict:
    reasons: List[str] = []
    if not run.task_verified:
        reasons.append("task-unverified")
    if not run.message_passing_verified:
        reasons.append("message-passing-unverified")
    if not run.over_smoothing_checked:
        reasons.append("over-smoothing-unchecked")
    return GraphNeuralRunVerdict(not reasons, reasons)


def score_graph_neural_risk(
    operation: GraphNeuralOperation, config_verdict: GraphNeuralConfigVerdict,
    run_verdict: GraphNeuralRunVerdict, failure: bool = False,
) -> GraphNeuralRisk:
    """Score a graph-neural operation's engineering risk (0-100)."""
    score = 0.0
    factors: List[str] = []
    if failure:
        score += 30.0
        factors.append("graph-failure")
    for reason in config_verdict.reasons:
        score += 20.0
        factors.append(reason)
    for reason in run_verdict.reasons:
        score += 20.0
        factors.append(reason)
    if not operation.node_task_verified:
        score += 15.0
        factors.append("node-task-unverified")
    if not operation.edge_task_verified:
        score += 10.0
        factors.append("edge-task-unverified")
    score = min(score, 100.0)
    if score >= 70.0:
        level = "critical"
    elif score >= 40.0:
        level = "high"
    elif score >= 20.0:
        level = "medium"
    else:
        level = "low"
    return GraphNeuralRisk(score, level, factors)


__all__ = [
    "GraphNeuralConfig",
    "GraphNeuralRun",
    "GraphNeuralOperation",
    "GraphNeuralEngineeringError",
    "GraphNeuralConfigVerdict",
    "GraphNeuralRunVerdict",
    "GraphNeuralRisk",
    "check_config",
    "check_run",
    "score_graph_neural_risk",
]
