"""Agent Eval patterns core (S471).

Deterministic, stdlib-only model of ECC's `agent-eval` skill: a
lightweight CLI for comparing coding agents head-to-head on
reproducible tasks with pass rate, cost, time, and consistency
metrics. The adoptable deterministic core is the **classification,
idiom selection, anti-pattern detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> eval area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (no pinned commit, no deterministic judge, too few
  trials, no cost tracking, worktree isolation missing);
* ``AgentEvalReview`` / ``review_agent_eval_code(code)`` -> a
  deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_TASKS", "AREA_METRICS", "AREA_JUDGE", "AREA_ISOLATION",
    "AREA_COMPARE", "AREA_REPORT", "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "AgentEvalReview", "review_agent_eval_code", "format_review",
"agent_eval_patterns_task_definitions_decision", "agent_eval_patterns_metrics_collected_decision", "agent_eval_patterns_judge_types_decision", "agent_eval_patterns_worktree_isolation_decision", "agent_eval_patterns_comparison_runs_decision", "agent_eval_patterns_report_output_decision", "agent_eval_patterns_anti_no_pinned_commit_decision", "agent_eval_patterns_anti_no_deterministic_judge_decision", "agent_eval_patterns_anti_too_few_trials_decision", "agent_eval_patterns_anti_no_cost_tracking_decision", "agent_eval_patterns_anti_no_worktree_isolation_decision", "agent_eval_patterns_anti_no_report_format_decision", ]

AREA_TASKS = "task_definitions"
AREA_METRICS = "metrics_collected"
AREA_JUDGE = "judge_types"
AREA_ISOLATION = "worktree_isolation"
AREA_COMPARE = "comparison_runs"
AREA_REPORT = "report_output"

PATTERN_AREAS: Dict[str, str] = {
    AREA_TASKS: "YAML task definitions specifying prompt, files, and judge",
    AREA_METRICS: "Pass rate, cost, time, and consistency metrics",
    AREA_JUDGE: "Code-based, pattern-based, and model-based judges",
    AREA_ISOLATION: "Git worktree isolation for reproducible agent runs",
    AREA_COMPARE: "Head-to-head agent runs and trial counts",
    AREA_REPORT: "Comparison report generation and format",
}

IDIOMS: Dict[str, str] = {
    AREA_TASKS: "Declarative YAML task with prompt, files, judge, and pinned commit",
    AREA_METRICS: "Track pass rate, cost, time, and consistency per agent",
    AREA_JUDGE: "Include at least one deterministic judge (tests, build) per task",
    AREA_ISOLATION: "Give each agent run its own git worktree for isolation",
    AREA_COMPARE: "Run at least 3 trials per agent to capture variance",
    AREA_REPORT: "Generate a table comparison of agents across tasks",
}


def _no_pinned_commit(code: str) -> bool:
    return bool(re.search(r"(?i)(commit|reproduc|task.?yaml|repo\s*:)", code)) and bool(
        re.search(r"(?i)(task|yaml|repo)", code)
    ) and not bool(re.search(r"(?i)(commit\s*:\s*['\"]?[0-9a-f]{7}|pinned|abc1234)", code))


def _no_deterministic_judge(code: str) -> bool:
    return bool(re.search(r"(?i)(judge|pytest|grep|npm run|command)", code)) and bool(
        re.search(r"(?i)(judge|test|check)", code)
    ) and not bool(re.search(r"(?i)(type\s*:\s*(pytest|grep|command)|deterministic)", code))


def _too_few_trials(code: str) -> bool:
    return bool(re.search(r"(?i)(runs\s*[:=]|trials|trial|repeat)", code)) and bool(
        re.search(r"(?i)(run|trial)", code)
    ) and not bool(re.search(r"(?i)(runs\s*[:=]\s*[3-9]|trials\s*[:=]\s*[3-9]|3.?trial|3.?run)", code))


def _no_cost_tracking(code: str) -> bool:
    return bool(re.search(r"(?i)(agent|compare|metric|run)", code)) and bool(
        re.search(r"(?i)(pass.?rate|time|consistency)", code)
    ) and not bool(re.search(r"(?i)(cost|spend|price)", code))


def _no_worktree_isolation(code: str) -> bool:
    return bool(re.search(r"(?i)(agent|run|worktree|checkout)", code)) and bool(
        re.search(r"(?i)(same.?repo|shared|current.?dir|in.?place)", code)
    ) and not bool(re.search(r"(?i)(worktree|isolat|fresh|separate)", code))


def _no_report_format(code: str) -> bool:
    return bool(re.search(r"(?i)(report|compare|table|output)", code)) and bool(
        re.search(r"(?i)(agent.eval|compare)", code)
    ) and not bool(re.search(r"(?i)(table|format|report\s*--)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "no_pinned_commit": "Task definition does not pin a commit for reproducibility",
    "no_deterministic_judge": "No deterministic judge (tests/build) alongside any LLM judge",
    "too_few_trials": "Fewer than 3 trials per agent, ignoring variance",
    "no_cost_tracking": "Pass rate tracked without cost",
    "no_worktree_isolation": "Agent runs share a working tree instead of isolated worktrees",
    "no_report_format": "No comparison report/table generated",
}
_ANTI_CHECKS = {
    "no_pinned_commit": _no_pinned_commit,
    "no_deterministic_judge": _no_deterministic_judge,
    "too_few_trials": _too_few_trials,
    "no_cost_tracking": _no_cost_tracking,
    "no_worktree_isolation": _no_worktree_isolation,
    "no_report_format": _no_report_format,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_TASKS: ("task definition", "yaml task", "task yaml", "prompt"),
        AREA_METRICS: ("pass rate", "cost", "time", "consistency", "metrics"),
        AREA_JUDGE: ("judge", "pytest", "grep", "llm judge", "command"),
        AREA_ISOLATION: ("worktree", "isolation", "checkout", "separate"),
        AREA_COMPARE: ("compare", "head-to-head", "run", "trial"),
        AREA_REPORT: ("report", "table", "output format", "comparison"),
    }
    for area in (AREA_TASKS, AREA_METRICS, AREA_JUDGE, AREA_ISOLATION, AREA_COMPARE, AREA_REPORT):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_TASKS


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_TASKS])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


def agent_eval_patterns_task_definitions_decision(ok: bool) -> dict:
    """Decide the task_definitions decision.

    Grounded in the agent_eval_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"task_definitions": bool, "reason": str}``.
    """
    if ok:
        return {"task_definitions": True, "reason": "Declarative YAML task with prompt, files, judge, and pinned commit"}
    return {"task_definitions": False, "reason": "the task_definitions idiom is not satisfied"}
def agent_eval_patterns_metrics_collected_decision(ok: bool) -> dict:
    """Decide the metrics_collected decision.

    Grounded in the agent_eval_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"metrics_collected": bool, "reason": str}``.
    """
    if ok:
        return {"metrics_collected": True, "reason": "Track pass rate, cost, time, and consistency per agent"}
    return {"metrics_collected": False, "reason": "the metrics_collected idiom is not satisfied"}
def agent_eval_patterns_judge_types_decision(ok: bool) -> dict:
    """Decide the judge_types decision.

    Grounded in the agent_eval_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"judge_types": bool, "reason": str}``.
    """
    if ok:
        return {"judge_types": True, "reason": "Include at least one deterministic judge (tests, build) per task"}
    return {"judge_types": False, "reason": "the judge_types idiom is not satisfied"}
def agent_eval_patterns_worktree_isolation_decision(ok: bool) -> dict:
    """Decide the worktree_isolation decision.

    Grounded in the agent_eval_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"worktree_isolation": bool, "reason": str}``.
    """
    if ok:
        return {"worktree_isolation": True, "reason": "Give each agent run its own git worktree for isolation"}
    return {"worktree_isolation": False, "reason": "the worktree_isolation idiom is not satisfied"}
def agent_eval_patterns_comparison_runs_decision(ok: bool) -> dict:
    """Decide the comparison_runs decision.

    Grounded in the agent_eval_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"comparison_runs": bool, "reason": str}``.
    """
    if ok:
        return {"comparison_runs": True, "reason": "Run at least 3 trials per agent to capture variance"}
    return {"comparison_runs": False, "reason": "the comparison_runs idiom is not satisfied"}
def agent_eval_patterns_report_output_decision(ok: bool) -> dict:
    """Decide the report_output decision.

    Grounded in the agent_eval_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"report_output": bool, "reason": str}``.
    """
    if ok:
        return {"report_output": True, "reason": "Generate a table comparison of agents across tasks"}
    return {"report_output": False, "reason": "the report_output idiom is not satisfied"}
def agent_eval_patterns_anti_no_pinned_commit_decision(clean: bool) -> dict:
    """Decide the agent_eval_patterns anti-no_pinned_commit decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Task definition does not pin a commit for reproducibility"}
    return {"clean": False, "reason": "anti-pattern present: Task definition does not pin a commit for reproducibility"}
def agent_eval_patterns_anti_no_deterministic_judge_decision(clean: bool) -> dict:
    """Decide the agent_eval_patterns anti-no_deterministic_judge decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: No deterministic judge (tests/build) alongside any LLM judge"}
    return {"clean": False, "reason": "anti-pattern present: No deterministic judge (tests/build) alongside any LLM judge"}
def agent_eval_patterns_anti_too_few_trials_decision(clean: bool) -> dict:
    """Decide the agent_eval_patterns anti-too_few_trials decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Fewer than 3 trials per agent, ignoring variance"}
    return {"clean": False, "reason": "anti-pattern present: Fewer than 3 trials per agent, ignoring variance"}
def agent_eval_patterns_anti_no_cost_tracking_decision(clean: bool) -> dict:
    """Decide the agent_eval_patterns anti-no_cost_tracking decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Pass rate tracked without cost"}
    return {"clean": False, "reason": "anti-pattern present: Pass rate tracked without cost"}
def agent_eval_patterns_anti_no_worktree_isolation_decision(clean: bool) -> dict:
    """Decide the agent_eval_patterns anti-no_worktree_isolation decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Agent runs share a working tree instead of isolated worktrees"}
    return {"clean": False, "reason": "anti-pattern present: Agent runs share a working tree instead of isolated worktrees"}
def agent_eval_patterns_anti_no_report_format_decision(clean: bool) -> dict:
    """Decide the agent_eval_patterns anti-no_report_format decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: No comparison report/table generated"}
    return {"clean": False, "reason": "anti-pattern present: No comparison report/table generated"}


@dataclass(frozen=True)
class AgentEvalReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_agent_eval_code(code: str) -> AgentEvalReview:
    area = classify_pattern_area(code)
    return AgentEvalReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: AgentEvalReview) -> str:
    lines = ["# Agent Eval Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
