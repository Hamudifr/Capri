"""Continuous Agent Loop patterns core (S502).

Deterministic, stdlib-only model of ECC's `continuous-agent-loop` skill:
the v1.8+ canonical loop skill that supersedes `autonomous-loops`, with
loop selection (continuous-pr / rfc-dag / infinite / sequential), the
combined production stack (RFC decomposition + quality gates + eval
loop + session persistence), failure modes, and recovery controls. The
adoptable deterministic core is the **classification, idiom selection,
anti-pattern detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> loop area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (loop churn, same-root-cause retries, merge-queue
  stalls, cost drift, missing recovery, gate bypass);
* ``ContinuousAgentLoopReview`` / ``review_continuous_agent_loop_code(code)``
  -> a deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_SELECTION", "AREA_STACK", "AREA_FAILURE", "AREA_RECOVERY", "AREA_GATES",
    "AREA_EVAL", "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "ContinuousAgentLoopReview", "review_continuous_agent_loop_code",
    "format_review",
"continuous_agent_loop_patterns_loop_selection_decision", "continuous_agent_loop_patterns_combined_stack_decision", "continuous_agent_loop_patterns_failure_modes_decision", "continuous_agent_loop_patterns_recovery_decision", "continuous_agent_loop_patterns_quality_gates_decision", "continuous_agent_loop_patterns_eval_loop_decision", "continuous_agent_loop_patterns_anti_loop_churn_decision", "continuous_agent_loop_patterns_anti_same_root_cause_retries_decision", "continuous_agent_loop_patterns_anti_merge_queue_stall_decision", "continuous_agent_loop_patterns_anti_cost_drift_decision", "continuous_agent_loop_patterns_anti_missing_recovery_decision", "continuous_agent_loop_patterns_anti_gate_bypass_decision", ]

AREA_SELECTION = "loop_selection"
AREA_STACK = "combined_stack"
AREA_FAILURE = "failure_modes"
AREA_RECOVERY = "recovery"
AREA_GATES = "quality_gates"
AREA_EVAL = "eval_loop"

PATTERN_AREAS: Dict[str, str] = {
    AREA_SELECTION: "Loop selection: continuous-pr, rfc-dag, infinite, or sequential",
    AREA_STACK: "Combined stack: RFC decomposition + quality gates + eval loop + persistence",
    AREA_FAILURE: "Failure modes: churn, same-root-cause retries, queue stalls, cost drift",
    AREA_RECOVERY: "Recovery: freeze loop, harness audit, scope reduction, replay with criteria",
    AREA_GATES: "Quality gates before progress counts",
    AREA_EVAL: "Eval loop gating each iteration",
}

IDIOMS: Dict[str, str] = {
    AREA_SELECTION: "Pick the loop type from the selection flow before starting",
    AREA_STACK: "Compose RFC decomposition, quality gates, eval loop, and session persistence",
    AREA_FAILURE: "Name the failure mode before it happens; watch churn and cost drift",
    AREA_RECOVERY: "Freeze, audit, reduce scope, and replay with explicit acceptance criteria",
    AREA_GATES: "Gate progress on quality checks, never on velocity alone",
    AREA_EVAL: "Run the eval loop each iteration; no progress without a measurable signal",
}


def _loop_churn(code: str) -> bool:
    return bool(re.search(r"(?i)(loop|iteration)", code)) and bool(
        re.search(r"(?i)(churn|spin|no.?progress|no.?measurable)", code)
    ) and not bool(re.search(r"(?i)(gate|eval|progress.?metric)", code))


def _same_root_cause(code: str) -> bool:
    return bool(re.search(r"(?i)(retry|re-?run|retry)", code)) and bool(
        re.search(r"(?i)(same.?root|same.?cause|repeated)", code)
    ) and not bool(re.search(r"(?i)(root.?cause.*fix|diagnos|new.?approach)", code))


def _merge_queue_stall(code: str) -> bool:
    return bool(re.search(r"(?i)(merge.?queue|queue)", code)) and bool(
        re.search(r"(?i)(stall|stuck|blocked)", code)
    ) and not bool(re.search(r"(?i)(drain|resolve|unblock|prioritize)", code))


def _cost_drift(code: str) -> bool:
    return bool(re.search(r"(?i)(cost|budget|spend)", code)) and bool(
        re.search(r"(?i)(drift|unbounded|escalation)", code)
    ) and not bool(re.search(r"(?i)(has.*cap|capped|bounded|limited|backstopped)", code))


def _missing_recovery(code: str) -> bool:
    return bool(re.search(r"(?i)(loop|agent)", code)) and bool(
        re.search(r"(?i)(fail|error|break)", code)
    ) and not bool(re.search(r"(?i)(recover|freeze|audit|replay)", code))


def _gate_bypass(code: str) -> bool:
    return bool(re.search(r"(?i)(gate|quality)", code)) and bool(
        re.search(r"(?i)(skip|bypass|ignore)", code)
    ) and not bool(re.search(r"(?i)(honor|respect|enforce)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "loop_churn": "Loop spinning without measurable progress",
    "same_root_cause_retries": "Retrying the same root cause without a new approach",
    "merge_queue_stall": "Merge queue stalled with no drain action",
    "cost_drift": "Unbounded cost escalation with no backstop",
    "missing_recovery": "Loop failures with no recovery controls",
    "gate_bypass": "Quality gates skipped or bypassed",
}
_ANTI_CHECKS = {
    "loop_churn": _loop_churn,
    "same_root_cause_retries": _same_root_cause,
    "merge_queue_stall": _merge_queue_stall,
    "cost_drift": _cost_drift,
    "missing_recovery": _missing_recovery,
    "gate_bypass": _gate_bypass,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_SELECTION: ("loop selection", "selection flow", "loop type"),
        AREA_STACK: ("combined stack", "production stack", "rfc decomposition"),
        AREA_FAILURE: ("failure modes", "failure mode", "churn", "cost drift"),
        AREA_RECOVERY: ("recovery", "freeze loop", "harness audit", "replay"),
        AREA_GATES: ("quality gates", "gates", "quality gate"),
        AREA_EVAL: ("eval loop", "evaluation loop", "eval"),
    }
    for area in (AREA_SELECTION, AREA_STACK, AREA_FAILURE, AREA_RECOVERY, AREA_GATES, AREA_EVAL):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_SELECTION


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_SELECTION])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


def continuous_agent_loop_patterns_loop_selection_decision(ok: bool) -> dict:
    """Decide the loop_selection decision.

    Grounded in the continuous_agent_loop_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"loop_selection": bool, "reason": str}``.
    """
    if ok:
        return {"loop_selection": True, "reason": "Pick the loop type from the selection flow before starting"}
    return {"loop_selection": False, "reason": "the loop_selection idiom is not satisfied"}
def continuous_agent_loop_patterns_combined_stack_decision(ok: bool) -> dict:
    """Decide the combined_stack decision.

    Grounded in the continuous_agent_loop_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"combined_stack": bool, "reason": str}``.
    """
    if ok:
        return {"combined_stack": True, "reason": "Compose RFC decomposition, quality gates, eval loop, and session persistence"}
    return {"combined_stack": False, "reason": "the combined_stack idiom is not satisfied"}
def continuous_agent_loop_patterns_failure_modes_decision(ok: bool) -> dict:
    """Decide the failure_modes decision.

    Grounded in the continuous_agent_loop_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"failure_modes": bool, "reason": str}``.
    """
    if ok:
        return {"failure_modes": True, "reason": "Name the failure mode before it happens; watch churn and cost drift"}
    return {"failure_modes": False, "reason": "the failure_modes idiom is not satisfied"}
def continuous_agent_loop_patterns_recovery_decision(ok: bool) -> dict:
    """Decide the recovery decision.

    Grounded in the continuous_agent_loop_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"recovery": bool, "reason": str}``.
    """
    if ok:
        return {"recovery": True, "reason": "Freeze, audit, reduce scope, and replay with explicit acceptance criteria"}
    return {"recovery": False, "reason": "the recovery idiom is not satisfied"}
def continuous_agent_loop_patterns_quality_gates_decision(ok: bool) -> dict:
    """Decide the quality_gates decision.

    Grounded in the continuous_agent_loop_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"quality_gates": bool, "reason": str}``.
    """
    if ok:
        return {"quality_gates": True, "reason": "Gate progress on quality checks, never on velocity alone"}
    return {"quality_gates": False, "reason": "the quality_gates idiom is not satisfied"}
def continuous_agent_loop_patterns_eval_loop_decision(ok: bool) -> dict:
    """Decide the eval_loop decision.

    Grounded in the continuous_agent_loop_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"eval_loop": bool, "reason": str}``.
    """
    if ok:
        return {"eval_loop": True, "reason": "Run the eval loop each iteration; no progress without a measurable signal"}
    return {"eval_loop": False, "reason": "the eval_loop idiom is not satisfied"}
def continuous_agent_loop_patterns_anti_loop_churn_decision(clean: bool) -> dict:
    """Decide the continuous_agent_loop_patterns anti-loop_churn decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Loop spinning without measurable progress"}
    return {"clean": False, "reason": "anti-pattern present: Loop spinning without measurable progress"}
def continuous_agent_loop_patterns_anti_same_root_cause_retries_decision(clean: bool) -> dict:
    """Decide the continuous_agent_loop_patterns anti-same_root_cause_retries decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Retrying the same root cause without a new approach"}
    return {"clean": False, "reason": "anti-pattern present: Retrying the same root cause without a new approach"}
def continuous_agent_loop_patterns_anti_merge_queue_stall_decision(clean: bool) -> dict:
    """Decide the continuous_agent_loop_patterns anti-merge_queue_stall decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Merge queue stalled with no drain action"}
    return {"clean": False, "reason": "anti-pattern present: Merge queue stalled with no drain action"}
def continuous_agent_loop_patterns_anti_cost_drift_decision(clean: bool) -> dict:
    """Decide the continuous_agent_loop_patterns anti-cost_drift decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Unbounded cost escalation with no backstop"}
    return {"clean": False, "reason": "anti-pattern present: Unbounded cost escalation with no backstop"}
def continuous_agent_loop_patterns_anti_missing_recovery_decision(clean: bool) -> dict:
    """Decide the continuous_agent_loop_patterns anti-missing_recovery decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Loop failures with no recovery controls"}
    return {"clean": False, "reason": "anti-pattern present: Loop failures with no recovery controls"}
def continuous_agent_loop_patterns_anti_gate_bypass_decision(clean: bool) -> dict:
    """Decide the continuous_agent_loop_patterns anti-gate_bypass decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Quality gates skipped or bypassed"}
    return {"clean": False, "reason": "anti-pattern present: Quality gates skipped or bypassed"}


@dataclass(frozen=True)
class ContinuousAgentLoopReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_continuous_agent_loop_code(code: str) -> ContinuousAgentLoopReview:
    area = classify_pattern_area(code)
    return ContinuousAgentLoopReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: ContinuousAgentLoopReview) -> str:
    lines = ["# Continuous Agent Loop Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
