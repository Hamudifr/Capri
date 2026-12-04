"""Agent Architecture Audit patterns core (S470).

Deterministic, stdlib-only model of ECC's `agent-architecture-audit`
skill: a full-stack diagnostic for agent/LLM applications that audits
the 12-layer agent stack for wrapper regression, memory pollution,
tool discipline failures, hidden repair loops, and rendering
corruption. The adoptable deterministic core is the **classification,
idiom selection, anti-pattern detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> audit layer;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended audit technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (wrapper regression, memory contamination, tool
  discipline failure, rendering corruption, hidden agent layers);
* ``AgentArchitectureAuditReview`` / ``review_agent_architecture_audit_code(code)``
  -> a deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_WRAPPER", "AREA_MEMORY", "AREA_TOOLS", "AREA_RENDER",
    "AREA_HIDDEN", "AREA_EVIDENCE", "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "AgentArchitectureAuditReview", "review_agent_architecture_audit_code",
    "format_review",
"agent_architecture_audit_patterns_wrapper_regression_decision", "agent_architecture_audit_patterns_memory_contamination_decision", "agent_architecture_audit_patterns_tool_discipline_decision", "agent_architecture_audit_patterns_rendering_corruption_decision", "agent_architecture_audit_patterns_hidden_agent_layers_decision", "agent_architecture_audit_patterns_evidence_gathering_decision", "agent_architecture_audit_patterns_anti_wrapper_regression_decision", "agent_architecture_audit_patterns_anti_memory_contamination_decision", "agent_architecture_audit_patterns_anti_tool_discipline_failure_decision", "agent_architecture_audit_patterns_anti_rendering_corruption_decision", "agent_architecture_audit_patterns_anti_hidden_agent_layers_decision", "agent_architecture_audit_patterns_anti_no_evidence_gathering_decision", ]

AREA_WRAPPER = "wrapper_regression"
AREA_MEMORY = "memory_contamination"
AREA_TOOLS = "tool_discipline"
AREA_RENDER = "rendering_corruption"
AREA_HIDDEN = "hidden_agent_layers"
AREA_EVIDENCE = "evidence_gathering"

PATTERN_AREAS: Dict[str, str] = {
    AREA_WRAPPER: "Wrapper layers that degrade base-model answers",
    AREA_MEMORY: "Long-term/session memory leaking across conversations",
    AREA_TOOLS: "Tool declarations not enforced in code; hallucinated execution",
    AREA_RENDER: "Transport/platform mutating a valid internal answer",
    AREA_HIDDEN: "Silent repair/retry/re-summarization agents without contracts",
    AREA_EVIDENCE: "Evidence collection and failure mapping across the stack",
}

IDIOMS: Dict[str, str] = {
    AREA_WRAPPER: "Compare playground answer to wrapper answer; code-first fixes, not prompt edits",
    AREA_MEMORY: "Tighten memory admission so user corrections override agent assertions",
    AREA_TOOLS: "Code-gate tool requirements instead of expressing them only in prompt text",
    AREA_RENDER: "Pass-through delivery; convert to typed JSON envelopes instead of freeform prose",
    AREA_HIDDEN: "Make fallback explicit with contracts; remove or narrow hidden repair agents",
    AREA_EVIDENCE: "Severity-rank findings with layer, mechanism, root cause, and evidence",
}


def _wrapper_regression(code: str) -> bool:
    return bool(re.search(r"(?i)(wrapper|prompt.?layer|degrade|worse|regress)", code)) and bool(
        re.search(r"(?i)(system prompt|prompt template|wrap|middleware)", code)
    ) and not bool(re.search(r"(?i)(compare.?to|playground|pass.?through|verified.?against)", code))


def _memory_contamination(code: str) -> bool:
    return bool(re.search(r"(?i)(memory|history|recall|distill|context)", code)) and bool(
        re.search(r"(?i)(leak|pollut|stale|stale.?context|old.?topic)", code)
    ) and not bool(re.search(r"(?i)(admission|correction.?priority|tighten|prune)", code))


def _tool_discipline_failure(code: str) -> bool:
    return bool(re.search(r"(?i)(tool|tool_call|tool_use|must.*tool|required.*call)", code)) and bool(
        re.search(r"(?i)(skip|hallucinat|ignore|not.?enforce|prompt.only)", code)
    ) and not bool(re.search(r"(?i)(code.gate|enforce|validate.*tool|call.*enforce)", code))


def _rendering_corruption(code: str) -> bool:
    return bool(re.search(r"(?i)(render|transport|markdown|json.?parse|stream|deliver)", code)) and bool(
        re.search(r"(?i)(corrupt|mutate|broken|fragment|rewrite)", code)
    ) and not bool(re.search(r"(?i)(pass.?through|envelope|typed|verify.*output)", code))


def _hidden_agent_layers(code: str) -> bool:
    return bool(re.search(r"(?i)(fallback|retry|repair|re.?prompt|auto.fix|smoothing)", code)) and bool(
        re.search(r"(?i)(llm|model|second.?pass|hidden|silent)", code)
    ) and not bool(re.search(r"(?i)(with.?a?.?contract|explicit.?contract|has.?contract|observable|logged)", code))


def _no_evidence_gathering(code: str) -> bool:
    return bool(re.search(r"(?i)(audit|diagnose|finding|severity)", code)) and bool(
        re.search(r"(?i)(guess|assume|no.?evidence|without.?log)", code)
    ) and not bool(re.search(r"(?i)(evidence|log:|file:|line|trace|capture)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "wrapper_regression": "Wrapper layers degrade base-model answers",
    "memory_contamination": "Stale/polluted memory leaks into new conversations",
    "tool_discipline_failure": "Tools declared in prompt but not enforced in code",
    "rendering_corruption": "Transport/rendering layer mutates a valid answer",
    "hidden_agent_layers": "Hidden repair/retry agents run without explicit contracts",
    "no_evidence_gathering": "Audit findings without file/log evidence references",
}
_ANTI_CHECKS = {
    "wrapper_regression": _wrapper_regression,
    "memory_contamination": _memory_contamination,
    "tool_discipline_failure": _tool_discipline_failure,
    "rendering_corruption": _rendering_corruption,
    "hidden_agent_layers": _hidden_agent_layers,
    "no_evidence_gathering": _no_evidence_gathering,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_WRAPPER: ("wrapper", "prompt layer", "degrade", "regression"),
        AREA_MEMORY: ("memory", "history", "stale context", "recall", "distillation"),
        AREA_TOOLS: ("tool", "tool call", "tool discipline", "hallucinated execution"),
        AREA_RENDER: ("rendering", "transport", "markdown", "streaming", "delivery"),
        AREA_HIDDEN: ("hidden", "repair loop", "retry agent", "fallback", "second pass"),
        AREA_EVIDENCE: ("evidence", "audit workflow", "finding", "severity"),
    }
    for area in (AREA_WRAPPER, AREA_MEMORY, AREA_TOOLS, AREA_RENDER, AREA_HIDDEN, AREA_EVIDENCE):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_EVIDENCE


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_EVIDENCE])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


def agent_architecture_audit_patterns_wrapper_regression_decision(ok: bool) -> dict:
    """Decide the wrapper_regression decision.

    Grounded in the agent_architecture_audit_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"wrapper_regression": bool, "reason": str}``.
    """
    if ok:
        return {"wrapper_regression": True, "reason": "Compare playground answer to wrapper answer; code-first fixes, not prompt edits"}
    return {"wrapper_regression": False, "reason": "the wrapper_regression idiom is not satisfied"}
def agent_architecture_audit_patterns_memory_contamination_decision(ok: bool) -> dict:
    """Decide the memory_contamination decision.

    Grounded in the agent_architecture_audit_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"memory_contamination": bool, "reason": str}``.
    """
    if ok:
        return {"memory_contamination": True, "reason": "Tighten memory admission so user corrections override agent assertions"}
    return {"memory_contamination": False, "reason": "the memory_contamination idiom is not satisfied"}
def agent_architecture_audit_patterns_tool_discipline_decision(ok: bool) -> dict:
    """Decide the tool_discipline decision.

    Grounded in the agent_architecture_audit_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"tool_discipline": bool, "reason": str}``.
    """
    if ok:
        return {"tool_discipline": True, "reason": "Code-gate tool requirements instead of expressing them only in prompt text"}
    return {"tool_discipline": False, "reason": "the tool_discipline idiom is not satisfied"}
def agent_architecture_audit_patterns_rendering_corruption_decision(ok: bool) -> dict:
    """Decide the rendering_corruption decision.

    Grounded in the agent_architecture_audit_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"rendering_corruption": bool, "reason": str}``.
    """
    if ok:
        return {"rendering_corruption": True, "reason": "Pass-through delivery; convert to typed JSON envelopes instead of freeform prose"}
    return {"rendering_corruption": False, "reason": "the rendering_corruption idiom is not satisfied"}
def agent_architecture_audit_patterns_hidden_agent_layers_decision(ok: bool) -> dict:
    """Decide the hidden_agent_layers decision.

    Grounded in the agent_architecture_audit_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"hidden_agent_layers": bool, "reason": str}``.
    """
    if ok:
        return {"hidden_agent_layers": True, "reason": "Make fallback explicit with contracts; remove or narrow hidden repair agents"}
    return {"hidden_agent_layers": False, "reason": "the hidden_agent_layers idiom is not satisfied"}
def agent_architecture_audit_patterns_evidence_gathering_decision(ok: bool) -> dict:
    """Decide the evidence_gathering decision.

    Grounded in the agent_architecture_audit_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"evidence_gathering": bool, "reason": str}``.
    """
    if ok:
        return {"evidence_gathering": True, "reason": "Severity-rank findings with layer, mechanism, root cause, and evidence"}
    return {"evidence_gathering": False, "reason": "the evidence_gathering idiom is not satisfied"}
def agent_architecture_audit_patterns_anti_wrapper_regression_decision(clean: bool) -> dict:
    """Decide the agent_architecture_audit_patterns anti-wrapper_regression decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Wrapper layers degrade base-model answers"}
    return {"clean": False, "reason": "anti-pattern present: Wrapper layers degrade base-model answers"}
def agent_architecture_audit_patterns_anti_memory_contamination_decision(clean: bool) -> dict:
    """Decide the agent_architecture_audit_patterns anti-memory_contamination decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Stale/polluted memory leaks into new conversations"}
    return {"clean": False, "reason": "anti-pattern present: Stale/polluted memory leaks into new conversations"}
def agent_architecture_audit_patterns_anti_tool_discipline_failure_decision(clean: bool) -> dict:
    """Decide the agent_architecture_audit_patterns anti-tool_discipline_failure decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Tools declared in prompt but not enforced in code"}
    return {"clean": False, "reason": "anti-pattern present: Tools declared in prompt but not enforced in code"}
def agent_architecture_audit_patterns_anti_rendering_corruption_decision(clean: bool) -> dict:
    """Decide the agent_architecture_audit_patterns anti-rendering_corruption decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Transport/rendering layer mutates a valid answer"}
    return {"clean": False, "reason": "anti-pattern present: Transport/rendering layer mutates a valid answer"}
def agent_architecture_audit_patterns_anti_hidden_agent_layers_decision(clean: bool) -> dict:
    """Decide the agent_architecture_audit_patterns anti-hidden_agent_layers decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Hidden repair/retry agents run without explicit contracts"}
    return {"clean": False, "reason": "anti-pattern present: Hidden repair/retry agents run without explicit contracts"}
def agent_architecture_audit_patterns_anti_no_evidence_gathering_decision(clean: bool) -> dict:
    """Decide the agent_architecture_audit_patterns anti-no_evidence_gathering decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Audit findings without file/log evidence references"}
    return {"clean": False, "reason": "anti-pattern present: Audit findings without file/log evidence references"}


@dataclass(frozen=True)
class AgentArchitectureAuditReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_agent_architecture_audit_code(code: str) -> AgentArchitectureAuditReview:
    area = classify_pattern_area(code)
    return AgentArchitectureAuditReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: AgentArchitectureAuditReview) -> str:
    lines = ["# Agent Architecture Audit Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
