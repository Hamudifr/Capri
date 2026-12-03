"""DevFleet patterns core (S515).

Deterministic, stdlib-only model of ECC's `devfleet` skill:
orchestrating multi-agent coding tasks through Claude DevFleet —
planning a project into a mission DAG, dispatching parallel agents in
isolated git worktrees, monitoring progress, and reading structured
reports. The adoptable deterministic core is the **classification,
idiom selection, anti-pattern detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> fleet area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (dispatch without plan approval, circular mission
  DAG, no worktree isolation, missing mission reports, blocking
  wait without polling, draft missions never dispatched, untrusted
  MCP server),
* ``DevFleetReview`` / ``review_devfleet_code(code)`` -> a
  deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_PLAN", "AREA_DAG", "AREA_DISPATCH", "AREA_ISOLATION", "AREA_MONITOR",
    "AREA_REPORTS", "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "DevFleetReview", "review_devfleet_code", "format_review",
]

AREA_PLAN = "plan_approval"
AREA_DAG = "mission_dag"
AREA_DISPATCH = "dispatch_chain"
AREA_ISOLATION = "worktree_isolation"
AREA_MONITOR = "monitoring"
AREA_REPORTS = "structured_reports"

PATTERN_AREAS: Dict[str, str] = {
    AREA_PLAN: "Plan approval: show the mission plan, get user approval before dispatch",
    AREA_DAG: "Mission DAG: missions with depends_on chains, no cycles",
    AREA_DISPATCH: "Dispatch chain: root mission first; auto-dispatch on dependency resolve",
    AREA_ISOLATION: "Worktree isolation: each agent runs in an isolated git worktree",
    AREA_MONITOR: "Monitoring: poll mission status every 30-60s; never block on wait alone",
    AREA_REPORTS: "Structured reports: files changed, tested, errors, next steps",
}

IDIOMS: Dict[str, str] = {
    AREA_PLAN: "Confirm the plan with the user before any dispatch",
    AREA_DAG: "Model missions as a DAG with explicit depends_on links",
    AREA_DISPATCH: "Dispatch the root mission; let deps auto-dispatch",
    AREA_ISOLATION: "Run every agent in its own isolated worktree",
    AREA_MONITOR: "Poll with get_mission_status instead of long blocking waits",
    AREA_REPORTS: "Read each mission's report before reporting or retrying",
}


def _dispatch_no_plan(code: str) -> bool:
    return bool(re.search(r"(?i)(dispatch|plan)", code)) and bool(
        re.search(r"(?i)(dispatch.*without.*plan|no.*approval.*dispatch|auto.*dispatch.*unreviewed)", code)
    ) and not bool(re.search(r"(?i)(plan.*approved|approved.*plan|user.*confirmed|confirm.*plan.*first)", code))


def _circular_dag(code: str) -> bool:
    return bool(re.search(r"(?i)(mission|depends_on|dag)", code)) and bool(
        re.search(r"(?i)(circular|cycle|self.?depend)", code)
    ) and not bool(re.search(r"(?i)(acyclic|no.*cycle|topological)", code))


def _no_worktree(code: str) -> bool:
    return bool(re.search(r"(?i)(agent|worktree|branch)", code)) and bool(
        re.search(r"(?i)(no.*worktree|shared.*checkout|same.*worktree)", code)
    ) and not bool(re.search(r"(?i)(isolated.*worktree|worktree.*isolat)", code))


def _missing_reports(code: str) -> bool:
    return bool(re.search(r"(?i)(mission|report)", code)) and bool(
        re.search(r"(?i)(no.*report|skip.*report|report.*missing)", code)
    ) and not bool(re.search(r"(?i)(get.?report|structured.*report)", code))


def _blocking_wait(code: str) -> bool:
    return bool(re.search(r"(?i)(wait.*mission|wait_for)", code)) and bool(
        re.search(r"(?i)(long.*wait|block.*forever|never.*poll)", code)
    ) and not bool(re.search(r"(?i)(poll|get_mission_status)", code))


def _draft_missions(code: str) -> bool:
    return bool(re.search(r"(?i)(mission|dispatch)", code)) and bool(
        re.search(r"(?i)(draft.*never.*dispatch|no.*auto_dispatch|missing.*auto_dispatch)", code)
    ) and not bool(re.search(r"(?i)(auto_dispatch.*set|auto.?dispatch.*true|auto_dispatch.*enabled)", code))


def _untrusted_mcp(code: str) -> bool:
    return bool(re.search(r"(?i)(mcp|localhost.*mcp|18801)", code)) and bool(
        re.search(r"(?i)(untrusted|unverified|no.*verif)", code)
    ) and not bool(re.search(r"(?i)(verify|secu|secu.?review)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "dispatch_no_plan": "Dispatching agents before plan approval",
    "circular_dag": "Mission dependency graph with a cycle",
    "no_worktree": "Agents sharing a checkout without worktree isolation",
    "missing_reports": "Missions completed without structured reports",
    "blocking_wait": "Long blocking waits instead of status polling",
    "draft_missions": "Missions left in draft with auto_dispatch unset",
    "untrusted_mcp": "Unverified local MCP server connection",
}
_ANTI_CHECKS = {
    "dispatch_no_plan": _dispatch_no_plan,
    "circular_dag": _circular_dag,
    "no_worktree": _no_worktree,
    "missing_reports": _missing_reports,
    "blocking_wait": _blocking_wait,
    "draft_missions": _draft_missions,
    "untrusted_mcp": _untrusted_mcp,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_PLAN: ("plan approval", "plan", "approval", "confirm the plan"),
        AREA_DAG: ("mission dag", "depends_on", "dag", "dependency chain"),
        AREA_DISPATCH: ("dispatch chain", "dispatch", "root mission", "auto-dispatch"),
        AREA_ISOLATION: ("worktree isolation", "worktree", "isolated git worktree"),
        AREA_MONITOR: ("monitoring", "poll", "get_mission_status", "monitoring"),
        AREA_REPORTS: ("structured reports", "report", "files changed", "report"),
    }
    for area in (AREA_PLAN, AREA_DAG, AREA_DISPATCH, AREA_ISOLATION, AREA_MONITOR, AREA_REPORTS):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_PLAN


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_PLAN])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


@dataclass(frozen=True)
class DevFleetReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_devfleet_code(code: str) -> DevFleetReview:
    area = classify_pattern_area(code)
    return DevFleetReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: DevFleetReview) -> str:
    lines = ["# DevFleet Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
