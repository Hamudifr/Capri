"""Agentic OS patterns core (S479).

Deterministic, stdlib-only model of ECC's `agentic-os` skill: building
persistent multi-agent operating systems on Claude Code — kernel
architecture, specialist agents, slash commands, file-based memory,
scheduled automation, and state management without external databases.
The adoptable deterministic core is the **classification, idiom
selection, anti-pattern detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> OS layer;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (non-declarative kernel, no routing rules, missing
  agent registry, file-based memory replaced by DB, inline long docs,
  no slash commands, state not git-tracked);
* ``AgenticOsReview`` / ``review_agentic_os_code(code)`` -> a
  deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_KERNEL", "AREA_AGENTS", "AREA_COMMANDS", "AREA_MEMORY",
    "AREA_SCHEDULE", "AREA_STATE", "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "AgenticOsReview", "review_agentic_os_code", "format_review",
"agentic_os_patterns_kernel_decision", "agentic_os_patterns_specialist_agents_decision", "agentic_os_patterns_slash_commands_decision", "agentic_os_patterns_file_memory_decision", "agentic_os_patterns_scheduled_automation_decision", "agentic_os_patterns_state_management_decision", "agentic_os_patterns_anti_non_declarative_kernel_decision", "agentic_os_patterns_anti_no_routing_rules_decision", "agentic_os_patterns_anti_missing_agent_registry_decision", "agentic_os_patterns_anti_db_memory_decision", "agentic_os_patterns_anti_inline_long_docs_decision", "agentic_os_patterns_anti_no_slash_commands_decision", "agentic_os_patterns_anti_state_not_tracked_decision", ]

AREA_KERNEL = "kernel"
AREA_AGENTS = "specialist_agents"
AREA_COMMANDS = "slash_commands"
AREA_MEMORY = "file_memory"
AREA_SCHEDULE = "scheduled_automation"
AREA_STATE = "state_management"

PATTERN_AREAS: Dict[str, str] = {
    AREA_KERNEL: "Kernel config: identity, routing rules, agent registry",
    AREA_AGENTS: "Specialist agent definitions with scoped tools and memory",
    AREA_COMMANDS: "User-facing slash commands for reusable workflows",
    AREA_MEMORY: "File-based persistent memory (no external DB)",
    AREA_SCHEDULE: "Scheduled automation via external cron/LaunchAgent",
    AREA_STATE: "State management: append-only logs and decision records",
}

IDIOMS: Dict[str, str] = {
    AREA_KERNEL: "Small declarative kernel with markdown routing tables, not code",
    AREA_AGENTS: "Each specialist is a standalone markdown file with scoped memory",
    AREA_COMMANDS: "Slash commands as markdown files in .claude/commands/",
    AREA_MEMORY: "JSON/markdown files in data/ are the database",
    AREA_SCHEDULE: "External cron/LaunchAgent, not the built-in session cron",
    AREA_STATE: "Append-only logs and ADR-style decision records",
}


def _non_declarative_kernel(code: str) -> bool:
    return bool(re.search(r"(?i)(kernel|claude\.md|routing|identity)", code)) and bool(
        re.search(r"(?i)(code|script|logic|program)", code)
    ) and not bool(re.search(r"(?i)(declarative|markdown|table|small)", code))


def _no_routing_rules(code: str) -> bool:
    return bool(re.search(r"(?i)(kernel|routing|route|dispatch)", code)) and bool(
        re.search(r"(?i)(agent|task|request)", code)
    ) and not bool(re.search(r"(?i)(routing.?rules|match|trigger|registry)", code))


def _missing_agent_registry(code: str) -> bool:
    return bool(re.search(r"(?i)(agent|specialist|dev|writer|researcher)", code)) and bool(
        re.search(r"(?i)(kernel|os|system)", code)
    ) and not bool(re.search(r"(?i)(registry|agent.?registry|role|trigger)", code))


def _db_memory(code: str) -> bool:
    return bool(re.search(r"(?i)(memory|state|database|store)", code)) and bool(
        re.search(r"(?i)(redis|postgres|vector.?db|sql)", code)
    ) and not bool(re.search(r"(?i)(file.?based|markdown|json|no.?db|data/)", code))


def _inline_long_docs(code: str) -> bool:
    return bool(re.search(r"(?i)(prompt|guidance|doc|context)", code)) and bool(
        re.search(r"(?i)(inline|in.?prompt|long|copy.?paste)", code)
    ) and not bool(re.search(r"(?i)(file.?reference|load.?on.?demand|external)", code))


def _no_slash_commands(code: str) -> bool:
    return bool(re.search(r"(?i)(workflow|command|daily.?sync|outreach)", code)) and bool(
        re.search(r"(?i)(agentic.?os|os|automation)", code)
    ) and not bool(re.search(r"(?i)(slash|commands/|\.claude/commands)", code))


def _state_not_tracked(code: str) -> bool:
    return bool(re.search(r"(?i)(state|log|decision|data/)", code)) and bool(
        re.search(r"(?i)(memory|state)", code)
    ) and not bool(re.search(r"(?i)(git.?tracked|tracked|append.?only|adr)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "non_declarative_kernel": "Kernel implemented as code instead of declarative markdown",
    "no_routing_rules": "No routing rules matching intent to agents",
    "missing_agent_registry": "No agent registry with roles and triggers",
    "db_memory": "Memory/state backed by an external DB instead of files",
    "inline_long_docs": "Long guidance inlined instead of file references",
    "no_slash_commands": "No slash commands for reusable workflows",
    "state_not_tracked": "State not git-tracked or append-only",
}
_ANTI_CHECKS = {
    "non_declarative_kernel": _non_declarative_kernel,
    "no_routing_rules": _no_routing_rules,
    "missing_agent_registry": _missing_agent_registry,
    "db_memory": _db_memory,
    "inline_long_docs": _inline_long_docs,
    "no_slash_commands": _no_slash_commands,
    "state_not_tracked": _state_not_tracked,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_KERNEL: ("kernel", "claude.md", "routing rules", "agent registry"),
        AREA_AGENTS: ("specialist agent", "agent definition", "agents/"),
        AREA_COMMANDS: ("slash command", "commands/", "daily-sync", "workflow"),
        AREA_MEMORY: ("file-based memory", "memory", "file memory"),
        AREA_SCHEDULE: ("scheduled automation", "cron", "launchagent", "schedule"),
        AREA_STATE: ("state management", "state", "append-only", "decision record"),
    }
    for area in (AREA_KERNEL, AREA_AGENTS, AREA_COMMANDS, AREA_MEMORY, AREA_SCHEDULE, AREA_STATE):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_KERNEL


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_KERNEL])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


def agentic_os_patterns_kernel_decision(ok: bool) -> dict:
    """Decide the kernel decision.

    Grounded in the agentic_os_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"kernel": bool, "reason": str}``.
    """
    if ok:
        return {"kernel": True, "reason": "Small declarative kernel with markdown routing tables, not code"}
    return {"kernel": False, "reason": "the kernel idiom is not satisfied"}
def agentic_os_patterns_specialist_agents_decision(ok: bool) -> dict:
    """Decide the specialist_agents decision.

    Grounded in the agentic_os_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"specialist_agents": bool, "reason": str}``.
    """
    if ok:
        return {"specialist_agents": True, "reason": "Each specialist is a standalone markdown file with scoped memory"}
    return {"specialist_agents": False, "reason": "the specialist_agents idiom is not satisfied"}
def agentic_os_patterns_slash_commands_decision(ok: bool) -> dict:
    """Decide the slash_commands decision.

    Grounded in the agentic_os_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"slash_commands": bool, "reason": str}``.
    """
    if ok:
        return {"slash_commands": True, "reason": "Slash commands as markdown files in .claude/commands/"}
    return {"slash_commands": False, "reason": "the slash_commands idiom is not satisfied"}
def agentic_os_patterns_file_memory_decision(ok: bool) -> dict:
    """Decide the file_memory decision.

    Grounded in the agentic_os_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"file_memory": bool, "reason": str}``.
    """
    if ok:
        return {"file_memory": True, "reason": "JSON/markdown files in data/ are the database"}
    return {"file_memory": False, "reason": "the file_memory idiom is not satisfied"}
def agentic_os_patterns_scheduled_automation_decision(ok: bool) -> dict:
    """Decide the scheduled_automation decision.

    Grounded in the agentic_os_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"scheduled_automation": bool, "reason": str}``.
    """
    if ok:
        return {"scheduled_automation": True, "reason": "External cron/LaunchAgent, not the built-in session cron"}
    return {"scheduled_automation": False, "reason": "the scheduled_automation idiom is not satisfied"}
def agentic_os_patterns_state_management_decision(ok: bool) -> dict:
    """Decide the state_management decision.

    Grounded in the agentic_os_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"state_management": bool, "reason": str}``.
    """
    if ok:
        return {"state_management": True, "reason": "Append-only logs and ADR-style decision records"}
    return {"state_management": False, "reason": "the state_management idiom is not satisfied"}
def agentic_os_patterns_anti_non_declarative_kernel_decision(clean: bool) -> dict:
    """Decide the agentic_os_patterns anti-non_declarative_kernel decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Kernel implemented as code instead of declarative markdown"}
    return {"clean": False, "reason": "anti-pattern present: Kernel implemented as code instead of declarative markdown"}
def agentic_os_patterns_anti_no_routing_rules_decision(clean: bool) -> dict:
    """Decide the agentic_os_patterns anti-no_routing_rules decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: No routing rules matching intent to agents"}
    return {"clean": False, "reason": "anti-pattern present: No routing rules matching intent to agents"}
def agentic_os_patterns_anti_missing_agent_registry_decision(clean: bool) -> dict:
    """Decide the agentic_os_patterns anti-missing_agent_registry decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: No agent registry with roles and triggers"}
    return {"clean": False, "reason": "anti-pattern present: No agent registry with roles and triggers"}
def agentic_os_patterns_anti_db_memory_decision(clean: bool) -> dict:
    """Decide the agentic_os_patterns anti-db_memory decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Memory/state backed by an external DB instead of files"}
    return {"clean": False, "reason": "anti-pattern present: Memory/state backed by an external DB instead of files"}
def agentic_os_patterns_anti_inline_long_docs_decision(clean: bool) -> dict:
    """Decide the agentic_os_patterns anti-inline_long_docs decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Long guidance inlined instead of file references"}
    return {"clean": False, "reason": "anti-pattern present: Long guidance inlined instead of file references"}
def agentic_os_patterns_anti_no_slash_commands_decision(clean: bool) -> dict:
    """Decide the agentic_os_patterns anti-no_slash_commands decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: No slash commands for reusable workflows"}
    return {"clean": False, "reason": "anti-pattern present: No slash commands for reusable workflows"}
def agentic_os_patterns_anti_state_not_tracked_decision(clean: bool) -> dict:
    """Decide the agentic_os_patterns anti-state_not_tracked decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: State not git-tracked or append-only"}
    return {"clean": False, "reason": "anti-pattern present: State not git-tracked or append-only"}


@dataclass(frozen=True)
class AgenticOsReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_agentic_os_code(code: str) -> AgenticOsReview:
    area = classify_pattern_area(code)
    return AgenticOsReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: AgenticOsReview) -> str:
    lines = ["# Agentic OS Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
