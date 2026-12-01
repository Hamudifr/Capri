"""Agent comparison harness — head-to-head agent scoring, made deterministic.

ECC's ``agent-eval`` skill compares coding agents head-to-head on reproducible
tasks, collecting **pass rate, cost, time, and consistency** rather than
relying on impressions. Each agent runs a task several times (in isolation);
the metrics say which agent to pick.

This module turns that comparison into a deterministic, count-backed
aggregation. An :class:`AgentRun` is one agent's single run of one task
(pass/fail, cost, wall-clock time). ``score_task`` aggregates the runs for one
(agent, task) pair into a pass rate and average cost/time. ``summarize`` rolls
those up per agent across tasks; ``consistency`` is the fraction of tasks an
agent passed *every* run on (the "3/3 = 100%" reliability signal).
``compare`` ranks agents by pass rate, then consistency, then cost.

This is selection made measurable: a data-backed agent choice, never a vibe.
Deterministic, offline, stdlib-only.
"""
from __future__ import annotations

from dataclasses import dataclass

from capri_core.validation import contains_surrogate


class AgentComparisonError(ValueError):
    """Agent comparison input violates the bounded contract."""


def _id(value, field, maximum):
    if type(value) is not str or not value.strip() or len(value) > maximum:
        raise AgentComparisonError(f"{field} is invalid")
    if contains_surrogate(value):
        raise AgentComparisonError(f"{field} contains invalid Unicode")
    return value


@dataclass(frozen=True, slots=True)
class AgentRun:
    """One agent's single run of one task."""

    agent: str
    task: str
    passed: bool
    cost: float
    time_seconds: float
    run_index: int

    def __post_init__(self) -> None:
        _id(self.agent, "agent", 128)
        _id(self.task, "task", 128)
        if type(self.passed) is not bool:
            raise AgentComparisonError("passed must be a boolean")
        if isinstance(self.cost, bool) or not isinstance(self.cost, (int, float)) or self.cost < 0:
            raise AgentComparisonError("cost must be a non-negative number")
        if isinstance(self.time_seconds, bool) or not isinstance(self.time_seconds, (int, float)) \
                or self.time_seconds < 0:
            raise AgentComparisonError("time_seconds must be a non-negative number")
        if isinstance(self.run_index, bool) or not isinstance(self.run_index, int) \
                or self.run_index < 1:
            raise AgentComparisonError("run_index must be a positive integer")


@dataclass(frozen=True, slots=True)
class AgentTaskScore:
    """Aggregated runs for one (agent, task) pair."""

    agent: str
    task: str
    runs: int
    passed_runs: int
    pass_rate: float
    avg_cost: float
    avg_time: float

    def __post_init__(self) -> None:
        _id(self.agent, "agent", 128)
        _id(self.task, "task", 128)
        if isinstance(self.runs, bool) or not isinstance(self.runs, int) or self.runs < 1:
            raise AgentComparisonError("runs must be a positive integer")
        if isinstance(self.passed_runs, bool) or not isinstance(self.passed_runs, int) \
                or not 0 <= self.passed_runs <= self.runs:
            raise AgentComparisonError("passed_runs must be between 0 and runs")
        if isinstance(self.pass_rate, bool) or not isinstance(self.pass_rate, float) \
                or not 0.0 <= self.pass_rate <= 1.0:
            raise AgentComparisonError("pass_rate must be a float in [0, 1]")
        if isinstance(self.avg_cost, bool) or not isinstance(self.avg_cost, (int, float)) or self.avg_cost < 0:
            raise AgentComparisonError("avg_cost must be a non-negative number")
        if isinstance(self.avg_time, bool) or not isinstance(self.avg_time, (int, float)) or self.avg_time < 0:
            raise AgentComparisonError("avg_time must be a non-negative number")


@dataclass(frozen=True, slots=True)
class AgentSummary:
    """An agent's rolled-up comparison across all its tasks."""

    agent: str
    tasks: int
    total_runs: int
    pass_rate: float
    consistency: float
    avg_cost: float
    avg_time: float

    def __post_init__(self) -> None:
        _id(self.agent, "agent", 128)
        if isinstance(self.tasks, bool) or not isinstance(self.tasks, int) or self.tasks < 1:
            raise AgentComparisonError("tasks must be a positive integer")
        if isinstance(self.total_runs, bool) or not isinstance(self.total_runs, int) or self.total_runs < 1:
            raise AgentComparisonError("total_runs must be a positive integer")
        if isinstance(self.pass_rate, bool) or not isinstance(self.pass_rate, float) \
                or not 0.0 <= self.pass_rate <= 1.0:
            raise AgentComparisonError("pass_rate must be a float in [0, 1]")
        if isinstance(self.consistency, bool) or not isinstance(self.consistency, float) \
                or not 0.0 <= self.consistency <= 1.0:
            raise AgentComparisonError("consistency must be a float in [0, 1]")
        if isinstance(self.avg_cost, bool) or not isinstance(self.avg_cost, (int, float)) or self.avg_cost < 0:
            raise AgentComparisonError("avg_cost must be a non-negative number")
        if isinstance(self.avg_time, bool) or not isinstance(self.avg_time, (int, float)) or self.avg_time < 0:
            raise AgentComparisonError("avg_time must be a non-negative number")


def score_task(runs) -> AgentTaskScore:
    """Aggregate ``runs`` (all for one agent+task) into a task score."""
    if type(runs) is not tuple or not runs or any(type(r) is not AgentRun for r in runs):
        raise AgentComparisonError("runs must be a non-empty tuple of AgentRun")
    agent = runs[0].agent
    task = runs[0].task
    if any(r.agent != agent or r.task != task for r in runs):
        raise AgentComparisonError("all runs must share one agent and one task")
    total = len(runs)
    passed = sum(1 for r in runs if r.passed)
    return AgentTaskScore(
        agent, task, total, passed,
        passed / total,
        sum(r.cost for r in runs) / total,
        sum(r.time_seconds for r in runs) / total,
    )


def summarize(task_scores) -> AgentSummary:
    """Roll up one agent's task scores into a summary."""
    if type(task_scores) is not tuple or not task_scores \
            or any(type(s) is not AgentTaskScore for s in task_scores):
        raise AgentComparisonError("task_scores must be a non-empty tuple of AgentTaskScore")
    agent = task_scores[0].agent
    if any(s.agent != agent for s in task_scores):
        raise AgentComparisonError("all task scores must share one agent")
    total_runs = sum(s.runs for s in task_scores)
    total_passed = sum(s.passed_runs for s in task_scores)
    consistent = sum(1 for s in task_scores if s.pass_rate == 1.0)
    return AgentSummary(
        agent,
        len(task_scores),
        total_runs,
        total_passed / total_runs,
        consistent / len(task_scores),
        sum(s.avg_cost * s.runs for s in task_scores) / total_runs,
        sum(s.avg_time * s.runs for s in task_scores) / total_runs,
    )


def compare(runs) -> tuple:
    """Rank agents from a tuple of :class:`AgentRun`.

    Returns one :class:`AgentSummary` per agent, ordered by pass rate desc,
    then consistency desc, then average cost asc.
    """
    if type(runs) is not tuple or any(type(r) is not AgentRun for r in runs):
        raise AgentComparisonError("runs must be a tuple of AgentRun")
    by_agent: dict = {}
    for r in runs:
        by_agent.setdefault(r.agent, []).append(r)
    summaries = []
    for agent_runs in by_agent.values():
        by_task: dict = {}
        for r in agent_runs:
            by_task.setdefault(r.task, []).append(r)
        task_scores = tuple(score_task(tuple(t)) for t in by_task.values())
        summaries.append(summarize(task_scores))
    summaries.sort(key=lambda s: (-s.pass_rate, -s.consistency, s.avg_cost))
    return tuple(summaries)
