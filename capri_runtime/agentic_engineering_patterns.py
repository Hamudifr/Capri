"""Agentic Engineering patterns core (S478).

Deterministic, stdlib-only model of ECC's `agentic-engineering` skill:
operating as an agentic engineer using eval-first execution,
decomposition, and cost-aware model routing. The adoptable deterministic
core is the **classification, idiom selection, anti-pattern detection,
and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> principle area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (no completion criteria, no eval-first loop, unbounded
  units, no model routing, style-only review, misread tool results,
  no cost discipline);
* ``AgenticEngineeringReview`` / ``review_agentic_engineering_code(code)``
  -> a deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_COMPLETION", "AREA_EVAL", "AREA_DECOMPOSE", "AREA_ROUTING",
    "AREA_REVIEW", "AREA_TOOLS", "AREA_COST", "PATTERN_AREAS", "IDIOMS",
    "ANTI_PATTERNS", "classify_pattern_area", "select_idiom",
    "detect_anti_pattern", "AgenticEngineeringReview",
    "review_agentic_engineering_code", "format_review",
"agentic_engineering_patterns_completion_criteria_decision", "agentic_engineering_patterns_eval_first_loop_decision", "agentic_engineering_patterns_task_decomposition_decision", "agentic_engineering_patterns_model_routing_decision", "agentic_engineering_patterns_review_focus_decision", "agentic_engineering_patterns_tool_result_interpretation_decision", "agentic_engineering_patterns_cost_discipline_decision", "agentic_engineering_patterns_anti_no_completion_criteria_decision", "agentic_engineering_patterns_anti_no_eval_first_loop_decision", "agentic_engineering_patterns_anti_unbounded_units_decision", "agentic_engineering_patterns_anti_no_model_routing_decision", "agentic_engineering_patterns_anti_style_only_review_decision", "agentic_engineering_patterns_anti_misread_tool_result_decision", "agentic_engineering_patterns_anti_no_cost_discipline_decision", ]

AREA_COMPLETION = "completion_criteria"
AREA_EVAL = "eval_first_loop"
AREA_DECOMPOSE = "task_decomposition"
AREA_ROUTING = "model_routing"
AREA_REVIEW = "review_focus"
AREA_TOOLS = "tool_result_interpretation"
AREA_COST = "cost_discipline"

PATTERN_AREAS: Dict[str, str] = {
    AREA_COMPLETION: "Defining completion criteria before execution",
    AREA_EVAL: "Eval-first loop: baseline, execute, re-run, compare deltas",
    AREA_DECOMPOSE: "15-minute independently-verifiable work units",
    AREA_ROUTING: "Model tier routing by task complexity (Haiku/Sonnet/Opus)",
    AREA_REVIEW: "Review AI-generated code for invariants, security, coupling",
    AREA_TOOLS: "Interpreting tool results before comparing data",
    AREA_COST: "Per-task cost tracking and tier escalation discipline",
}

IDIOMS: Dict[str, str] = {
    AREA_COMPLETION: "Define capability/regression evals and completion criteria up front",
    AREA_EVAL: "Capture baseline failure signatures, execute, re-run evals, compare deltas",
    AREA_DECOMPOSE: "Break into independently-verifiable units with a single dominant risk",
    AREA_ROUTING: "Route Haiku/Sonnet/Opus by complexity; escalate only on a reasoning gap",
    AREA_REVIEW: "Review invariants, error boundaries, security assumptions, rollout risk",
    AREA_TOOLS: "Check envelope, decode status, then compare fields",
    AREA_COST: "Track model, token estimate, retries, wall-clock, success per task",
}


def _no_completion_criteria(code: str) -> bool:
    return bool(re.search(r"(?i)(execute|implement|build|run)", code)) and bool(
        re.search(r"(?i)(agent|automat)", code)
    ) and not bool(re.search(r"(?i)(completion|done.?condition|acceptance|criteria)", code))


def _no_eval_first(code: str) -> bool:
    return bool(re.search(r"(?i)(implement|execute|build|run)", code)) and bool(
        re.search(r"(?i)(agent|engineering)", code)
    ) and not bool(re.search(r"(?i)(eval|baseline|regression|delta)", code))


def _unbounded_units(code: str) -> bool:
    return bool(re.search(r"(?i)(decompose|unit|task|work)", code)) and bool(
        re.search(r"(?i)(agent|engineering)", code)
    ) and not bool(re.search(r"(?i)(15.?minute|verifiable|dominant.?risk|done.?condition)", code))


def _no_model_routing(code: str) -> bool:
    return bool(re.search(r"(?i)(model|tier|sonnet|opus|haiku|routing)", code)) and bool(
        re.search(r"(?i)(task|complex|cost)", code)
    ) and not bool(re.search(r"(?i)(route|haiku|sonnet|opus|tier)", code))


def _style_only_review(code: str) -> bool:
    return bool(re.search(r"(?i)(review|style|format|lint)", code)) and bool(
        re.search(r"(?i)(ai.?generated|agent.?code|generated)", code)
    ) and not bool(re.search(r"(?i)(invariant|security|auth|error.?bound|coupling)", code))


def _misread_tool_result(code: str) -> bool:
    return bool(re.search(r"(?i)(tool|result|response|document)", code)) and bool(
        re.search(r"(?i)(compare|read|check)", code)
    ) and not bool(re.search(r"(?i)(envelope|decode|status|isError|contract)", code))


def _no_cost_discipline(code: str) -> bool:
    return bool(re.search(r"(?i)(task|run|execute|model)", code)) and bool(
        re.search(r"(?i)(agent|engineering)", code)
    ) and not bool(re.search(r"(?i)(cost|token|wall.?clock|spend|escalate)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "no_completion_criteria": "No completion criteria defined before execution",
    "no_eval_first_loop": "Implementation without an eval-first loop",
    "unbounded_units": "Work not decomposed into verifiable 15-minute units",
    "no_model_routing": "No model tier routing by task complexity",
    "style_only_review": "Review focused only on style, not behavior",
    "misread_tool_result": "Tool results compared before interpreting the envelope/status",
    "no_cost_discipline": "No per-task cost/token tracking",
}
_ANTI_CHECKS = {
    "no_completion_criteria": _no_completion_criteria,
    "no_eval_first_loop": _no_eval_first,
    "unbounded_units": _unbounded_units,
    "no_model_routing": _no_model_routing,
    "style_only_review": _style_only_review,
    "misread_tool_result": _misread_tool_result,
    "no_cost_discipline": _no_cost_discipline,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_COMPLETION: ("completion criteria", "done condition", "acceptance"),
        AREA_EVAL: ("eval-first", "eval first", "eval loop", "baseline", "regression eval"),
        AREA_DECOMPOSE: ("decomposition", "15-minute", "work unit", "decompose"),
        AREA_ROUTING: ("model routing", "model tier", "haiku", "sonnet", "opus"),
        AREA_REVIEW: ("review", "review focus", "ai-generated code"),
        AREA_TOOLS: ("tool result", "interpret", "envelope", "decode"),
        AREA_COST: ("cost", "cost discipline", "token estimate", "escalate"),
    }
    for area in (AREA_COMPLETION, AREA_EVAL, AREA_DECOMPOSE, AREA_ROUTING, AREA_REVIEW, AREA_TOOLS, AREA_COST):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_COMPLETION


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_COMPLETION])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


def agentic_engineering_patterns_completion_criteria_decision(ok: bool) -> dict:
    """Decide the completion_criteria decision.

    Grounded in the agentic_engineering_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"completion_criteria": bool, "reason": str}``.
    """
    if ok:
        return {"completion_criteria": True, "reason": "Define capability/regression evals and completion criteria up front"}
    return {"completion_criteria": False, "reason": "the completion_criteria idiom is not satisfied"}
def agentic_engineering_patterns_eval_first_loop_decision(ok: bool) -> dict:
    """Decide the eval_first_loop decision.

    Grounded in the agentic_engineering_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"eval_first_loop": bool, "reason": str}``.
    """
    if ok:
        return {"eval_first_loop": True, "reason": "Capture baseline failure signatures, execute, re-run evals, compare deltas"}
    return {"eval_first_loop": False, "reason": "the eval_first_loop idiom is not satisfied"}
def agentic_engineering_patterns_task_decomposition_decision(ok: bool) -> dict:
    """Decide the task_decomposition decision.

    Grounded in the agentic_engineering_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"task_decomposition": bool, "reason": str}``.
    """
    if ok:
        return {"task_decomposition": True, "reason": "Break into independently-verifiable units with a single dominant risk"}
    return {"task_decomposition": False, "reason": "the task_decomposition idiom is not satisfied"}
def agentic_engineering_patterns_model_routing_decision(ok: bool) -> dict:
    """Decide the model_routing decision.

    Grounded in the agentic_engineering_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"model_routing": bool, "reason": str}``.
    """
    if ok:
        return {"model_routing": True, "reason": "Route Haiku/Sonnet/Opus by complexity; escalate only on a reasoning gap"}
    return {"model_routing": False, "reason": "the model_routing idiom is not satisfied"}
def agentic_engineering_patterns_review_focus_decision(ok: bool) -> dict:
    """Decide the review_focus decision.

    Grounded in the agentic_engineering_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"review_focus": bool, "reason": str}``.
    """
    if ok:
        return {"review_focus": True, "reason": "Review invariants, error boundaries, security assumptions, rollout risk"}
    return {"review_focus": False, "reason": "the review_focus idiom is not satisfied"}
def agentic_engineering_patterns_tool_result_interpretation_decision(ok: bool) -> dict:
    """Decide the tool_result_interpretation decision.

    Grounded in the agentic_engineering_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"tool_result_interpretation": bool, "reason": str}``.
    """
    if ok:
        return {"tool_result_interpretation": True, "reason": "Check envelope, decode status, then compare fields"}
    return {"tool_result_interpretation": False, "reason": "the tool_result_interpretation idiom is not satisfied"}
def agentic_engineering_patterns_cost_discipline_decision(ok: bool) -> dict:
    """Decide the cost_discipline decision.

    Grounded in the agentic_engineering_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"cost_discipline": bool, "reason": str}``.
    """
    if ok:
        return {"cost_discipline": True, "reason": "Track model, token estimate, retries, wall-clock, success per task"}
    return {"cost_discipline": False, "reason": "the cost_discipline idiom is not satisfied"}
def agentic_engineering_patterns_anti_no_completion_criteria_decision(clean: bool) -> dict:
    """Decide the agentic_engineering_patterns anti-no_completion_criteria decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: No completion criteria defined before execution"}
    return {"clean": False, "reason": "anti-pattern present: No completion criteria defined before execution"}
def agentic_engineering_patterns_anti_no_eval_first_loop_decision(clean: bool) -> dict:
    """Decide the agentic_engineering_patterns anti-no_eval_first_loop decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Implementation without an eval-first loop"}
    return {"clean": False, "reason": "anti-pattern present: Implementation without an eval-first loop"}
def agentic_engineering_patterns_anti_unbounded_units_decision(clean: bool) -> dict:
    """Decide the agentic_engineering_patterns anti-unbounded_units decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Work not decomposed into verifiable 15-minute units"}
    return {"clean": False, "reason": "anti-pattern present: Work not decomposed into verifiable 15-minute units"}
def agentic_engineering_patterns_anti_no_model_routing_decision(clean: bool) -> dict:
    """Decide the agentic_engineering_patterns anti-no_model_routing decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: No model tier routing by task complexity"}
    return {"clean": False, "reason": "anti-pattern present: No model tier routing by task complexity"}
def agentic_engineering_patterns_anti_style_only_review_decision(clean: bool) -> dict:
    """Decide the agentic_engineering_patterns anti-style_only_review decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Review focused only on style, not behavior"}
    return {"clean": False, "reason": "anti-pattern present: Review focused only on style, not behavior"}
def agentic_engineering_patterns_anti_misread_tool_result_decision(clean: bool) -> dict:
    """Decide the agentic_engineering_patterns anti-misread_tool_result decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Tool results compared before interpreting the envelope/status"}
    return {"clean": False, "reason": "anti-pattern present: Tool results compared before interpreting the envelope/status"}
def agentic_engineering_patterns_anti_no_cost_discipline_decision(clean: bool) -> dict:
    """Decide the agentic_engineering_patterns anti-no_cost_discipline decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: No per-task cost/token tracking"}
    return {"clean": False, "reason": "anti-pattern present: No per-task cost/token tracking"}


@dataclass(frozen=True)
class AgenticEngineeringReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_agentic_engineering_code(code: str) -> AgenticEngineeringReview:
    area = classify_pattern_area(code)
    return AgenticEngineeringReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: AgenticEngineeringReview) -> str:
    lines = ["# Agentic Engineering Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
