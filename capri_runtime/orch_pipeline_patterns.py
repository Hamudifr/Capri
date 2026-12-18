"""Orchestrate Pipeline patterns core (S511).

Deterministic, stdlib-only model of ECC's `orch-pipeline` skill: the
shared gated Research-Plan-TDD-Review-Commit engine behind the
`orch-*` family. Phases 0-6, the size classifier (trivial/small/
standard/large), the agent/command map, security-review triggers, and
the two human gates (plan approval, commit confirmation). The
adoptable deterministic core is the **classification, idiom
selection, anti-pattern detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> pipeline area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (skipped gate, no size classifier, unbounded scope,
  skipped security trigger, hand-rolled phase work, missing
  handoff artifacts, non-conventional commits);
* ``OrchPipelineReview`` / ``review_orch_pipeline_code(code)``
  -> a deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_PHASES", "AREA_SIZE", "AREA_GATES", "AREA_AGENTS", "AREA_SECURITY", "AREA_HANDOFF",
    "AREA_COMMITS", "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "OrchPipelineReview", "review_orch_pipeline_code", "format_review",
"orch_pipeline_patterns_phase_flow_decision", "orch_pipeline_patterns_size_classifier_decision", "orch_pipeline_patterns_human_gates_decision", "orch_pipeline_patterns_agent_map_decision", "orch_pipeline_patterns_security_trigger_decision", "orch_pipeline_patterns_handoff_artifacts_decision", "orch_pipeline_patterns_conventional_commits_decision", "orch_pipeline_patterns_anti_skipped_gate_decision", "orch_pipeline_patterns_anti_no_size_classifier_decision", "orch_pipeline_patterns_anti_unbounded_scope_decision", "orch_pipeline_patterns_anti_skipped_security_decision", "orch_pipeline_patterns_anti_hand_rolled_phases_decision", "orch_pipeline_patterns_anti_missing_handoff_decision", "orch_pipeline_patterns_anti_bad_commits_decision", ]

AREA_PHASES = "phase_flow"
AREA_SIZE = "size_classifier"
AREA_GATES = "human_gates"
AREA_AGENTS = "agent_map"
AREA_SECURITY = "security_trigger"
AREA_HANDOFF = "handoff_artifacts"
AREA_COMMITS = "conventional_commits"

PATTERN_AREAS: Dict[str, str] = {
    AREA_PHASES: "Phase flow: 0 Intake, 1 Research, 2 Plan, 4 TDD, 5 Review, 6 Commit",
    AREA_SIZE: "Size classifier: trivial / small / standard / large tiers",
    AREA_GATES: "Human gates: Gate 1 after Plan, Gate 2 before Commit",
    AREA_AGENTS: "Agent map: planner, tdd-guide, code-reviewer, security-reviewer",
    AREA_SECURITY: "Security trigger: auth, input, queries, paths, APIs, crypto, secrets",
    AREA_HANDOFF: "Handoff artifacts: task_list and planning docs are the state",
    AREA_COMMITS: "Conventional commits: one per logical chunk",
}

IDIOMS: Dict[str, str] = {
    AREA_PHASES: "Run phases in order; each phase delegates to its agent",
    AREA_SIZE: "Score size on three signals and take the highest tier",
    AREA_GATES: "Stop at both gates; the pipeline is gated, not autonomous",
    AREA_AGENTS: "Delegate each phase to the matching ECC agent",
    AREA_SECURITY: "Pull in security-reviewer on any security-trigger touch",
    AREA_HANDOFF: "Carry no hidden state; planning docs are the handoff",
    AREA_COMMITS: "Commit conventionally, one logical change per commit",
}


def _skipped_gate(code: str) -> bool:
    return bool(re.search(r"(?i)(gate)", code)) and bool(
        re.search(r"(?i)(skip.*gate|bypass.*gate|no.*gate)", code)
    ) and not bool(re.search(r"(?i)(approve|honor|confirm)", code))


def _no_size_classifier(code: str) -> bool:
    return bool(re.search(r"(?i)(size|tier|blast)", code)) and bool(
        re.search(r"(?i)(no.*size|skip.*size|ignore.*tier)", code)
    ) and not bool(re.search(r"(?i)(size.*classif.*ran|classif.*size.*ran|tier.*scored|scored.*tier)", code))


def _unbounded_scope(code: str) -> bool:
    return bool(re.search(r"(?i)(scope|phase)", code)) and bool(
        re.search(r"(?i)(unbounded|unscoped|no.*limit)", code)
    ) and not bool(re.search(r"(?i)(\bscoped\b|with.*scope|\bbound\b.*scope|scope.*defined|limit.*set)", code))


def _skipped_security(code: str) -> bool:
    return bool(re.search(r"(?i)(security|trigger)", code)) and bool(
        re.search(r"(?i)(skip.*security|omit.*security.?review|no.*security.?reviewer)", code)
    ) and not bool(re.search(r"(?i)(with.*security.?review|security.?review.*ran|security.?reviewer.*added)", code))


def _hand_rolled_phases(code: str) -> bool:
    return bool(re.search(r"(?i)(phase|implement)", code)) and bool(
        re.search(r"(?i)(inline|hand.?roll|do.*it.*in.?line)", code)
    ) and not bool(re.search(r"(?i)(delegate|agent)", code))


def _missing_handoff(code: str) -> bool:
    return bool(re.search(r"(?i)(handoff|task.?list)", code)) and bool(
        re.search(r"(?i)(missing.*handoff|no.*handoff|hidden.*state)", code)
    ) and not bool(re.search(r"(?i)(task.?list|planning.*doc|artifact)", code))


def _bad_commits(code: str) -> bool:
    return bool(re.search(r"(?i)(commit)", code)) and bool(
        re.search(r"(?i)(non.?conventional|free.?form|no.*message|misc)", code)
    ) and not bool(re.search(r"(?i)(conventional.*commit|feat:|fix:|refactor:)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "skipped_gate": "A human gate skipped or bypassed",
    "no_size_classifier": "Work proceeds without a size tier",
    "unbounded_scope": "Scope or phases left unbounded",
    "skipped_security": "Security trigger touched without security-reviewer",
    "hand_rolled_phases": "Phase work done inline instead of delegated",
    "missing_handoff": "No handoff artifacts; hidden pipeline state",
    "bad_commits": "Non-conventional commits or missing commit messages",
}
_ANTI_CHECKS = {
    "skipped_gate": _skipped_gate,
    "no_size_classifier": _no_size_classifier,
    "unbounded_scope": _unbounded_scope,
    "skipped_security": _skipped_security,
    "hand_rolled_phases": _hand_rolled_phases,
    "missing_handoff": _missing_handoff,
    "bad_commits": _bad_commits,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_PHASES: ("phase flow", "phases", "research plan tdd"),
        AREA_SIZE: ("size classifier", "size", "tier"),
        AREA_GATES: ("human gates", "gate 1", "gate 2", "gated"),
        AREA_AGENTS: ("agent map", "agents", "planner", "tdd-guide"),
        AREA_SECURITY: ("security trigger", "security-reviewer", "trigger"),
        AREA_HANDOFF: ("handoff artifacts", "task_list", "handoff"),
        AREA_COMMITS: ("conventional commits", "commit"),
    }
    for area in (AREA_PHASES, AREA_SIZE, AREA_GATES, AREA_AGENTS, AREA_SECURITY, AREA_HANDOFF, AREA_COMMITS):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_PHASES


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_PHASES])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


def orch_pipeline_patterns_phase_flow_decision(ok: bool) -> dict:
    """Decide the phase_flow decision.

    Grounded in the orch_pipeline_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"phase_flow": bool, "reason": str}``.
    """
    if ok:
        return {"phase_flow": True, "reason": "Run phases in order; each phase delegates to its agent"}
    return {"phase_flow": False, "reason": "the phase_flow idiom is not satisfied"}
def orch_pipeline_patterns_size_classifier_decision(ok: bool) -> dict:
    """Decide the size_classifier decision.

    Grounded in the orch_pipeline_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"size_classifier": bool, "reason": str}``.
    """
    if ok:
        return {"size_classifier": True, "reason": "Score size on three signals and take the highest tier"}
    return {"size_classifier": False, "reason": "the size_classifier idiom is not satisfied"}
def orch_pipeline_patterns_human_gates_decision(ok: bool) -> dict:
    """Decide the human_gates decision.

    Grounded in the orch_pipeline_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"human_gates": bool, "reason": str}``.
    """
    if ok:
        return {"human_gates": True, "reason": "Stop at both gates; the pipeline is gated, not autonomous"}
    return {"human_gates": False, "reason": "the human_gates idiom is not satisfied"}
def orch_pipeline_patterns_agent_map_decision(ok: bool) -> dict:
    """Decide the agent_map decision.

    Grounded in the orch_pipeline_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"agent_map": bool, "reason": str}``.
    """
    if ok:
        return {"agent_map": True, "reason": "Delegate each phase to the matching ECC agent"}
    return {"agent_map": False, "reason": "the agent_map idiom is not satisfied"}
def orch_pipeline_patterns_security_trigger_decision(ok: bool) -> dict:
    """Decide the security_trigger decision.

    Grounded in the orch_pipeline_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"security_trigger": bool, "reason": str}``.
    """
    if ok:
        return {"security_trigger": True, "reason": "Pull in security-reviewer on any security-trigger touch"}
    return {"security_trigger": False, "reason": "the security_trigger idiom is not satisfied"}
def orch_pipeline_patterns_handoff_artifacts_decision(ok: bool) -> dict:
    """Decide the handoff_artifacts decision.

    Grounded in the orch_pipeline_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"handoff_artifacts": bool, "reason": str}``.
    """
    if ok:
        return {"handoff_artifacts": True, "reason": "Carry no hidden state; planning docs are the handoff"}
    return {"handoff_artifacts": False, "reason": "the handoff_artifacts idiom is not satisfied"}
def orch_pipeline_patterns_conventional_commits_decision(ok: bool) -> dict:
    """Decide the conventional_commits decision.

    Grounded in the orch_pipeline_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"conventional_commits": bool, "reason": str}``.
    """
    if ok:
        return {"conventional_commits": True, "reason": "Commit conventionally, one logical change per commit"}
    return {"conventional_commits": False, "reason": "the conventional_commits idiom is not satisfied"}
def orch_pipeline_patterns_anti_skipped_gate_decision(clean: bool) -> dict:
    """Decide the orch_pipeline_patterns anti-skipped_gate decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: A human gate skipped or bypassed"}
    return {"clean": False, "reason": "anti-pattern present: A human gate skipped or bypassed"}
def orch_pipeline_patterns_anti_no_size_classifier_decision(clean: bool) -> dict:
    """Decide the orch_pipeline_patterns anti-no_size_classifier decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Work proceeds without a size tier"}
    return {"clean": False, "reason": "anti-pattern present: Work proceeds without a size tier"}
def orch_pipeline_patterns_anti_unbounded_scope_decision(clean: bool) -> dict:
    """Decide the orch_pipeline_patterns anti-unbounded_scope decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Scope or phases left unbounded"}
    return {"clean": False, "reason": "anti-pattern present: Scope or phases left unbounded"}
def orch_pipeline_patterns_anti_skipped_security_decision(clean: bool) -> dict:
    """Decide the orch_pipeline_patterns anti-skipped_security decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Security trigger touched without security-reviewer"}
    return {"clean": False, "reason": "anti-pattern present: Security trigger touched without security-reviewer"}
def orch_pipeline_patterns_anti_hand_rolled_phases_decision(clean: bool) -> dict:
    """Decide the orch_pipeline_patterns anti-hand_rolled_phases decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Phase work done inline instead of delegated"}
    return {"clean": False, "reason": "anti-pattern present: Phase work done inline instead of delegated"}
def orch_pipeline_patterns_anti_missing_handoff_decision(clean: bool) -> dict:
    """Decide the orch_pipeline_patterns anti-missing_handoff decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: No handoff artifacts; hidden pipeline state"}
    return {"clean": False, "reason": "anti-pattern present: No handoff artifacts; hidden pipeline state"}
def orch_pipeline_patterns_anti_bad_commits_decision(clean: bool) -> dict:
    """Decide the orch_pipeline_patterns anti-bad_commits decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Non-conventional commits or missing commit messages"}
    return {"clean": False, "reason": "anti-pattern present: Non-conventional commits or missing commit messages"}


@dataclass(frozen=True)
class OrchPipelineReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_orch_pipeline_code(code: str) -> OrchPipelineReview:
    area = classify_pattern_area(code)
    return OrchPipelineReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: OrchPipelineReview) -> str:
    lines = ["# Orchestrate Pipeline Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
