"""MCP server patterns core (S433).

Deterministic, stdlib-only model of ECC's `mcp-server-patterns` skill:
building MCP servers with the Node/TypeScript SDK (tools, resources,
prompts, Zod validation, stdio vs Streamable HTTP). The adoptable
deterministic core is the **classification, idiom selection,
anti-pattern detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> MCP area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (missing input schema, raw stack traces, non-idempotent
  tools, unpinned SDK version, transport-coupled logic, missing
  rate/cost documentation);
* ``McpServerReview`` / ``review_mcp_server_code(code)`` -> a
  deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_TOOLS", "AREA_RESOURCES", "AREA_PROMPTS", "AREA_TRANSPORT",
    "AREA_VALIDATION", "AREA_ERRORS", "PATTERN_AREAS", "IDIOMS",
    "ANTI_PATTERNS", "classify_pattern_area", "select_idiom",
    "detect_anti_pattern", "McpServerReview", "review_mcp_server_code",
    "format_review",
"mcp_server_patterns_tools_decision", "mcp_server_patterns_resources_decision", "mcp_server_patterns_prompts_decision", "mcp_server_patterns_transport_decision", "mcp_server_patterns_validation_decision", "mcp_server_patterns_errors_decision", "mcp_server_patterns_anti_missing_input_schema_decision", "mcp_server_patterns_anti_raw_stack_traces_decision", "mcp_server_patterns_anti_non_idempotent_tools_decision", "mcp_server_patterns_anti_unpinned_sdk_version_decision", "mcp_server_patterns_anti_transport_coupled_logic_decision", "mcp_server_patterns_anti_missing_rate_cost_docs_decision", ]

AREA_TOOLS = "tools"
AREA_RESOURCES = "resources"
AREA_PROMPTS = "prompts"
AREA_TRANSPORT = "transport"
AREA_VALIDATION = "validation"
AREA_ERRORS = "errors"

PATTERN_AREAS: Dict[str, str] = {
    AREA_TOOLS: "registering tools the model can invoke",
    AREA_RESOURCES: "registering read-only resources fetched by the model",
    AREA_PROMPTS: "registering reusable parameterised prompt templates",
    AREA_TRANSPORT: "choosing stdio vs Streamable HTTP transport",
    AREA_VALIDATION: "Zod input schemas for tool/resource validation",
    AREA_ERRORS: "structured, model-interpretable error responses",
}

IDIOMS: Dict[str, str] = {
    AREA_TOOLS: "Register tools with a name, description, input schema, and handler",
    AREA_RESOURCES: "Register read-only resources with a uri handler",
    AREA_PROMPTS: "Register reusable parameterised prompt templates",
    AREA_TRANSPORT: "Use stdio for local clients; Streamable HTTP for remote",
    AREA_VALIDATION: "Define Zod input schemas for every tool and document parameters",
    AREA_ERRORS: "Return structured errors the model can interpret, not raw stack traces",
}


def _missing_input_schema(code: str) -> bool:
    return bool(re.search(r"(?i)(registerTool|tool\s*\(|\.tool\s*\()", code)) and not bool(
        re.search(r"(?i)(inputSchema|schema|z\.object|zod)", code)
    )


def _raw_stack_traces(code: str) -> bool:
    return bool(re.search(r"(?i)(throw\s+err|console\.error\s*\(\s*(err|error)|stack)", code)) and bool(
        re.search(r"(?i)(tool|handler|registerTool)", code)
    )


def _non_idempotent_tools(code: str) -> bool:
    return bool(re.search(r"(?i)(registerTool|tool\s*\()", code)) and bool(
        re.search(r"(?i)(create|post|insert|charge|submit|send)\w*\s*\(", code)
    ) and not bool(re.search(r"(?i)(idempot|retry|unique)", code))


def _unpinned_sdk_version(code: str) -> bool:
    return bool(re.search(r"(?i)@modelcontextprotocol/sdk\s*(@|>=)", code)) and not bool(
        re.search(r"(?i)@modelcontextprotocol/sdk\s*@\d", code)
    )


def _transport_coupled_logic(code: str) -> bool:
    return bool(re.search(r"(?i)(registerTool|tool\s*\()", code)) and bool(
        re.search(r"(?i)(stdio|http|transport|createServer)", code)
    ) and bool(re.search(r"(?i)(function\s+\w+\s*\([^)]*\)\s*\{|\([^)]*\)\s*=>)", code))


def _missing_rate_cost_docs(code: str) -> bool:
    return bool(re.search(r"(?i)(registerTool|tool\s*\()", code)) and bool(
        re.search(r"(?i)(fetch|request|api|http|call)", code)
    ) and not bool(re.search(r"(?i)(rate|cost|limit|throttle)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "missing_input_schema": "tools without an input schema",
    "raw_stack_traces": "returning raw stack traces to the model",
    "non_idempotent_tools": "non-idempotent tools without retry safety",
    "unpinned_sdk_version": "unpinned MCP SDK version",
    "transport_coupled_logic": "server logic coupled to a specific transport",
    "missing_rate_cost_docs": "external-call tools without rate/cost documentation",
}
_ANTI_CHECKS = {
    "missing_input_schema": _missing_input_schema,
    "raw_stack_traces": _raw_stack_traces,
    "non_idempotent_tools": _non_idempotent_tools,
    "unpinned_sdk_version": _unpinned_sdk_version,
    "transport_coupled_logic": _transport_coupled_logic,
    "missing_rate_cost_docs": _missing_rate_cost_docs,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower()
    signals = {
        AREA_TOOLS: ("tool", "tools", "registertool", "invoke"),
        AREA_RESOURCES: ("resource", "resources", "read-only", "uri handler"),
        AREA_PROMPTS: ("prompt", "prompts", "template", "parameterised prompt"),
        AREA_TRANSPORT: ("transport", "stdio", "streamable http", "http/sse"),
        AREA_VALIDATION: ("validation", "zod", "input schema", "schema"),
        AREA_ERRORS: ("error", "errors", "structured error", "stack trace"),
    }
    for area in (AREA_TOOLS, AREA_RESOURCES, AREA_PROMPTS, AREA_TRANSPORT, AREA_VALIDATION, AREA_ERRORS):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_TOOLS


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_TOOLS])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


def mcp_server_patterns_tools_decision(ok: bool) -> dict:
    """Decide the tools decision.

    Grounded in the mcp_server_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"tools": bool, "reason": str}``.
    """
    if ok:
        return {"tools": True, "reason": "Register tools with a name, description, input schema, and handler"}
    return {"tools": False, "reason": "the tools idiom is not satisfied"}
def mcp_server_patterns_resources_decision(ok: bool) -> dict:
    """Decide the resources decision.

    Grounded in the mcp_server_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"resources": bool, "reason": str}``.
    """
    if ok:
        return {"resources": True, "reason": "Register read-only resources with a uri handler"}
    return {"resources": False, "reason": "the resources idiom is not satisfied"}
def mcp_server_patterns_prompts_decision(ok: bool) -> dict:
    """Decide the prompts decision.

    Grounded in the mcp_server_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"prompts": bool, "reason": str}``.
    """
    if ok:
        return {"prompts": True, "reason": "Register reusable parameterised prompt templates"}
    return {"prompts": False, "reason": "the prompts idiom is not satisfied"}
def mcp_server_patterns_transport_decision(ok: bool) -> dict:
    """Decide the transport decision.

    Grounded in the mcp_server_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"transport": bool, "reason": str}``.
    """
    if ok:
        return {"transport": True, "reason": "Use stdio for local clients; Streamable HTTP for remote"}
    return {"transport": False, "reason": "the transport idiom is not satisfied"}
def mcp_server_patterns_validation_decision(ok: bool) -> dict:
    """Decide the validation decision.

    Grounded in the mcp_server_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"validation": bool, "reason": str}``.
    """
    if ok:
        return {"validation": True, "reason": "Define Zod input schemas for every tool and document parameters"}
    return {"validation": False, "reason": "the validation idiom is not satisfied"}
def mcp_server_patterns_errors_decision(ok: bool) -> dict:
    """Decide the errors decision.

    Grounded in the mcp_server_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"errors": bool, "reason": str}``.
    """
    if ok:
        return {"errors": True, "reason": "Return structured errors the model can interpret, not raw stack traces"}
    return {"errors": False, "reason": "the errors idiom is not satisfied"}
def mcp_server_patterns_anti_missing_input_schema_decision(clean: bool) -> dict:
    """Decide the mcp_server_patterns anti-missing_input_schema decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: tools without an input schema"}
    return {"clean": False, "reason": "anti-pattern present: tools without an input schema"}
def mcp_server_patterns_anti_raw_stack_traces_decision(clean: bool) -> dict:
    """Decide the mcp_server_patterns anti-raw_stack_traces decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: returning raw stack traces to the model"}
    return {"clean": False, "reason": "anti-pattern present: returning raw stack traces to the model"}
def mcp_server_patterns_anti_non_idempotent_tools_decision(clean: bool) -> dict:
    """Decide the mcp_server_patterns anti-non_idempotent_tools decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: non-idempotent tools without retry safety"}
    return {"clean": False, "reason": "anti-pattern present: non-idempotent tools without retry safety"}
def mcp_server_patterns_anti_unpinned_sdk_version_decision(clean: bool) -> dict:
    """Decide the mcp_server_patterns anti-unpinned_sdk_version decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: unpinned MCP SDK version"}
    return {"clean": False, "reason": "anti-pattern present: unpinned MCP SDK version"}
def mcp_server_patterns_anti_transport_coupled_logic_decision(clean: bool) -> dict:
    """Decide the mcp_server_patterns anti-transport_coupled_logic decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: server logic coupled to a specific transport"}
    return {"clean": False, "reason": "anti-pattern present: server logic coupled to a specific transport"}
def mcp_server_patterns_anti_missing_rate_cost_docs_decision(clean: bool) -> dict:
    """Decide the mcp_server_patterns anti-missing_rate_cost_docs decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: external-call tools without rate/cost documentation"}
    return {"clean": False, "reason": "anti-pattern present: external-call tools without rate/cost documentation"}


@dataclass(frozen=True)
class McpServerReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_mcp_server_code(code: str) -> McpServerReview:
    area = classify_pattern_area(code)
    return McpServerReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: McpServerReview) -> str:
    lines = ["# MCP Server Pattern Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
