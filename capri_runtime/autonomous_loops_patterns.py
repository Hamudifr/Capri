"""Autonomous Loops patterns core (S485).

Deterministic, stdlib-only model of ECC's `autonomous-loops` skill:
patterns and architectures for autonomous Claude Code loops — from
simple sequential pipelines to RFC-driven multi-agent DAG systems.
The adoptable deterministic core is the **classification, idiom
selection, anti-pattern detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> loop pattern;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (no isolation, no exit code propagation, negative
  instructions, no cleanup pass, no model routing, no quality gate,
  no merge coordination);
* ``AutonomousLoopsReview`` / ``review_autonomous_loops_code(code)`` ->
  a deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_SEQ", "AREA_REPL", "AREA_INFINITE", "AREA_PR", "AREA_CLEANUP",
    "AREA_DAG", "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "AutonomousLoopsReview", "review_autonomous_loops_code", "format_review",
"autonomous_loops_patterns_sequential_pipeline_decision", "autonomous_loops_patterns_repl_decision", "autonomous_loops_patterns_infinite_agentic_loop_decision", "autonomous_loops_patterns_continuous_pr_loop_decision", "autonomous_loops_patterns_de_sloppify_decision", "autonomous_loops_patterns_rfc_driven_dag_decision", "autonomous_loops_patterns_anti_no_isolation_decision", "autonomous_loops_patterns_anti_no_exit_code_propagation_decision", "autonomous_loops_patterns_anti_negative_instructions_decision", "autonomous_loops_patterns_anti_no_cleanup_pass_decision", "autonomous_loops_patterns_anti_no_model_routing_decision", "autonomous_loops_patterns_anti_no_quality_gate_decision", "autonomous_loops_patterns_anti_no_merge_coordination_decision", ]

AREA_SEQ = "sequential_pipeline"
AREA_REPL = "repl"
AREA_INFINITE = "infinite_agentic_loop"
AREA_PR = "continuous_pr_loop"
AREA_CLEANUP = "de_sloppify"
AREA_DAG = "rfc_driven_dag"

PATTERN_AREAS: Dict[str, str] = {
    AREA_SEQ: "Sequential `claude -p` pipeline of focused steps",
    AREA_REPL: "Persistent REPL with full conversation history",
    AREA_INFINITE: "Two-prompt orchestrator/sub-agent parallel generation",
    AREA_PR: "Multi-day iterative PR loop with CI gates",
    AREA_CLEANUP: "Quality cleanup pass after an Implementer step",
    AREA_DAG: "RFC-driven multi-agent DAG with merge coordination",
}

IDIOMS: Dict[str, str] = {
    AREA_SEQ: "Each step isolated in a fresh context; order matters; set -e propagates",
    AREA_REPL: "REPL appends responses to a session file (markdown-as-database)",
    AREA_INFINITE: "Orchestrator plans waves; each sub-agent gets a unique direction",
    AREA_PR: "Iterate across days with CI gates between PRs",
    AREA_CLEANUP: "Separate cleanup step instead of negative instructions",
    AREA_DAG: "RFC-driven DAG with a merge queue for parallel units",
}


def _no_isolation(code: str) -> bool:
    return bool(re.search(r"(?i)(pipeline|loop|step|agent)", code)) and bool(
        re.search(r"(?i)(autonomous|loop)", code)
    ) and not bool(re.search(r"(?i)(isolated|fresh.?context|separate|worktree)", code))


def _no_exit_code_propagation(code: str) -> bool:
    return bool(re.search(r"(?i)(pipeline|step|loop|claude -p)", code)) and bool(
        re.search(r"(?i)(chain|sequential|set.?e)", code)
    ) and not bool(re.search(r"(?i)(set.?e|exit.?code|propagate|stop.*failure)", code))


def _negative_instructions(code: str) -> bool:
    return bool(re.search(r"(?i)(don.?t|do.?not|never|avoid)", code)) and bool(
        re.search(r"(?i)(prompt|instruction|step)", code)
    ) and not bool(re.search(r"(?i)(cleanup|separate.*step|de.?sloppify)", code))


def _no_cleanup_pass(code: str) -> bool:
    return bool(re.search(r"(?i)(implement|build|implementer)", code)) and bool(
        re.search(r"(?i)(loop|pipeline|step)", code)
    ) and not bool(re.search(r"(?i)(cleanup|de.?sloppify|quality.?pass|review.*changed)", code))


def _no_model_routing(code: str) -> bool:
    return bool(re.search(r"(?i)(claude -p|step|loop|pipeline)", code)) and bool(
        re.search(r"(?i)(model|opus|sonnet|reasoning)", code)
    ) and not bool(re.search(r"(?i)(--model|route|opus|sonnet|haiku)", code))


def _no_quality_gate(code: str) -> bool:
    return bool(re.search(r"(?i)(loop|pipeline|continuous)", code)) and bool(
        re.search(r"(?i)(quality|gate|check|verify|build)", code)
    ) and not bool(re.search(r"(?i)(gate|quality.?gate|verify|build.?test)", code))


def _no_merge_coordination(code: str) -> bool:
    return bool(re.search(r"(?i)(parallel|dag|merge|multi.?agent)", code)) and bool(
        re.search(r"(?i)(rfc|feature|unit)", code)
    ) and bool(re.search(r"(?i)(no|without|missing)\s+(merge|coordination|queue)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "no_isolation": "Loop steps share context instead of fresh isolated contexts",
    "no_exit_code_propagation": "Pipeline does not propagate exit codes to stop on failure",
    "negative_instructions": "Negative instructions in prompts instead of a cleanup step",
    "no_cleanup_pass": "No quality cleanup pass after an Implementer step",
    "no_model_routing": "No model routing for different step types",
    "no_quality_gate": "Autonomous loop without a quality/verification gate",
    "no_merge_coordination": "Parallel DAG without merge coordination",
}
_ANTI_CHECKS = {
    "no_isolation": _no_isolation,
    "no_exit_code_propagation": _no_exit_code_propagation,
    "negative_instructions": _negative_instructions,
    "no_cleanup_pass": _no_cleanup_pass,
    "no_model_routing": _no_model_routing,
    "no_quality_gate": _no_quality_gate,
    "no_merge_coordination": _no_merge_coordination,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_SEQ: ("sequential", "sequential pipeline", "claude -p", "daily dev"),
        AREA_REPL: ("repl", "persistent repl", "claw", "session file"),
        AREA_INFINITE: ("infinite", "infinite agentic", "two-prompt", "orchestrator"),
        AREA_PR: ("pr loop", "continuous pr", "ci gate", "multi-day"),
        AREA_CLEANUP: ("de-sloppify", "de sloppify", "cleanup", "quality cleanup"),
        AREA_DAG: ("rfc", "dag", "merge queue", "multi-agent dag"),
    }
    for area in (AREA_SEQ, AREA_REPL, AREA_INFINITE, AREA_PR, AREA_CLEANUP, AREA_DAG):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_SEQ


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_SEQ])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


def autonomous_loops_patterns_sequential_pipeline_decision(ok: bool) -> dict:
    """Decide the sequential_pipeline decision.

    Grounded in the autonomous_loops_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"sequential_pipeline": bool, "reason": str}``.
    """
    if ok:
        return {"sequential_pipeline": True, "reason": "Each step isolated in a fresh context; order matters; set -e propagates"}
    return {"sequential_pipeline": False, "reason": "the sequential_pipeline idiom is not satisfied"}
def autonomous_loops_patterns_repl_decision(ok: bool) -> dict:
    """Decide the repl decision.

    Grounded in the autonomous_loops_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"repl": bool, "reason": str}``.
    """
    if ok:
        return {"repl": True, "reason": "REPL appends responses to a session file (markdown-as-database)"}
    return {"repl": False, "reason": "the repl idiom is not satisfied"}
def autonomous_loops_patterns_infinite_agentic_loop_decision(ok: bool) -> dict:
    """Decide the infinite_agentic_loop decision.

    Grounded in the autonomous_loops_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"infinite_agentic_loop": bool, "reason": str}``.
    """
    if ok:
        return {"infinite_agentic_loop": True, "reason": "Orchestrator plans waves; each sub-agent gets a unique direction"}
    return {"infinite_agentic_loop": False, "reason": "the infinite_agentic_loop idiom is not satisfied"}
def autonomous_loops_patterns_continuous_pr_loop_decision(ok: bool) -> dict:
    """Decide the continuous_pr_loop decision.

    Grounded in the autonomous_loops_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"continuous_pr_loop": bool, "reason": str}``.
    """
    if ok:
        return {"continuous_pr_loop": True, "reason": "Iterate across days with CI gates between PRs"}
    return {"continuous_pr_loop": False, "reason": "the continuous_pr_loop idiom is not satisfied"}
def autonomous_loops_patterns_de_sloppify_decision(ok: bool) -> dict:
    """Decide the de_sloppify decision.

    Grounded in the autonomous_loops_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"de_sloppify": bool, "reason": str}``.
    """
    if ok:
        return {"de_sloppify": True, "reason": "Separate cleanup step instead of negative instructions"}
    return {"de_sloppify": False, "reason": "the de_sloppify idiom is not satisfied"}
def autonomous_loops_patterns_rfc_driven_dag_decision(ok: bool) -> dict:
    """Decide the rfc_driven_dag decision.

    Grounded in the autonomous_loops_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"rfc_driven_dag": bool, "reason": str}``.
    """
    if ok:
        return {"rfc_driven_dag": True, "reason": "RFC-driven DAG with a merge queue for parallel units"}
    return {"rfc_driven_dag": False, "reason": "the rfc_driven_dag idiom is not satisfied"}
def autonomous_loops_patterns_anti_no_isolation_decision(clean: bool) -> dict:
    """Decide the autonomous_loops_patterns anti-no_isolation decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Loop steps share context instead of fresh isolated contexts"}
    return {"clean": False, "reason": "anti-pattern present: Loop steps share context instead of fresh isolated contexts"}
def autonomous_loops_patterns_anti_no_exit_code_propagation_decision(clean: bool) -> dict:
    """Decide the autonomous_loops_patterns anti-no_exit_code_propagation decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Pipeline does not propagate exit codes to stop on failure"}
    return {"clean": False, "reason": "anti-pattern present: Pipeline does not propagate exit codes to stop on failure"}
def autonomous_loops_patterns_anti_negative_instructions_decision(clean: bool) -> dict:
    """Decide the autonomous_loops_patterns anti-negative_instructions decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Negative instructions in prompts instead of a cleanup step"}
    return {"clean": False, "reason": "anti-pattern present: Negative instructions in prompts instead of a cleanup step"}
def autonomous_loops_patterns_anti_no_cleanup_pass_decision(clean: bool) -> dict:
    """Decide the autonomous_loops_patterns anti-no_cleanup_pass decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: No quality cleanup pass after an Implementer step"}
    return {"clean": False, "reason": "anti-pattern present: No quality cleanup pass after an Implementer step"}
def autonomous_loops_patterns_anti_no_model_routing_decision(clean: bool) -> dict:
    """Decide the autonomous_loops_patterns anti-no_model_routing decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: No model routing for different step types"}
    return {"clean": False, "reason": "anti-pattern present: No model routing for different step types"}
def autonomous_loops_patterns_anti_no_quality_gate_decision(clean: bool) -> dict:
    """Decide the autonomous_loops_patterns anti-no_quality_gate decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Autonomous loop without a quality/verification gate"}
    return {"clean": False, "reason": "anti-pattern present: Autonomous loop without a quality/verification gate"}
def autonomous_loops_patterns_anti_no_merge_coordination_decision(clean: bool) -> dict:
    """Decide the autonomous_loops_patterns anti-no_merge_coordination decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Parallel DAG without merge coordination"}
    return {"clean": False, "reason": "anti-pattern present: Parallel DAG without merge coordination"}


@dataclass(frozen=True)
class AutonomousLoopsReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_autonomous_loops_code(code: str) -> AutonomousLoopsReview:
    area = classify_pattern_area(code)
    return AutonomousLoopsReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: AutonomousLoopsReview) -> str:
    lines = ["# Autonomous Loops Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
