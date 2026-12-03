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
]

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
