"""Agent Harness Construction patterns core (S472).

Deterministic, stdlib-only model of ECC's `agent-harness-construction`
skill: designing and optimizing AI agent action spaces, tool
definitions, and observation formatting for higher completion rates.
The adoptable deterministic core is the **classification, idiom
selection, anti-pattern detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> harness area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (overlapping tools, opaque output, error-only output,
  context overloading, no completion check, catch-all tools);
* ``AgentHarnessConstructionReview`` / ``review_agent_harness_construction_code(code)``
  -> a deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_ACTION", "AREA_OBSERVATION", "AREA_RECOVERY", "AREA_CONTEXT",
    "AREA_ARCH", "AREA_VERIFY", "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "AgentHarnessConstructionReview", "review_agent_harness_construction_code",
    "format_review",
"agent_harness_construction_patterns_action_space_decision", "agent_harness_construction_patterns_observation_design_decision", "agent_harness_construction_patterns_error_recovery_decision", "agent_harness_construction_patterns_context_budgeting_decision", "agent_harness_construction_patterns_architecture_pattern_decision", "agent_harness_construction_patterns_completion_verification_decision", "agent_harness_construction_patterns_anti_overlapping_tools_decision", "agent_harness_construction_patterns_anti_opaque_output_decision", "agent_harness_construction_patterns_anti_error_only_output_decision", "agent_harness_construction_patterns_anti_context_overloading_decision", "agent_harness_construction_patterns_anti_no_completion_check_decision", "agent_harness_construction_patterns_anti_catch_all_tool_decision", ]

AREA_ACTION = "action_space"
AREA_OBSERVATION = "observation_design"
AREA_RECOVERY = "error_recovery"
AREA_CONTEXT = "context_budgeting"
AREA_ARCH = "architecture_pattern"
AREA_VERIFY = "completion_verification"

PATTERN_AREAS: Dict[str, str] = {
    AREA_ACTION: "Action space design: stable tool names, schema-first inputs",
    AREA_OBSERVATION: "Observation formatting with status, summary, next actions",
    AREA_RECOVERY: "Error recovery contracts with root cause and retry guidance",
    AREA_CONTEXT: "Context budgeting and compaction at phase boundaries",
    AREA_ARCH: "ReAct / function-calling / hybrid architecture selection",
    AREA_VERIFY: "Narrow completion checks before worker execution",
}

IDIOMS: Dict[str, str] = {
    AREA_ACTION: "Stable explicit tool names with schema-first narrow inputs",
    AREA_OBSERVATION: "Every tool response carries status, summary, next_actions, artifacts",
    AREA_RECOVERY: "Every error path includes root cause hint, safe retry, stop condition",
    AREA_CONTEXT: "Keep system prompt minimal; compact at phase boundaries, not token thresholds",
    AREA_ARCH: "Hybrid: ReAct planning plus typed tool execution",
    AREA_VERIFY: "Define a narrow completion check before the worker starts",
}


def _overlapping_tools(code: str) -> bool:
    return bool(re.search(r"(?i)(tool|action|granularity)", code)) and bool(
        re.search(r"(?i)(overlap|catch.?all|too.?many|redundant)", code)
    ) and not bool(re.search(r"(?i)(micro.?tool|medium.?tool|distinct|scoped)", code))


def _opaque_output(code: str) -> bool:
    return bool(re.search(r"(?i)(tool|output|response|observation)", code)) and bool(
        re.search(r"(?i)(opaque|raw|no.?recovery|unclear)", code)
    ) and not bool(re.search(r"(?i)(status|summary|next.?actions|artifacts)", code))


def _error_only_output(code: str) -> bool:
    return bool(re.search(r"(?i)(error|exception|failure)", code)) and bool(
        re.search(r"(?i)(output|response|return)", code)
    ) and bool(re.search(r"(?i)(no\s+(next|recovery|hint|retry|stop)|without\s+(next|recovery|hint|retry|stop)|error.?only)", code))


def _context_overloading(code: str) -> bool:
    return bool(re.search(r"(?i)(context|prompt|guidance|reference)", code)) and bool(
        re.search(r"(?i)(overload|inline|too.?long|irrelevant|bloat)", code)
    ) and not bool(re.search(r"(?i)(minimal|invariant|on.?demand|compact|file.?reference)", code))


def _no_completion_check(code: str) -> bool:
    return bool(re.search(r"(?i)(worker|task|execute|run)", code)) and bool(
        re.search(r"(?i)(completion|done|verify|check)", code)
    ) and not bool(re.search(r"(?i)(completion.?check|done.?condition|verified|validation)", code))


def _catch_all_tool(code: str) -> bool:
    return bool(re.search(r"(?i)(catch.?all|generic.?tool|do.?everything|universal)", code)) and bool(
        re.search(r"(?i)(tool|action)", code)
    ) and not bool(re.search(r"(?i)(isolation.?impossible|micro|scoped)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "overlapping_tools": "Tools with overlapping semantics and no clear granularity",
    "opaque_output": "Tool output lacks recovery hints",
    "error_only_output": "Error output without next steps or recovery",
    "context_overloading": "Context overloaded with irrelevant references",
    "no_completion_check": "No narrow completion check defined before execution",
    "catch_all_tool": "Catch-all tool used where isolation was possible",
}
_ANTI_CHECKS = {
    "overlapping_tools": _overlapping_tools,
    "opaque_output": _opaque_output,
    "error_only_output": _error_only_output,
    "context_overloading": _context_overloading,
    "no_completion_check": _no_completion_check,
    "catch_all_tool": _catch_all_tool,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_ACTION: ("action space", "tool name", "tool definition", "action space design"),
        AREA_OBSERVATION: ("observation", "tool response", "response formatting"),
        AREA_RECOVERY: ("error recovery", "recovery contract", "retry", "error path"),
        AREA_CONTEXT: ("context budget", "compaction", "system prompt", "context"),
        AREA_ARCH: ("react", "function calling", "architecture", "hybrid"),
        AREA_VERIFY: ("completion check", "verification", "done condition"),
    }
    for area in (AREA_ACTION, AREA_OBSERVATION, AREA_RECOVERY, AREA_CONTEXT, AREA_ARCH, AREA_VERIFY):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_ACTION


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_ACTION])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


def agent_harness_construction_patterns_action_space_decision(ok: bool) -> dict:
    """Decide the action_space decision.

    Grounded in the agent_harness_construction_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"action_space": bool, "reason": str}``.
    """
    if ok:
        return {"action_space": True, "reason": "Stable explicit tool names with schema-first narrow inputs"}
    return {"action_space": False, "reason": "the action_space idiom is not satisfied"}
def agent_harness_construction_patterns_observation_design_decision(ok: bool) -> dict:
    """Decide the observation_design decision.

    Grounded in the agent_harness_construction_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"observation_design": bool, "reason": str}``.
    """
    if ok:
        return {"observation_design": True, "reason": "Every tool response carries status, summary, next_actions, artifacts"}
    return {"observation_design": False, "reason": "the observation_design idiom is not satisfied"}
def agent_harness_construction_patterns_error_recovery_decision(ok: bool) -> dict:
    """Decide the error_recovery decision.

    Grounded in the agent_harness_construction_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"error_recovery": bool, "reason": str}``.
    """
    if ok:
        return {"error_recovery": True, "reason": "Every error path includes root cause hint, safe retry, stop condition"}
    return {"error_recovery": False, "reason": "the error_recovery idiom is not satisfied"}
def agent_harness_construction_patterns_context_budgeting_decision(ok: bool) -> dict:
    """Decide the context_budgeting decision.

    Grounded in the agent_harness_construction_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"context_budgeting": bool, "reason": str}``.
    """
    if ok:
        return {"context_budgeting": True, "reason": "Keep system prompt minimal; compact at phase boundaries, not token thresholds"}
    return {"context_budgeting": False, "reason": "the context_budgeting idiom is not satisfied"}
def agent_harness_construction_patterns_architecture_pattern_decision(ok: bool) -> dict:
    """Decide the architecture_pattern decision.

    Grounded in the agent_harness_construction_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"architecture_pattern": bool, "reason": str}``.
    """
    if ok:
        return {"architecture_pattern": True, "reason": "Hybrid: ReAct planning plus typed tool execution"}
    return {"architecture_pattern": False, "reason": "the architecture_pattern idiom is not satisfied"}
def agent_harness_construction_patterns_completion_verification_decision(ok: bool) -> dict:
    """Decide the completion_verification decision.

    Grounded in the agent_harness_construction_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"completion_verification": bool, "reason": str}``.
    """
    if ok:
        return {"completion_verification": True, "reason": "Define a narrow completion check before the worker starts"}
    return {"completion_verification": False, "reason": "the completion_verification idiom is not satisfied"}
def agent_harness_construction_patterns_anti_overlapping_tools_decision(clean: bool) -> dict:
    """Decide the agent_harness_construction_patterns anti-overlapping_tools decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Tools with overlapping semantics and no clear granularity"}
    return {"clean": False, "reason": "anti-pattern present: Tools with overlapping semantics and no clear granularity"}
def agent_harness_construction_patterns_anti_opaque_output_decision(clean: bool) -> dict:
    """Decide the agent_harness_construction_patterns anti-opaque_output decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Tool output lacks recovery hints"}
    return {"clean": False, "reason": "anti-pattern present: Tool output lacks recovery hints"}
def agent_harness_construction_patterns_anti_error_only_output_decision(clean: bool) -> dict:
    """Decide the agent_harness_construction_patterns anti-error_only_output decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Error output without next steps or recovery"}
    return {"clean": False, "reason": "anti-pattern present: Error output without next steps or recovery"}
def agent_harness_construction_patterns_anti_context_overloading_decision(clean: bool) -> dict:
    """Decide the agent_harness_construction_patterns anti-context_overloading decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Context overloaded with irrelevant references"}
    return {"clean": False, "reason": "anti-pattern present: Context overloaded with irrelevant references"}
def agent_harness_construction_patterns_anti_no_completion_check_decision(clean: bool) -> dict:
    """Decide the agent_harness_construction_patterns anti-no_completion_check decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: No narrow completion check defined before execution"}
    return {"clean": False, "reason": "anti-pattern present: No narrow completion check defined before execution"}
def agent_harness_construction_patterns_anti_catch_all_tool_decision(clean: bool) -> dict:
    """Decide the agent_harness_construction_patterns anti-catch_all_tool decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Catch-all tool used where isolation was possible"}
    return {"clean": False, "reason": "anti-pattern present: Catch-all tool used where isolation was possible"}


@dataclass(frozen=True)
class AgentHarnessConstructionReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_agent_harness_construction_code(code: str) -> AgentHarnessConstructionReview:
    area = classify_pattern_area(code)
    return AgentHarnessConstructionReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: AgentHarnessConstructionReview) -> str:
    lines = ["# Agent Harness Construction Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
