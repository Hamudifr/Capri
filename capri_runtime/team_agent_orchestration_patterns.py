"""Team Agent Orchestration patterns core (S513).

Deterministic, stdlib-only model of ECC's `team-agent-orchestration`
skill: running agent squads with clear ownership — work items with
owners and scope, agent Kanban state, branch isolation, control pane
visibility, and merge gates. Every agent is a teammate with a narrow
contract: owner, scope, state, evidence, merge gate. The adoptable
deterministic core is the **classification, idiom selection,
anti-pattern detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> orchestration area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (agent soup, invisible work, board theater,
  overlapping writes, no product artifact, missing merge gate,
  no control pane, no skill promotion);
* ``TeamAgentOrchestrationReview`` / ``review_team_agent_orchestration_code(code)``
  -> a deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_CONTRACT", "AREA_KANBAN", "AREA_FLOW", "AREA_CONTROL", "AREA_MERGE", "AREA_PRODUCT",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "TeamAgentOrchestrationReview", "review_team_agent_orchestration_code",
    "format_review",
"team_agent_orchestration_patterns_teammate_contract_decision", "team_agent_orchestration_patterns_agent_kanban_decision", "team_agent_orchestration_patterns_orchestration_flow_decision", "team_agent_orchestration_patterns_control_pane_decision", "team_agent_orchestration_patterns_merge_gates_decision", "team_agent_orchestration_patterns_product_artifact_decision", "team_agent_orchestration_patterns_anti_agent_soup_decision", "team_agent_orchestration_patterns_anti_invisible_work_decision", "team_agent_orchestration_patterns_anti_board_theater_decision", "team_agent_orchestration_patterns_anti_overlapping_writes_decision", "team_agent_orchestration_patterns_anti_no_product_decision", "team_agent_orchestration_patterns_anti_missing_merge_gate_decision", "team_agent_orchestration_patterns_anti_no_control_pane_decision", "team_agent_orchestration_patterns_anti_no_skill_promotion_decision", ]

AREA_CONTRACT = "teammate_contract"
AREA_KANBAN = "agent_kanban"
AREA_FLOW = "orchestration_flow"
AREA_CONTROL = "control_pane"
AREA_MERGE = "merge_gates"
AREA_PRODUCT = "product_artifact"

PATTERN_AREAS: Dict[str, str] = {
    AREA_CONTRACT: "Teammate contract: owner, scope, state, evidence, merge gate",
    AREA_KANBAN: "Agent Kanban: backlog -> ready -> running -> review -> blocked -> merged",
    AREA_FLOW: "Orchestration flow: shape board, mode, boundaries, run, review, merge",
    AREA_CONTROL: "Control pane: owners, heartbeats, blockers, merge readiness",
    AREA_MERGE: "Merge gates: one integrator; gate by condition, not vibes",
    AREA_PRODUCT: "Product artifact: runnable or publishable output, not just docs",
}

IDIOMS: Dict[str, str] = {
    AREA_CONTRACT: "Give every agent a narrow contract with explicit ownership",
    AREA_KANBAN: "Track cards through the Kanban states with exit criteria",
    AREA_FLOW: "Shape the board, assign boundaries, run, review, merge deliberately",
    AREA_CONTROL: "Show owners, heartbeats, blockers, and merge readiness in the pane",
    AREA_MERGE: "Merge only when the gate condition passes; resolve by one integrator",
    AREA_PRODUCT: "End each pass with a runnable or publishable artifact",
}


def _agent_soup(code: str) -> bool:
    return bool(re.search(r"(?i)(agent|squad)", code)) and bool(
        re.search(r"(?i)(soup|many.*agents|no.*owner)", code)
    ) and not bool(re.search(r"(?i)(owner.*assigned|assigned.*owner|with\s+owner|owner.*set)", code))


def _invisible_work(code: str) -> bool:
    return bool(re.search(r"(?i)(work|output|handoff)", code)) and bool(
        re.search(r"(?i)(invisible|only.*in.*chat|chat.?transcript)", code)
    ) and not bool(re.search(r"(?i)(artifact|handoff|evidence)", code))


def _board_theater(code: str) -> bool:
    return bool(re.search(r"(?i)(kanban|board|card)", code)) and bool(
        re.search(r"(?i)(theater|no.*acceptance|no.*criteria)", code)
    ) and not bool(re.search(r"(?i)(acceptance.*criteria.*present|criteria.*defined|acceptance.*written)", code))


def _overlapping_writes(code: str) -> bool:
    return bool(re.search(r"(?i)(agent|branch|worktree)", code)) and bool(
        re.search(r"(?i)(overlapping|same.*files|conflict)", code)
    ) and not bool(re.search(r"(?i)(isolat|worktree|no.*overlap)", code))


def _no_product(code: str) -> bool:
    return bool(re.search(r"(?i)(process|orchestrat)", code)) and bool(
        re.search(r"(?i)(no.*product|docs.*only|docs.*but.*no)", code)
    ) and not bool(re.search(r"(?i)(runnable|publishable|product.?artifact)", code))


def _missing_gate(code: str) -> bool:
    return bool(re.search(r"(?i)(merge|gate)", code)) and bool(
        re.search(r"(?i)(no.*merge.?gate|missing.*gate|gate.*missing)", code)
    ) and not bool(re.search(r"(?i)(merge.?gate.*present|gate.*condition.*present|merge.?gate.*set)", code))


def _no_control_pane(code: str) -> bool:
    return bool(re.search(r"(?i)(control.?pane|pane|board)", code)) and bool(
        re.search(r"(?i)(no.*control.?pane|missing.*pane|cannot.*answer)", code)
    ) and not bool(re.search(r"(?i)(control.?pane.*present|pane.*shows|control.?pane.*built)", code))


def _no_promotion(code: str) -> bool:
    return bool(re.search(r"(?i)(card|pattern|skill)", code)) and bool(
        re.search(r"(?i)(not.*promoted|never.*promote|no.*shared.*skill)", code)
    ) and not bool(re.search(r"(?i)(promoted.*successfully|skill.*promoted.*done|shared.*skill.*exists)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "agent_soup": "Many agents running with no owner or merge gate",
    "invisible_work": "Useful output exists only in a chat transcript",
    "board_theater": "Kanban board exists but cards have no acceptance criteria",
    "overlapping_writes": "Parallel agents editing the same files without worktrees",
    "no_product": "Process produces docs but no runnable or publishable surface",
    "missing_merge_gate": "Merge without an explicit gate condition",
    "no_control_pane": "No control pane; ownership and gate state unanswerable",
    "no_skill_promotion": "Repeating card patterns never promoted to a shared skill",
}
_ANTI_CHECKS = {
    "agent_soup": _agent_soup,
    "invisible_work": _invisible_work,
    "board_theater": _board_theater,
    "overlapping_writes": _overlapping_writes,
    "no_product": _no_product,
    "missing_merge_gate": _missing_gate,
    "no_control_pane": _no_control_pane,
    "no_skill_promotion": _no_promotion,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_CONTRACT: ("teammate contract", "owner", "scope", "narrow contract"),
        AREA_KANBAN: ("agent kanban", "kanban", "card"),
        AREA_FLOW: ("orchestration flow", "flow", "shape the board"),
        AREA_CONTROL: ("control pane", "control pane requirements", "heartbeat"),
        AREA_MERGE: ("merge gates", "merge gate", "integrator"),
        AREA_PRODUCT: ("product artifact", "runnable", "publishable"),
    }
    for area in (AREA_CONTRACT, AREA_KANBAN, AREA_FLOW, AREA_CONTROL, AREA_MERGE, AREA_PRODUCT):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_CONTRACT


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_CONTRACT])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


def team_agent_orchestration_patterns_teammate_contract_decision(ok: bool) -> dict:
    """Decide the teammate_contract decision.

    Grounded in the team_agent_orchestration_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"teammate_contract": bool, "reason": str}``.
    """
    if ok:
        return {"teammate_contract": True, "reason": "Give every agent a narrow contract with explicit ownership"}
    return {"teammate_contract": False, "reason": "the teammate_contract idiom is not satisfied"}
def team_agent_orchestration_patterns_agent_kanban_decision(ok: bool) -> dict:
    """Decide the agent_kanban decision.

    Grounded in the team_agent_orchestration_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"agent_kanban": bool, "reason": str}``.
    """
    if ok:
        return {"agent_kanban": True, "reason": "Track cards through the Kanban states with exit criteria"}
    return {"agent_kanban": False, "reason": "the agent_kanban idiom is not satisfied"}
def team_agent_orchestration_patterns_orchestration_flow_decision(ok: bool) -> dict:
    """Decide the orchestration_flow decision.

    Grounded in the team_agent_orchestration_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"orchestration_flow": bool, "reason": str}``.
    """
    if ok:
        return {"orchestration_flow": True, "reason": "Shape the board, assign boundaries, run, review, merge deliberately"}
    return {"orchestration_flow": False, "reason": "the orchestration_flow idiom is not satisfied"}
def team_agent_orchestration_patterns_control_pane_decision(ok: bool) -> dict:
    """Decide the control_pane decision.

    Grounded in the team_agent_orchestration_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"control_pane": bool, "reason": str}``.
    """
    if ok:
        return {"control_pane": True, "reason": "Show owners, heartbeats, blockers, and merge readiness in the pane"}
    return {"control_pane": False, "reason": "the control_pane idiom is not satisfied"}
def team_agent_orchestration_patterns_merge_gates_decision(ok: bool) -> dict:
    """Decide the merge_gates decision.

    Grounded in the team_agent_orchestration_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"merge_gates": bool, "reason": str}``.
    """
    if ok:
        return {"merge_gates": True, "reason": "Merge only when the gate condition passes; resolve by one integrator"}
    return {"merge_gates": False, "reason": "the merge_gates idiom is not satisfied"}
def team_agent_orchestration_patterns_product_artifact_decision(ok: bool) -> dict:
    """Decide the product_artifact decision.

    Grounded in the team_agent_orchestration_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"product_artifact": bool, "reason": str}``.
    """
    if ok:
        return {"product_artifact": True, "reason": "End each pass with a runnable or publishable artifact"}
    return {"product_artifact": False, "reason": "the product_artifact idiom is not satisfied"}
def team_agent_orchestration_patterns_anti_agent_soup_decision(clean: bool) -> dict:
    """Decide the team_agent_orchestration_patterns anti-agent_soup decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Many agents running with no owner or merge gate"}
    return {"clean": False, "reason": "anti-pattern present: Many agents running with no owner or merge gate"}
def team_agent_orchestration_patterns_anti_invisible_work_decision(clean: bool) -> dict:
    """Decide the team_agent_orchestration_patterns anti-invisible_work decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Useful output exists only in a chat transcript"}
    return {"clean": False, "reason": "anti-pattern present: Useful output exists only in a chat transcript"}
def team_agent_orchestration_patterns_anti_board_theater_decision(clean: bool) -> dict:
    """Decide the team_agent_orchestration_patterns anti-board_theater decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Kanban board exists but cards have no acceptance criteria"}
    return {"clean": False, "reason": "anti-pattern present: Kanban board exists but cards have no acceptance criteria"}
def team_agent_orchestration_patterns_anti_overlapping_writes_decision(clean: bool) -> dict:
    """Decide the team_agent_orchestration_patterns anti-overlapping_writes decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Parallel agents editing the same files without worktrees"}
    return {"clean": False, "reason": "anti-pattern present: Parallel agents editing the same files without worktrees"}
def team_agent_orchestration_patterns_anti_no_product_decision(clean: bool) -> dict:
    """Decide the team_agent_orchestration_patterns anti-no_product decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Process produces docs but no runnable or publishable surface"}
    return {"clean": False, "reason": "anti-pattern present: Process produces docs but no runnable or publishable surface"}
def team_agent_orchestration_patterns_anti_missing_merge_gate_decision(clean: bool) -> dict:
    """Decide the team_agent_orchestration_patterns anti-missing_merge_gate decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Merge without an explicit gate condition"}
    return {"clean": False, "reason": "anti-pattern present: Merge without an explicit gate condition"}
def team_agent_orchestration_patterns_anti_no_control_pane_decision(clean: bool) -> dict:
    """Decide the team_agent_orchestration_patterns anti-no_control_pane decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: No control pane; ownership and gate state unanswerable"}
    return {"clean": False, "reason": "anti-pattern present: No control pane; ownership and gate state unanswerable"}
def team_agent_orchestration_patterns_anti_no_skill_promotion_decision(clean: bool) -> dict:
    """Decide the team_agent_orchestration_patterns anti-no_skill_promotion decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Repeating card patterns never promoted to a shared skill"}
    return {"clean": False, "reason": "anti-pattern present: Repeating card patterns never promoted to a shared skill"}


@dataclass(frozen=True)
class TeamAgentOrchestrationReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_team_agent_orchestration_code(code: str) -> TeamAgentOrchestrationReview:
    area = classify_pattern_area(code)
    return TeamAgentOrchestrationReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: TeamAgentOrchestrationReview) -> str:
    lines = ["# Team Agent Orchestration Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
