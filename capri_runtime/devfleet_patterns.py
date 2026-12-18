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
"devfleet_patterns_plan_approval_decision", "devfleet_patterns_mission_dag_decision", "devfleet_patterns_dispatch_chain_decision", "devfleet_patterns_worktree_isolation_decision", "devfleet_patterns_monitoring_decision", "devfleet_patterns_structured_reports_decision", "devfleet_patterns_anti_dispatch_no_plan_decision", "devfleet_patterns_anti_circular_dag_decision", "devfleet_patterns_anti_no_worktree_decision", "devfleet_patterns_anti_missing_reports_decision", "devfleet_patterns_anti_blocking_wait_decision", "devfleet_patterns_anti_draft_missions_decision", "devfleet_patterns_anti_untrusted_mcp_decision", ]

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


def devfleet_patterns_plan_approval_decision(ok: bool) -> dict:
    """Decide the plan_approval decision.

    Grounded in the devfleet_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"plan_approval": bool, "reason": str}``.
    """
    if ok:
        return {"plan_approval": True, "reason": "Confirm the plan with the user before any dispatch"}
    return {"plan_approval": False, "reason": "the plan_approval idiom is not satisfied"}
def devfleet_patterns_mission_dag_decision(ok: bool) -> dict:
    """Decide the mission_dag decision.

    Grounded in the devfleet_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"mission_dag": bool, "reason": str}``.
    """
    if ok:
        return {"mission_dag": True, "reason": "Model missions as a DAG with explicit depends_on links"}
    return {"mission_dag": False, "reason": "the mission_dag idiom is not satisfied"}
def devfleet_patterns_dispatch_chain_decision(ok: bool) -> dict:
    """Decide the dispatch_chain decision.

    Grounded in the devfleet_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"dispatch_chain": bool, "reason": str}``.
    """
    if ok:
        return {"dispatch_chain": True, "reason": "Dispatch the root mission; let deps auto-dispatch"}
    return {"dispatch_chain": False, "reason": "the dispatch_chain idiom is not satisfied"}
def devfleet_patterns_worktree_isolation_decision(ok: bool) -> dict:
    """Decide the worktree_isolation decision.

    Grounded in the devfleet_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"worktree_isolation": bool, "reason": str}``.
    """
    if ok:
        return {"worktree_isolation": True, "reason": "Run every agent in its own isolated worktree"}
    return {"worktree_isolation": False, "reason": "the worktree_isolation idiom is not satisfied"}
def devfleet_patterns_monitoring_decision(ok: bool) -> dict:
    """Decide the monitoring decision.

    Grounded in the devfleet_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"monitoring": bool, "reason": str}``.
    """
    if ok:
        return {"monitoring": True, "reason": "Poll with get_mission_status instead of long blocking waits"}
    return {"monitoring": False, "reason": "the monitoring idiom is not satisfied"}
def devfleet_patterns_structured_reports_decision(ok: bool) -> dict:
    """Decide the structured_reports decision.

    Grounded in the devfleet_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"structured_reports": bool, "reason": str}``.
    """
    if ok:
        return {"structured_reports": True, "reason": "Read each mission's report before reporting or retrying"}
    return {"structured_reports": False, "reason": "the structured_reports idiom is not satisfied"}
def devfleet_patterns_anti_dispatch_no_plan_decision(clean: bool) -> dict:
    """Decide the devfleet_patterns anti-dispatch_no_plan decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Dispatching agents before plan approval"}
    return {"clean": False, "reason": "anti-pattern present: Dispatching agents before plan approval"}
def devfleet_patterns_anti_circular_dag_decision(clean: bool) -> dict:
    """Decide the devfleet_patterns anti-circular_dag decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Mission dependency graph with a cycle"}
    return {"clean": False, "reason": "anti-pattern present: Mission dependency graph with a cycle"}
def devfleet_patterns_anti_no_worktree_decision(clean: bool) -> dict:
    """Decide the devfleet_patterns anti-no_worktree decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Agents sharing a checkout without worktree isolation"}
    return {"clean": False, "reason": "anti-pattern present: Agents sharing a checkout without worktree isolation"}
def devfleet_patterns_anti_missing_reports_decision(clean: bool) -> dict:
    """Decide the devfleet_patterns anti-missing_reports decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Missions completed without structured reports"}
    return {"clean": False, "reason": "anti-pattern present: Missions completed without structured reports"}
def devfleet_patterns_anti_blocking_wait_decision(clean: bool) -> dict:
    """Decide the devfleet_patterns anti-blocking_wait decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Long blocking waits instead of status polling"}
    return {"clean": False, "reason": "anti-pattern present: Long blocking waits instead of status polling"}
def devfleet_patterns_anti_draft_missions_decision(clean: bool) -> dict:
    """Decide the devfleet_patterns anti-draft_missions decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Missions left in draft with auto_dispatch unset"}
    return {"clean": False, "reason": "anti-pattern present: Missions left in draft with auto_dispatch unset"}
def devfleet_patterns_anti_untrusted_mcp_decision(clean: bool) -> dict:
    """Decide the devfleet_patterns anti-untrusted_mcp decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Unverified local MCP server connection"}
    return {"clean": False, "reason": "anti-pattern present: Unverified local MCP server connection"}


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
