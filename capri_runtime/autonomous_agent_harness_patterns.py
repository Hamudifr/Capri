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
]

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
