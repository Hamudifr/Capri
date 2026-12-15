"""
S227 — Agentic-systems engineering.

Agentic systems run a loop of perception, tool use, planning, action,
and reflection to accomplish multi-step goals. This module models the
engineering posture of an agentic operation, the verification surfaces
of a tool schema and an agent loop, and a composite agentic-engineering
risk score.

Dependency-free, stdlib-only; deterministic and side-effect free.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


class AgenticError(Exception):
    """Raised for invalid agentic-engineering inputs."""


@dataclass(frozen=True)
class ToolSchema:
    """A tool schema with its specification and safety posture."""
    schema_id: str
    parameters_declared: bool
    returns_documented: bool
    permissions_scoped: bool
    failure_handled: bool


    def __post_init__(self) -> None:
        if not self.schema_id or not self.schema_id.strip():
            raise AgenticError("ToolSchema requires a schema_id")


@dataclass(frozen=True)
class AgentLoop:
    """An agent loop with its control and reflection posture."""
    loop_id: str
    planning_active: bool
    tool_calling_enabled: bool
    reflection_active: bool
    max_steps_bounded: bool


    def __post_init__(self) -> None:
        if not self.loop_id or not self.loop_id.strip():
            raise AgenticError("AgentLoop requires a loop_id")


@dataclass(frozen=True)
class AgenticOperation:
    """An agentic operation combining a tool schema and a loop."""
    operation_id: str
    tool: ToolSchema
    loop: AgentLoop
    goal_stated: bool
    trajectory_logged: bool


    def __post_init__(self) -> None:
        if not self.operation_id or not self.operation_id.strip():
            raise AgenticError("AgenticOperation requires an operation_id")


@dataclass(frozen=True)
class ToolVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class LoopVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class AgenticRisk:
    score: float
    level: str
    factors: List[str] = field(default_factory=list)


def check_tool(tool: ToolSchema) -> ToolVerdict:
    reasons: List[str] = []
    if not tool.parameters_declared:
        reasons.append("parameters-undeclared")
    if not tool.returns_documented:
        reasons.append("returns-undocumented")
    if not tool.permissions_scoped:
        reasons.append("permissions-unscoped")
    if not tool.failure_handled:
        reasons.append("failure-unhandled")
    return ToolVerdict(not reasons, reasons)


def check_loop(loop: AgentLoop) -> LoopVerdict:
    reasons: List[str] = []
    if not loop.planning_active:
        reasons.append("planning-inactive")
    if not loop.tool_calling_enabled:
        reasons.append("tool-calling-disabled")
    if not loop.reflection_active:
        reasons.append("reflection-inactive")
    if not loop.max_steps_bounded:
        reasons.append("steps-unbounded")
    return LoopVerdict(not reasons, reasons)


def score_agentic_risk(
    operation: AgenticOperation, tool_verdict: ToolVerdict,
    loop_verdict: LoopVerdict, runaway: bool = False,
) -> AgenticRisk:
    """Score an agentic operation's engineering risk (0-100)."""
    score = 0.0
    factors: List[str] = []
    if runaway:
        score += 30.0
        factors.append("agent-runaway")
    for reason in tool_verdict.reasons:
        score += 20.0
        factors.append(reason)
    for reason in loop_verdict.reasons:
        score += 20.0
        factors.append(reason)
    if not operation.goal_stated:
        score += 15.0
        factors.append("goal-unstated")
    if not operation.trajectory_logged:
        score += 10.0
        factors.append("trajectory-unlogged")
    score = min(score, 100.0)
    if score >= 70.0:
        level = "critical"
    elif score >= 40.0:
        level = "high"
    elif score >= 20.0:
        level = "medium"
    else:
        level = "low"
    return AgenticRisk(score, level, factors)


__all__ = [
    "ToolSchema",
    "AgentLoop",
    "AgenticOperation",
    "AgenticError",
    "ToolVerdict",
    "LoopVerdict",
    "AgenticRisk",
    "check_tool",
    "check_loop",
    "score_agentic_risk",
]
