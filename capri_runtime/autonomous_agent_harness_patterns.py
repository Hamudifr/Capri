"""Autonomous Agent Harness patterns core (S484).

Deterministic, stdlib-only model of ECC's `autonomous-agent-harness`
skill: transforming Claude Code into a fully autonomous agent system
with persistent memory, scheduled operations, computer use, and task
queuing. The adoptable deterministic core is the **classification,
idiom selection, anti-pattern detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> harness area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (no consent boundary, in-session cron for long work,
  unauth dispatch, missing task queue, no dry-run, no memory
  persistence, computer use without isolation);
* ``AutonomousAgentHarnessReview`` /
  ``review_autonomous_agent_harness_code(code)`` -> a deterministic
  review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_CONSENT", "AREA_MEMORY", "AREA_SCHEDULE", "AREA_DISPATCH",
    "AREA_QUEUE", "AREA_DRYRUN", "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "AutonomousAgentHarnessReview", "review_autonomous_agent_harness_code",
    "format_review",
"autonomous_agent_harness_patterns_consent_boundaries_decision", "autonomous_agent_harness_patterns_persistent_memory_decision", "autonomous_agent_harness_patterns_scheduled_operations_decision", "autonomous_agent_harness_patterns_dispatch_remote_agents_decision", "autonomous_agent_harness_patterns_task_queue_decision", "autonomous_agent_harness_patterns_dry_run_plans_decision", "autonomous_agent_harness_patterns_anti_no_consent_boundary_decision", "autonomous_agent_harness_patterns_anti_in_session_cron_decision", "autonomous_agent_harness_patterns_anti_unauth_dispatch_decision", "autonomous_agent_harness_patterns_anti_no_task_queue_decision", "autonomous_agent_harness_patterns_anti_no_dry_run_decision", "autonomous_agent_harness_patterns_anti_no_memory_persistence_decision", "autonomous_agent_harness_patterns_anti_computer_use_no_isolation_decision", ]

AREA_CONSENT = "consent_boundaries"
AREA_MEMORY = "persistent_memory"
AREA_SCHEDULE = "scheduled_operations"
AREA_DISPATCH = "dispatch_remote_agents"
AREA_QUEUE = "task_queue"
AREA_DRYRUN = "dry_run_plans"

PATTERN_AREAS: Dict[str, str] = {
    AREA_CONSENT: "Explicit user consent and scoped safety boundaries",
    AREA_MEMORY: "Built-in + MCP memory with cross-session persistence",
    AREA_SCHEDULE: "External scheduler for work independent of a session",
    AREA_DISPATCH: "Authenticated dispatch of remote agent runs",
    AREA_QUEUE: "Persistent task queue surviving session boundaries",
    AREA_DRYRUN: "Dry-run plans and local queue files before enabling",
}

IDIOMS: Dict[str, str] = {
    AREA_CONSENT: "Autonomous operation explicitly requested and scoped by the user",
    AREA_MEMORY: "Use built-in memory plus MCP knowledge graph for persistence",
    AREA_SCHEDULE: "Use an OS scheduler/CI, not the built-in session cron",
    AREA_DISPATCH: "Authenticated CI/webhook invokes the CLI in a workspace it owns",
    AREA_QUEUE: "Persist the task queue to memory files surviving sessions",
    AREA_DRYRUN: "Prefer dry-run plans and local queue files before recurring actions",
}


def _no_consent_boundary(code: str) -> bool:
    return bool(re.search(r"(?i)(schedule|dispatch|memory|post|write|automat)", code)) and bool(
        re.search(r"(?i)(autonomous|remote|persistent)", code)
    ) and not bool(re.search(r"(?i)(consent|approved|scoped|authorized|approval)", code))


def _in_session_cron(code: str) -> bool:
    return bool(re.search(r"(?i)(schedule|cron|recurring|periodic)", code)) and bool(
        re.search(r"(?i)(autonomous|harness|loop)", code)
    ) and not bool(re.search(r"(?i)(external|os.?scheduler|ci.?schedule|launchagent)", code))


def _unauth_dispatch(code: str) -> bool:
    return bool(re.search(r"(?i)(dispatch|remote.?agent|webhook|headless)", code)) and bool(
        re.search(r"(?i)(autonomous|harness|agent)", code)
    ) and not bool(re.search(r"(?i)(authenticated|authorized|ci.?runner|credential|auth.?token|api.?key)", code))


def _no_task_queue(code: str) -> bool:
    return bool(re.search(r"(?i)(task|queue|persistent|survive)", code)) and bool(
        re.search(r"(?i)(autonomous|harness|session)", code)
    ) and not bool(re.search(r"(?i)(queue|task.?queue|persist)", code))


def _no_dry_run(code: str) -> bool:
    return bool(re.search(r"(?i)(enable|schedule|recurring|action)", code)) and bool(
        re.search(r"(?i)(autonomous|harness)", code)
    ) and not bool(re.search(r"(?i)(dry.?run|plan|local.?queue|before.?enabling)", code))


def _no_memory_persistence(code: str) -> bool:
    return bool(re.search(r"(?i)(memory|context|persistence)", code)) and bool(
        re.search(r"(?i)(autonomous|harness|across.?session)", code)
    ) and not bool(re.search(r"(?i)(persist|memory|knowledge.?graph|survive)", code))


def _computer_use_no_isolation(code: str) -> bool:
    return bool(re.search(r"(?i)(computer.?use|desktop|browser.?automation|control)", code)) and bool(
        re.search(r"(?i)(autonomous|harness)", code)
    ) and not bool(re.search(r"(?i)(isolated|desktop.?environment|separately.?configured)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "no_consent_boundary": "Autonomous actions without explicit user consent/scope",
    "in_session_cron": "Long-running schedules using the built-in session cron",
    "unauth_dispatch": "Remote agent dispatch without authentication",
    "no_task_queue": "No persistent task queue for autonomous operation",
    "no_dry_run": "Recurring actions enabled without a dry-run plan",
    "no_memory_persistence": "Memory/context not persisted across sessions",
    "computer_use_no_isolation": "Computer use without an isolated environment",
}
_ANTI_CHECKS = {
    "no_consent_boundary": _no_consent_boundary,
    "in_session_cron": _in_session_cron,
    "unauth_dispatch": _unauth_dispatch,
    "no_task_queue": _no_task_queue,
    "no_dry_run": _no_dry_run,
    "no_memory_persistence": _no_memory_persistence,
    "computer_use_no_isolation": _computer_use_no_isolation,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_CONSENT: ("consent", "consent boundary", "safety boundary", "scoped"),
        AREA_MEMORY: ("persistent memory", "memory", "knowledge graph", "cross-session"),
        AREA_SCHEDULE: ("scheduled", "cron", "scheduled operations", "scheduler"),
        AREA_DISPATCH: ("dispatch", "remote agent", "webhook", "headless"),
        AREA_QUEUE: ("task queue", "queue", "persistent queue"),
        AREA_DRYRUN: ("dry-run", "dry run", "local queue", "plan"),
    }
    for area in (AREA_CONSENT, AREA_MEMORY, AREA_SCHEDULE, AREA_DISPATCH, AREA_QUEUE, AREA_DRYRUN):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_CONSENT


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_CONSENT])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


def autonomous_agent_harness_patterns_consent_boundaries_decision(ok: bool) -> dict:
    """Decide the consent_boundaries decision.

    Grounded in the autonomous_agent_harness_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"consent_boundaries": bool, "reason": str}``.
    """
    if ok:
        return {"consent_boundaries": True, "reason": "Autonomous operation explicitly requested and scoped by the user"}
    return {"consent_boundaries": False, "reason": "the consent_boundaries idiom is not satisfied"}
def autonomous_agent_harness_patterns_persistent_memory_decision(ok: bool) -> dict:
    """Decide the persistent_memory decision.

    Grounded in the autonomous_agent_harness_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"persistent_memory": bool, "reason": str}``.
    """
    if ok:
        return {"persistent_memory": True, "reason": "Use built-in memory plus MCP knowledge graph for persistence"}
    return {"persistent_memory": False, "reason": "the persistent_memory idiom is not satisfied"}
def autonomous_agent_harness_patterns_scheduled_operations_decision(ok: bool) -> dict:
    """Decide the scheduled_operations decision.

    Grounded in the autonomous_agent_harness_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"scheduled_operations": bool, "reason": str}``.
    """
    if ok:
        return {"scheduled_operations": True, "reason": "Use an OS scheduler/CI, not the built-in session cron"}
    return {"scheduled_operations": False, "reason": "the scheduled_operations idiom is not satisfied"}
def autonomous_agent_harness_patterns_dispatch_remote_agents_decision(ok: bool) -> dict:
    """Decide the dispatch_remote_agents decision.

    Grounded in the autonomous_agent_harness_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"dispatch_remote_agents": bool, "reason": str}``.
    """
    if ok:
        return {"dispatch_remote_agents": True, "reason": "Authenticated CI/webhook invokes the CLI in a workspace it owns"}
    return {"dispatch_remote_agents": False, "reason": "the dispatch_remote_agents idiom is not satisfied"}
def autonomous_agent_harness_patterns_task_queue_decision(ok: bool) -> dict:
    """Decide the task_queue decision.

    Grounded in the autonomous_agent_harness_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"task_queue": bool, "reason": str}``.
    """
    if ok:
        return {"task_queue": True, "reason": "Persist the task queue to memory files surviving sessions"}
    return {"task_queue": False, "reason": "the task_queue idiom is not satisfied"}
def autonomous_agent_harness_patterns_dry_run_plans_decision(ok: bool) -> dict:
    """Decide the dry_run_plans decision.

    Grounded in the autonomous_agent_harness_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"dry_run_plans": bool, "reason": str}``.
    """
    if ok:
        return {"dry_run_plans": True, "reason": "Prefer dry-run plans and local queue files before recurring actions"}
    return {"dry_run_plans": False, "reason": "the dry_run_plans idiom is not satisfied"}
def autonomous_agent_harness_patterns_anti_no_consent_boundary_decision(clean: bool) -> dict:
    """Decide the autonomous_agent_harness_patterns anti-no_consent_boundary decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Autonomous actions without explicit user consent/scope"}
    return {"clean": False, "reason": "anti-pattern present: Autonomous actions without explicit user consent/scope"}
def autonomous_agent_harness_patterns_anti_in_session_cron_decision(clean: bool) -> dict:
    """Decide the autonomous_agent_harness_patterns anti-in_session_cron decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Long-running schedules using the built-in session cron"}
    return {"clean": False, "reason": "anti-pattern present: Long-running schedules using the built-in session cron"}
def autonomous_agent_harness_patterns_anti_unauth_dispatch_decision(clean: bool) -> dict:
    """Decide the autonomous_agent_harness_patterns anti-unauth_dispatch decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Remote agent dispatch without authentication"}
    return {"clean": False, "reason": "anti-pattern present: Remote agent dispatch without authentication"}
def autonomous_agent_harness_patterns_anti_no_task_queue_decision(clean: bool) -> dict:
    """Decide the autonomous_agent_harness_patterns anti-no_task_queue decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: No persistent task queue for autonomous operation"}
    return {"clean": False, "reason": "anti-pattern present: No persistent task queue for autonomous operation"}
def autonomous_agent_harness_patterns_anti_no_dry_run_decision(clean: bool) -> dict:
    """Decide the autonomous_agent_harness_patterns anti-no_dry_run decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Recurring actions enabled without a dry-run plan"}
    return {"clean": False, "reason": "anti-pattern present: Recurring actions enabled without a dry-run plan"}
def autonomous_agent_harness_patterns_anti_no_memory_persistence_decision(clean: bool) -> dict:
    """Decide the autonomous_agent_harness_patterns anti-no_memory_persistence decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Memory/context not persisted across sessions"}
    return {"clean": False, "reason": "anti-pattern present: Memory/context not persisted across sessions"}
def autonomous_agent_harness_patterns_anti_computer_use_no_isolation_decision(clean: bool) -> dict:
    """Decide the autonomous_agent_harness_patterns anti-computer_use_no_isolation decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Computer use without an isolated environment"}
    return {"clean": False, "reason": "anti-pattern present: Computer use without an isolated environment"}


@dataclass(frozen=True)
class AutonomousAgentHarnessReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_autonomous_agent_harness_code(code: str) -> AutonomousAgentHarnessReview:
    area = classify_pattern_area(code)
    return AutonomousAgentHarnessReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: AutonomousAgentHarnessReview) -> str:
    lines = ["# Autonomous Agent Harness Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
