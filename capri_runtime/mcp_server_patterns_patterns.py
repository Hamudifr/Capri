"""MCP Server Patterns patterns core (S705).

Deterministic, stdlib-only model of ECC's `mcp-server-patterns` skill: Building MCP servers with Node/TypeScript SDK for tools, resources, prompts, Zod validation, and stdio vs Streamable HTTP transport The adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented anti-patterns
  (no_schema, raw_errors, no_validation, non_idempotent, wrong_transport, no_rate_docs);
* ``MCPServerPatternsReview`` / ``review_mcp_server_patterns_code(code)`` -> a deterministic review;
  ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
"AREA_TOOLS", "AREA_RESOURCES", "AREA_PROMPTS", "AREA_VALIDATION", "AREA_TRANSPORT", "AREA_ERRORS",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "MCPServerPatternsReview", "review_mcp_server_patterns_code", "format_review",
"mcp_server_patterns_patterns_tools_decision", "mcp_server_patterns_patterns_resources_decision", "mcp_server_patterns_patterns_prompts_decision", "mcp_server_patterns_patterns_zod_validation_decision", "mcp_server_patterns_patterns_transport_decision", "mcp_server_patterns_patterns_error_handling_decision", "mcp_server_patterns_patterns_anti_no_schema_decision", "mcp_server_patterns_patterns_anti_raw_errors_decision", "mcp_server_patterns_patterns_anti_no_validation_decision", "mcp_server_patterns_patterns_anti_non_idempotent_decision", "mcp_server_patterns_patterns_anti_wrong_transport_decision", "mcp_server_patterns_patterns_anti_no_rate_docs_decision", ]

AREA_TOOLS = "tools"
AREA_RESOURCES = "resources"
AREA_PROMPTS = "prompts"
AREA_VALIDATION = "zod_validation"
AREA_TRANSPORT = "transport"
AREA_ERRORS = "error_handling"

PATTERN_AREAS: Dict[str, str] = {
    AREA_TOOLS: 'Tools: defining tools with input schemas and return shapes',
    AREA_RESOURCES: 'Resources: serving data resources with URIs and schemas',
    AREA_PROMPTS: 'Prompts: defining prompt templates for model interaction',
    AREA_VALIDATION: 'Validation: Zod schema validation for inputs and outputs',
    AREA_TRANSPORT: 'Transport: stdio vs Streamable HTTP transport selection',
    AREA_ERRORS: 'Error handling: structured errors and idempotency',
}

IDIOMS: Dict[str, str] = {
    AREA_TOOLS: 'Define tools with schema-first input and return shapes',
    AREA_RESOURCES: 'Serve data resources with URIs and schemas',
    AREA_PROMPTS: 'Define prompt templates for model interaction',
    AREA_VALIDATION: 'Validate inputs and outputs with Zod schemas',
    AREA_TRANSPORT: 'Choose transport between stdio and Streamable HTTP',
    AREA_ERRORS: 'Return structured errors and prefer idempotent tools',
}

ANTI_PATTERNS: Dict[str, str] = {
    'no_schema': 'Tools without input schemas',
    'raw_errors': 'Raw stack traces in tool responses',
    'no_validation': 'Missing Zod validation',
    'non_idempotent': 'Non-idempotent tools causing retry issues',
    'wrong_transport': 'Wrong transport selection',
    'no_rate_docs': 'Missing rate limit and cost documentation',
}

def _check_no_schema(code: str) -> bool:
    if not re.search(r"tools\ defined\ without\ input\ schemas\ or\ parameter\ documentation", code, re.IGNORECASE):
        return False
    return not re.search(r"\btools\ defined\ with\ schema-first\ input\ schemas\ and\ documentation\b", code, re.IGNORECASE)

def _check_raw_errors(code: str) -> bool:
    if not re.search(r"raw\ stack\ traces\ returned\ in\ tool\ error\ responses", code, re.IGNORECASE):
        return False
    return not re.search(r"\bstructured\ errors\ returned\ that\ the\ model\ can\ interpret\b", code, re.IGNORECASE)

def _check_no_validation(code: str) -> bool:
    if not re.search(r"tool\ inputs\ validated\ without\ zod\ schemas", code, re.IGNORECASE):
        return False
    return not re.search(r"\btool\ inputs\ validated\ through\ zod\ schemas\b", code, re.IGNORECASE)

def _check_non_idempotent(code: str) -> bool:
    if not re.search(r"non-idempotent\ tools\ that\ cause\ problems\ on\ retry", code, re.IGNORECASE):
        return False
    return not re.search(r"\bidempotent\ tools\ preferred\ for\ safe\ retries\b", code, re.IGNORECASE)

def _check_wrong_transport(code: str) -> bool:
    if not re.search(r"transport\ selected\ without\ considering\ stdio\ or\ streamable\ http", code, re.IGNORECASE):
        return False
    return not re.search(r"\btransport\ selected\ between\ stdio\ and\ streamable\ http\b", code, re.IGNORECASE)

def _check_no_rate_docs(code: str) -> bool:
    if not re.search(r"rate\ limits\ and\ costs\ not\ documented\ in\ tool\ descriptions", code, re.IGNORECASE):
        return False
    return not re.search(r"\brate\ limits\ and\ costs\ documented\ in\ tool\ descriptions\b", code, re.IGNORECASE)


_ANTI_CHECKS = {
    'no_schema': _check_no_schema,
    'raw_errors': _check_raw_errors,
    'no_validation': _check_no_validation,
    'non_idempotent': _check_non_idempotent,
    'wrong_transport': _check_wrong_transport,
    'no_rate_docs': _check_no_rate_docs
}

_CLASSIFY_SIGNALS = {
    AREA_TOOLS: ['tool definitions', 'input schemas', 'return shapes', 'parameter documentation'],
    AREA_RESOURCES: ['resources', 'data resources', 'uris'],
    AREA_PROMPTS: ['prompts', 'prompt templates', 'model interaction'],
    AREA_VALIDATION: ['zod validation', 'validation', 'zod schemas'],
    AREA_TRANSPORT: ['transport', 'stdio', 'streamable http', 'transport selection'],
    AREA_ERRORS: ['error handling', 'structured errors', 'idempotency'],
}


def classify_pattern_area(concern: str) -> str:
    """Return the canonical area for a concern string."""
    c = concern.strip().lower()
    for area in (AREA_TOOLS, AREA_RESOURCES, AREA_PROMPTS, AREA_VALIDATION, AREA_TRANSPORT, AREA_ERRORS):
        for sig in _CLASSIFY_SIGNALS[area]:
            if sig in c:
                return area
    return AREA_TOOLS


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_TOOLS])


def detect_anti_pattern(code: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            hits.append(name)
    return sorted(hits)


def mcp_server_patterns_patterns_tools_decision(ok: bool) -> dict:
    """Decide the tools decision.

    Grounded in the mcp_server_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"tools": bool, "reason": str}``.
    """
    if ok:
        return {"tools": True, "reason": "Define tools with schema-first input and return shapes"}
    return {"tools": False, "reason": "the tools idiom is not satisfied"}
def mcp_server_patterns_patterns_resources_decision(ok: bool) -> dict:
    """Decide the resources decision.

    Grounded in the mcp_server_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"resources": bool, "reason": str}``.
    """
    if ok:
        return {"resources": True, "reason": "Serve data resources with URIs and schemas"}
    return {"resources": False, "reason": "the resources idiom is not satisfied"}
def mcp_server_patterns_patterns_prompts_decision(ok: bool) -> dict:
    """Decide the prompts decision.

    Grounded in the mcp_server_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"prompts": bool, "reason": str}``.
    """
    if ok:
        return {"prompts": True, "reason": "Define prompt templates for model interaction"}
    return {"prompts": False, "reason": "the prompts idiom is not satisfied"}
def mcp_server_patterns_patterns_zod_validation_decision(ok: bool) -> dict:
    """Decide the zod_validation decision.

    Grounded in the mcp_server_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"zod_validation": bool, "reason": str}``.
    """
    if ok:
        return {"zod_validation": True, "reason": "Validate inputs and outputs with Zod schemas"}
    return {"zod_validation": False, "reason": "the zod_validation idiom is not satisfied"}
def mcp_server_patterns_patterns_transport_decision(ok: bool) -> dict:
    """Decide the transport decision.

    Grounded in the mcp_server_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"transport": bool, "reason": str}``.
    """
    if ok:
        return {"transport": True, "reason": "Choose transport between stdio and Streamable HTTP"}
    return {"transport": False, "reason": "the transport idiom is not satisfied"}
def mcp_server_patterns_patterns_error_handling_decision(ok: bool) -> dict:
    """Decide the error_handling decision.

    Grounded in the mcp_server_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"error_handling": bool, "reason": str}``.
    """
    if ok:
        return {"error_handling": True, "reason": "Return structured errors and prefer idempotent tools"}
    return {"error_handling": False, "reason": "the error_handling idiom is not satisfied"}
def mcp_server_patterns_patterns_anti_no_schema_decision(clean: bool) -> dict:
    """Decide the mcp_server_patterns_patterns anti-no_schema decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Tools without input schemas"}
    return {"clean": False, "reason": "anti-pattern present: Tools without input schemas"}
def mcp_server_patterns_patterns_anti_raw_errors_decision(clean: bool) -> dict:
    """Decide the mcp_server_patterns_patterns anti-raw_errors decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Raw stack traces in tool responses"}
    return {"clean": False, "reason": "anti-pattern present: Raw stack traces in tool responses"}
def mcp_server_patterns_patterns_anti_no_validation_decision(clean: bool) -> dict:
    """Decide the mcp_server_patterns_patterns anti-no_validation decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Missing Zod validation"}
    return {"clean": False, "reason": "anti-pattern present: Missing Zod validation"}
def mcp_server_patterns_patterns_anti_non_idempotent_decision(clean: bool) -> dict:
    """Decide the mcp_server_patterns_patterns anti-non_idempotent decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Non-idempotent tools causing retry issues"}
    return {"clean": False, "reason": "anti-pattern present: Non-idempotent tools causing retry issues"}
def mcp_server_patterns_patterns_anti_wrong_transport_decision(clean: bool) -> dict:
    """Decide the mcp_server_patterns_patterns anti-wrong_transport decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Wrong transport selection"}
    return {"clean": False, "reason": "anti-pattern present: Wrong transport selection"}
def mcp_server_patterns_patterns_anti_no_rate_docs_decision(clean: bool) -> dict:
    """Decide the mcp_server_patterns_patterns anti-no_rate_docs decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Missing rate limit and cost documentation"}
    return {"clean": False, "reason": "anti-pattern present: Missing rate limit and cost documentation"}


@dataclass(frozen=True)
class MCPServerPatternsReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_mcp_server_patterns_code(code: str) -> MCPServerPatternsReview:
    area = classify_pattern_area(code)
    return MCPServerPatternsReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: MCPServerPatternsReview) -> str:
    lines = ["# MCP Server Patterns Review", ""]
    lines.append(f"area: {review.area}")
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    else:
        lines.append("anti-patterns: none")
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
