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
]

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
