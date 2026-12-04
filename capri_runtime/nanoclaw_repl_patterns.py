"""NanoClaw REPL patterns core (S516).

Deterministic, stdlib-only model of ECC's `nanoclaw-repl` skill:
operating and extending NanoClaw, ECC's zero-dependency
session-aware REPL with persistent markdown-backed sessions and
slash commands for model switching, skill loading, session branching,
cross-session search, history compaction, and export. The adoptable
deterministic core is the **classification, idiom selection,
anti-pattern detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> REPL area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (external runtime dependency, broken markdown-as-
  database, non-deterministic handlers, missing compaction, no
  branching before risky change, session state loss, no export before
  sharing),
* ``NanoClawReplReview`` / ``review_nanoclaw_repl_code(code)`` -> a
  deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_ZERO_DEPS", "AREA_MARKDOWN", "AREA_COMMANDS", "AREA_SESSIONS", "AREA_COMPACT",
    "AREA_EXPORT", "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "NanoClawReplReview", "review_nanoclaw_repl_code", "format_review",
"nanoclaw_repl_patterns_zero_dependencies_decision", "nanoclaw_repl_patterns_markdown_database_decision", "nanoclaw_repl_patterns_slash_commands_decision", "nanoclaw_repl_patterns_session_lifecycle_decision", "nanoclaw_repl_patterns_compaction_decision", "nanoclaw_repl_patterns_export_decision", "nanoclaw_repl_patterns_anti_external_dependency_decision", "nanoclaw_repl_patterns_anti_broken_markdown_decision", "nanoclaw_repl_patterns_anti_non_deterministic_decision", "nanoclaw_repl_patterns_anti_no_compact_decision", "nanoclaw_repl_patterns_anti_no_branch_decision", "nanoclaw_repl_patterns_anti_state_loss_decision", "nanoclaw_repl_patterns_anti_no_export_decision", ]

AREA_ZERO_DEPS = "zero_dependencies"
AREA_MARKDOWN = "markdown_database"
AREA_COMMANDS = "slash_commands"
AREA_SESSIONS = "session_lifecycle"
AREA_COMPACT = "compaction"
AREA_EXPORT = "export"

PATTERN_AREAS: Dict[str, str] = {
    AREA_ZERO_DEPS: "Zero dependencies: no external runtime dependencies",
    AREA_MARKDOWN: "Markdown-as-database: sessions persisted as markdown",
    AREA_COMMANDS: "Slash commands: /model, /load, /branch, /search, /compact, /export, /metrics",
    AREA_SESSIONS: "Session lifecycle: task-focused sessions, branch before risky changes",
    AREA_COMPACT: "Compaction: /compact after major milestones",
    AREA_EXPORT: "Export: /export to md/json/txt before sharing or archival",
}

IDIOMS: Dict[str, str] = {
    AREA_ZERO_DEPS: "Keep the REPL zero-dependency at runtime",
    AREA_MARKDOWN: "Preserve markdown-as-database compatibility for sessions",
    AREA_COMMANDS: "Use deterministic, local slash-command handlers",
    AREA_SESSIONS: "Keep sessions task-focused; branch before high-risk changes",
    AREA_COMPACT: "Compact history after each major milestone",
    AREA_EXPORT: "Export the session before sharing or archiving it",
}


def _external_dep(code: str) -> bool:
    return bool(re.search(r"(?i)(external.*dependency|npm.*install|pip.*install|new.*dependency)", code)) and not bool(
        re.search(r"(?i)(zero.*depend|no.*external.*dependency)", code)
    )


def _broken_markdown(code: str) -> bool:
    return bool(re.search(r"(?i)(markdown|database|session)", code)) and bool(
        re.search(r"(?i)(broken.*markdown|no.*markdown|abandon.*markdown|json.*only)", code)
    ) and not bool(re.search(r"(?i)(markdown.*as.*database|preserve.*markdown)", code))


def _nondeterministic(code: str) -> bool:
    return bool(re.search(r"(?i)(handler|command)", code)) and bool(
        re.search(r"(?i)(non.?deterministic|network.?call|remote.*handler|non.?local)", code)
    ) and not bool(re.search(r"(?i)(handler.*is.*deterministic|local.*handler|handler.*local|deterministic.*handler.*run)", code))


def _no_compact(code: str) -> bool:
    return bool(re.search(r"(?i)(session|history)", code)) and bool(
        re.search(r"(?i)(no.*compact|skip.*compact|compaction.*skip)", code)
    ) and not bool(re.search(r"(?i)(compact.*after|compacted|compaction.*done|compact.*run)", code))


def _no_branch(code: str) -> bool:
    return bool(re.search(r"(?i)(session|branch)", code)) and bool(
        re.search(r"(?i)(no.*branch|skip.*branch|change.*without.*branch)", code)
    ) and not bool(re.search(r"(?i)(branch.*before|/branch)", code))


def _state_loss(code: str) -> bool:
    return bool(re.search(r"(?i)(session|persist)", code)) and bool(
        re.search(r"(?i)(state.?loss|lose.*session|no.*persist|ephemeral.*only)", code)
    ) and not bool(re.search(r"(?i)(persisted.*properly|persistent.*storage|markdown.*backed|persist.*written)", code))


def _no_export(code: str) -> bool:
    return bool(re.search(r"(?i)(share|archiv|export)", code)) and bool(
        re.search(r"(?i)(no.*export|share.*without.*export|archiv.*without.*export)", code)
    ) and not bool(re.search(r"(?i)(export.*run|exported|export.*done|export.*first)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "external_dependency": "Adding external runtime dependencies",
    "broken_markdown": "Dropping markdown-as-database session storage",
    "non_deterministic": "Non-deterministic or network-dependent command handlers",
    "no_compact": "History never compacted after milestones",
    "no_branch": "Risky changes without a session branch",
    "state_loss": "Session state not persisted",
    "no_export": "Sharing or archival without exporting the session",
}
_ANTI_CHECKS = {
    "external_dependency": _external_dep,
    "broken_markdown": _broken_markdown,
    "non_deterministic": _nondeterministic,
    "no_compact": _no_compact,
    "no_branch": _no_branch,
    "state_loss": _state_loss,
    "no_export": _no_export,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_ZERO_DEPS: ("zero dependencies", "no external runtime", "zero-dependency"),
        AREA_MARKDOWN: ("markdown-as-database", "markdown database", "persistent markdown"),
        AREA_COMMANDS: ("slash commands", "/model", "/load", "/branch", "command handler"),
        AREA_SESSIONS: ("session lifecycle", "session", "task-focused"),
        AREA_COMPACT: ("compaction", "compact", "/compact"),
        AREA_EXPORT: ("export", "/export", "md/json/txt"),
    }
    for area in (AREA_ZERO_DEPS, AREA_MARKDOWN, AREA_COMMANDS, AREA_SESSIONS, AREA_COMPACT, AREA_EXPORT):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_ZERO_DEPS


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_ZERO_DEPS])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


def nanoclaw_repl_patterns_zero_dependencies_decision(ok: bool) -> dict:
    """Decide the zero_dependencies decision.

    Grounded in the nanoclaw_repl_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"zero_dependencies": bool, "reason": str}``.
    """
    if ok:
        return {"zero_dependencies": True, "reason": "Keep the REPL zero-dependency at runtime"}
    return {"zero_dependencies": False, "reason": "the zero_dependencies idiom is not satisfied"}
def nanoclaw_repl_patterns_markdown_database_decision(ok: bool) -> dict:
    """Decide the markdown_database decision.

    Grounded in the nanoclaw_repl_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"markdown_database": bool, "reason": str}``.
    """
    if ok:
        return {"markdown_database": True, "reason": "Preserve markdown-as-database compatibility for sessions"}
    return {"markdown_database": False, "reason": "the markdown_database idiom is not satisfied"}
def nanoclaw_repl_patterns_slash_commands_decision(ok: bool) -> dict:
    """Decide the slash_commands decision.

    Grounded in the nanoclaw_repl_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"slash_commands": bool, "reason": str}``.
    """
    if ok:
        return {"slash_commands": True, "reason": "Use deterministic, local slash-command handlers"}
    return {"slash_commands": False, "reason": "the slash_commands idiom is not satisfied"}
def nanoclaw_repl_patterns_session_lifecycle_decision(ok: bool) -> dict:
    """Decide the session_lifecycle decision.

    Grounded in the nanoclaw_repl_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"session_lifecycle": bool, "reason": str}``.
    """
    if ok:
        return {"session_lifecycle": True, "reason": "Keep sessions task-focused; branch before high-risk changes"}
    return {"session_lifecycle": False, "reason": "the session_lifecycle idiom is not satisfied"}
def nanoclaw_repl_patterns_compaction_decision(ok: bool) -> dict:
    """Decide the compaction decision.

    Grounded in the nanoclaw_repl_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"compaction": bool, "reason": str}``.
    """
    if ok:
        return {"compaction": True, "reason": "Compact history after each major milestone"}
    return {"compaction": False, "reason": "the compaction idiom is not satisfied"}
def nanoclaw_repl_patterns_export_decision(ok: bool) -> dict:
    """Decide the export decision.

    Grounded in the nanoclaw_repl_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"export": bool, "reason": str}``.
    """
    if ok:
        return {"export": True, "reason": "Export the session before sharing or archiving it"}
    return {"export": False, "reason": "the export idiom is not satisfied"}
def nanoclaw_repl_patterns_anti_external_dependency_decision(clean: bool) -> dict:
    """Decide the nanoclaw_repl_patterns anti-external_dependency decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Adding external runtime dependencies"}
    return {"clean": False, "reason": "anti-pattern present: Adding external runtime dependencies"}
def nanoclaw_repl_patterns_anti_broken_markdown_decision(clean: bool) -> dict:
    """Decide the nanoclaw_repl_patterns anti-broken_markdown decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Dropping markdown-as-database session storage"}
    return {"clean": False, "reason": "anti-pattern present: Dropping markdown-as-database session storage"}
def nanoclaw_repl_patterns_anti_non_deterministic_decision(clean: bool) -> dict:
    """Decide the nanoclaw_repl_patterns anti-non_deterministic decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Non-deterministic or network-dependent command handlers"}
    return {"clean": False, "reason": "anti-pattern present: Non-deterministic or network-dependent command handlers"}
def nanoclaw_repl_patterns_anti_no_compact_decision(clean: bool) -> dict:
    """Decide the nanoclaw_repl_patterns anti-no_compact decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: History never compacted after milestones"}
    return {"clean": False, "reason": "anti-pattern present: History never compacted after milestones"}
def nanoclaw_repl_patterns_anti_no_branch_decision(clean: bool) -> dict:
    """Decide the nanoclaw_repl_patterns anti-no_branch decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Risky changes without a session branch"}
    return {"clean": False, "reason": "anti-pattern present: Risky changes without a session branch"}
def nanoclaw_repl_patterns_anti_state_loss_decision(clean: bool) -> dict:
    """Decide the nanoclaw_repl_patterns anti-state_loss decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Session state not persisted"}
    return {"clean": False, "reason": "anti-pattern present: Session state not persisted"}
def nanoclaw_repl_patterns_anti_no_export_decision(clean: bool) -> dict:
    """Decide the nanoclaw_repl_patterns anti-no_export decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Sharing or archival without exporting the session"}
    return {"clean": False, "reason": "anti-pattern present: Sharing or archival without exporting the session"}


@dataclass(frozen=True)
class NanoClawReplReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_nanoclaw_repl_code(code: str) -> NanoClawReplReview:
    area = classify_pattern_area(code)
    return NanoClawReplReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: NanoClawReplReview) -> str:
    lines = ["# NanoClaw REPL Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
