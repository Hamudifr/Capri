"""tinystruct Java framework patterns core (S417).

Deterministic, stdlib-only model of ECC's `tinystruct-patterns` skill:
development patterns for the tinystruct Java framework — the
`bin/dispatcher` tool, Application/@Action modules, the ActionRegistry
routing engine, native Builder/Builders JSON, AbstractData persistence,
HTTP features (SSE, file uploads, networking), MCP integration, and
configuration. The skill ships Java examples; the adoptable deterministic
core is the **classification, idiom selection, anti-pattern detection,
and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> the pattern
  area a concern or code snippet belongs to;
* ``IDIOMS`` / ``select_idiom(area)`` -> the recommended technique for an
  area;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> detect documented
  anti-patterns (external JSON library, private @Action, hardcoded
  main(), manual ActionRegistry registration, missing explicit mode,
  comma-separated --import);
* ``TinystructReview`` / ``review_tinystruct_code(code)`` -> a
  deterministic review combining area classification, detected
  anti-patterns, and idiom recommendations;
* ``format_review(review)`` -> render the review report.

The tinystruct runtime is external; classification and detection are
fully deterministic and testable.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_DISPATCHER", "AREA_ACTIONS", "AREA_ROUTING", "AREA_JSON",
    "AREA_DATABASE", "AREA_HTTP", "AREA_MCP", "AREA_CONFIG",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "TinystructReview", "review_tinystruct_code", "format_review",
]

AREA_DISPATCHER = "dispatcher_tool"
AREA_ACTIONS = "application_actions"
AREA_ROUTING = "routing_registry"
AREA_JSON = "json_data"
AREA_DATABASE = "database_persistence"
AREA_HTTP = "http_features"
AREA_MCP = "mcp_integration"
AREA_CONFIG = "configuration"

PATTERN_AREAS: Dict[str, str] = {
    AREA_DISPATCHER: "bin/dispatcher launcher, entry point, --import, --version",
    AREA_ACTIONS: "Application modules, AbstractApplication, @Action, init()",
    AREA_ROUTING: "ActionRegistry, path-to-argument mapping, Mode disambiguation",
    AREA_JSON: "native Builder/Builders JSON serialization",
    AREA_DATABASE: "AbstractData POJOs, @Table/@Column, XML mapping, POJO generation",
    AREA_HTTP: "SSE, file uploads, URLRequest networking, static files",
    AREA_MCP: "MCP server and tools integration",
    AREA_CONFIG: "application.properties, settings, logging configuration",
}

IDIOMS: Dict[str, str] = {
    AREA_DISPATCHER: "Use bin/dispatcher as the single entry point and default dev/test tool",
    AREA_ACTIONS: "Extend AbstractApplication and map routes with @Action in init()",
    AREA_ROUTING: "Let ActionRegistry map paths to arguments and disambiguate with explicit Mode",
    AREA_JSON: "Serialize data with the native Builder and Builders components",
    AREA_DATABASE: "Persist data via AbstractData POJOs mapped with @Table/@Column or XML",
    AREA_HTTP: "Implement HTTP features with SSE, multipart uploads, and URLRequest networking",
    AREA_MCP: "Integrate MCP by extending MCPTool/MCPServer and registering tools",
    AREA_CONFIG: "Configure the app in application.properties and read values via getConfiguration",
}


def _external_json_library(code: str) -> bool:
    return bool(re.search(
        r"com\.google\.gson|com\.fasterxml\.jackson", code
    )) and not bool(re.search(r"Builder|Builders", code))


def _private_action(code: str) -> bool:
    return bool(re.search(r"@Action\s*\(", code)) and bool(
        re.search(r"private\s+\w+\s+\w+\s*\([^)]*\)\s*(throws\s+\w+)?\s*{", code)
    )


def _hardcoded_main(code: str) -> bool:
    return bool(re.search(r"public\s+static\s+void\s+main\s*\(\s*String\s*\[\]\s+args\s*\)", code))


def _manual_action_registry(code: str) -> bool:
    return bool(re.search(r"ActionRegistry", code)) and bool(
        re.search(r"\.(register\w*|addAction|setAction)\s*\(", code)
    ) and not bool(re.search(r"@Action", code))


def _missing_explicit_mode(code: str) -> bool:
    # Two @Action methods with the same path but no explicit mode to disambiguate.
    actions = re.findall(r'@Action\s*\(\s*(?:value\s*=\s*)?"([^"]+)"', code)
    if len(actions) < 2:
        return False
    paths = [a.split("/")[0] for a in actions]
    has_mode = bool(re.search(r"mode\s*=", code))
    return len(set(paths)) < len(paths) and not has_mode


def _comma_separated_imports(code: str) -> bool:
    return bool(re.search(r"--import\s+\S+,\s*\S+", code))


ANTI_PATTERNS: Dict[str, str] = {
    "external_json_library": "using gson/jackson instead of native Builder/Builders",
    "private_action": "@Action on a private method (actions must be public to register)",
    "hardcoded_main": "hardcoding main(String[] args) instead of using bin/dispatcher",
    "manual_action_registry": "manual ActionRegistry registration instead of the @Action annotation",
    "missing_explicit_mode": "overloaded @Action paths without an explicit mode to disambiguate",
    "comma_separated_imports": "comma-separated --import values (one --import per class)",
}
_ANTI_CHECKS = {
    "external_json_library": _external_json_library,
    "private_action": _private_action,
    "hardcoded_main": _hardcoded_main,
    "manual_action_registry": _manual_action_registry,
    "missing_explicit_mode": _missing_explicit_mode,
    "comma_separated_imports": _comma_separated_imports,
}


def classify_pattern_area(concern: str) -> str:
    """Classify a concern or code snippet into a tinystruct pattern area.

    Matches keyword signals; defaults to application_actions for
    unrecognized input.
    """
    c = concern.strip().lower()
    signals = {
        AREA_DISPATCHER: ("dispatcher", "bin/dispatcher", "entry point", "launcher", "--import", "--version"),
        AREA_ACTIONS: ("abstractapplication", "@action", "init()", "application module"),
        AREA_ROUTING: ("routing", "actionregistry", "path mapping", "mode disambiguation", "path segment"),
        AREA_JSON: ("json", "builder", "builders", "json serialization", "data component"),
        AREA_DATABASE: ("database", "abstractdata", "pojo", "@table", "@column", "xml mapping", "persistence"),
        AREA_HTTP: ("sse", "server-sent events", "file upload", "urlrequest", "http handler", "static files", "multipart"),
        AREA_MCP: ("mcp", "mcp tool", "mcp server", "model context protocol"),
        AREA_CONFIG: ("configuration", "application.properties", "settings", "logging", "getconfiguration", "server.port"),
    }
    for area in (AREA_DISPATCHER, AREA_ACTIONS, AREA_ROUTING, AREA_JSON,
                 AREA_DATABASE, AREA_HTTP, AREA_MCP, AREA_CONFIG):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_ACTIONS


def select_idiom(area: str) -> str:
    """Return the recommended technique for a pattern area."""
    return IDIOMS.get(area, IDIOMS[AREA_ACTIONS])


def detect_anti_pattern(code: str) -> List[str]:
    """Detect documented tinystruct anti-patterns in code text."""
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


@dataclass(frozen=True)
class TinystructReview:
    """A deterministic tinystruct code review."""

    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_tinystruct_code(code: str) -> TinystructReview:
    """Review tinystruct code: classify the area, detect anti-patterns,
    recommend a technique."""
    area = classify_pattern_area(code)
    return TinystructReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: TinystructReview) -> str:
    """Render the tinystruct code review report."""
    lines = ["# Tinystruct Pattern Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    if review.anti_patterns:
        lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}")
    else:
        lines.append("- anti-patterns: none")
    return "\n".join(lines) + "\n"
