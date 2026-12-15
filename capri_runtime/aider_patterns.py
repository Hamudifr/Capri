"""Aider AI coding-assistant patterns core (S814).

Deterministic, stdlib-only model of Aider's AI coding-assistant tool. Aider
builds a **repo map** (an outline of the codebase via tags), applies
**edits** in multiple formats (whole-file, edit-block, unified diff),
supports **watch mode** (reacting to file changes and AI comments in the
editor), **commands** (slash-commands for common operations), **browser
chat**, **diffs**, and **linting**, driving an LLM to modify code.

The adoptable deterministic core is the **classification, idiom selection,
anti-pattern detection, and review machinery**:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> the Aider area a
  concern or operation belongs to;
* ``IDIOMS`` / ``select_idiom(area)`` -> the recommended technique for an
  area;
* ``ANTI_PATTERNS`` / ``_ANTI_DEFS`` / ``detect_anti_pattern(text)`` ->
  detect documented Aider anti-patterns;
* ``AiderReview`` / ``format_review(review)`` -> render a deterministic
  review.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

__all__ = [
    "AREA_REPO_MAP",
    "AREA_EDITS",
    "AREA_WATCH_MODE",
    "AREA_COMMANDS",
    "AREA_BROWSER_CHAT",
    "AREA_DIFFS",
    "AREA_LINT",
    "PATTERN_AREAS",
    "IDIOMS",
    "ANTI_PATTERNS",
    "classify_pattern_area",
    "select_idiom",
    "select_edit_format",
    "select_repo_map_strategy",
    "select_watch_trigger",
    "classify_command_kind",
    "detect_anti_pattern",
    "aider_repo_map_decision",
    "aider_edits_decision",
    "aider_watch_mode_decision",
    "aider_commands_decision",
    "aider_browser_chat_decision",
    "aider_diffs_decision",
    "aider_lint_decision",
    "aider_anti_edit_without_context_decision",
    "aider_anti_stale_repo_map_decision",
    "aider_anti_watch_without_gitignore_decision",
    "aider_anti_blind_edit_decision",
    "aider_anti_unreviewed_diff_decision",
    "aider_anti_unbounded_chat_decision",
    "AiderReview",
    "format_review",
    "AiderPlan",
    "plan_edit",
    "format_plan",
]

AREA_REPO_MAP = "repo_map"
AREA_EDITS = "edits"
AREA_WATCH_MODE = "watch_mode"
AREA_COMMANDS = "commands"
AREA_BROWSER_CHAT = "browser_chat"
AREA_DIFFS = "diffs"
AREA_LINT = "lint"

PATTERN_AREAS: Dict[str, str] = {
    AREA_REPO_MAP: "Build and maintain an outline map of the codebase for context",
    AREA_EDITS: "Apply code changes in a chosen edit format (whole/edit/diff)",
    AREA_WATCH_MODE: "Watch files for changes and AI comments to trigger edits",
    AREA_COMMANDS: "Issue slash-commands for common operations (add, commit, lint)",
    AREA_BROWSER_CHAT: "Drive a chat session through a browser interface",
    AREA_DIFFS: "Render and review the proposed changes as a diff",
    AREA_LINT: "Run linters to validate the applied changes",
}

IDIOMS: Dict[str, str] = {
    AREA_REPO_MAP: "Build the repo map from tags and refresh it before context-sensitive edits",
    AREA_EDITS: "Pick the edit format to the change: whole-file for rewrites, edit-block for targeted edits",
    AREA_WATCH_MODE: "Watch only gitignored-relevant source files and react to AI comments",
    AREA_COMMANDS: "Use commands for repeatable operations instead of free-form prompts",
    AREA_BROWSER_CHAT: "Keep the browser chat focused; copy context in and edits out",
    AREA_DIFFS: "Review the rendered diff before accepting any change",
    AREA_LINT: "Run the linter after edits and fix failures before committing",
}

_CLASSIFY_SIGNALS = {
    AREA_REPO_MAP: ("repo map", "repomap", "outline", "codebase map", "tag", "context map"),
    AREA_EDITS: ("edit", "whole-file", "edit-block", "diff", "apply change", "modify code"),
    AREA_WATCH_MODE: ("watch", "watch mode", "file change", "ai comment", "react to change"),
    AREA_COMMANDS: ("command", "slash-command", "slash command", "operation"),
    AREA_BROWSER_CHAT: ("browser", "chat", "web chat", "browser chat", "copy context"),
    AREA_DIFFS: ("diff", "unified diff", "render", "proposed change", "review diff"),
    AREA_LINT: ("lint", "linter", "validate", "fix failure", "lint check"),
}

# Anti-pattern -> problem.
ANTI_PATTERNS: Dict[str, str] = {
    "edit_without_context": "an edit is applied without the relevant file context",
    "stale_repo_map": "the repo map is not refreshed before a context-sensitive edit",
    "watch_without_gitignore": "watch mode watches files that should be ignored",
    "blind_edit": "an edit is applied without reviewing the rendered diff",
    "unreviewed_diff": "a diff is accepted without visual review",
    "unbounded_chat": "the browser chat grows without bound, losing earlier context",
}


def classify_pattern_area(concern: str) -> str:
    """Classify an Aider concern into an Aider pattern area."""
    c = concern.strip().lower()
    for area in (AREA_REPO_MAP, AREA_EDITS, AREA_WATCH_MODE, AREA_COMMANDS,
                 AREA_BROWSER_CHAT, AREA_DIFFS, AREA_LINT):
        if any(sig in c for sig in _CLASSIFY_SIGNALS[area]):
            return area
    return AREA_EDITS


def select_idiom(area: str) -> str:
    """Return the recommended technique for an Aider area."""
    return IDIOMS.get(area, IDIOMS[AREA_EDITS])


def select_edit_format(change: str) -> str:
    """Select an edit format (whole/edit/diff) from the change description."""
    c = change.strip().lower()
    if "rewrite" in c or "whole" in c or "replace all" in c or "rewrite file" in c:
        return "whole"
    if "targeted" in c or "edit-block" in c or "small change" in c or "patch" in c:
        return "edit"
    return "diff"


def select_repo_map_strategy(scope: str) -> str:
    """Select a repo-map strategy (full/incremental/focused)."""
    s = scope.strip().lower()
    if "incremental" in s or "delta" in s or "changed files" in s:
        return "incremental"
    if "focused" in s or "subset" in s or "one file" in s:
        return "focused"
    return "full"


def select_watch_trigger(trigger: str) -> str:
    """Select a watch trigger (file_change/ai_comment/both)."""
    t = trigger.strip().lower()
    if "comment" in t or "ai comment" in t:
        return "ai_comment"
    if "both" in t or "change and comment" in t:
        return "both"
    return "file_change"


def classify_command_kind(cmd: str) -> str:
    """Classify a command kind (edit/commit/lint/context)."""
    c = cmd.strip().lower()
    if "commit" in c:
        return "commit"
    if "lint" in c:
        return "lint"
    if "context" in c or "add file" in c or "add" in c:
        return "context"
    return "edit"


_ANTI_DEFS: Dict[str, Dict[str, Tuple[str, ...]]] = {
    "edit_without_context": {
        "affirm": ("edit without context", "edit without the file", "no file context for the edit", "edit without relevant context"),
        "guard": ("edit with context", "file context provided", "context included", "relevant context supplied"),
    },
    "stale_repo_map": {
        "affirm": ("stale repo map", "repo map is not refreshed", "outdated repo map", "repo map stale"),
        "guard": ("repo map refreshed", "repo map updated", "map refreshed", "repo map current"),
    },
    "watch_without_gitignore": {
        "affirm": ("watch without gitignore", "watches ignored files", "watch ignores gitignore", "watch on build files"),
        "guard": ("watch respects gitignore", "gitignore applied", "watch filtered", "watch gitignored"),
    },
    "blind_edit": {
        "affirm": ("blind edit", "edit without reviewing the diff", "edit applied blindly", "edit without diff review"),
        "guard": ("edit reviewed", "diff reviewed before edit", "edit with review", "diff checked"),
    },
    "unreviewed_diff": {
        "affirm": ("diff accepted without review", "unreviewed diff", "diff not reviewed", "diff accepted blindly"),
        "guard": ("diff reviewed", "diff visually reviewed", "diff checked", "diff accepted after review"),
    },
    "unbounded_chat": {
        "affirm": ("chat grows unbounded", "unbounded chat", "chat loses context", "chat without a bound"),
        "guard": ("chat bounded", "chat trimmed", "chat context managed", "chat capped"),
    },
}


def detect_anti_pattern(text: str) -> List[str]:
    """Return the anti-patterns affirmed by text (empty when none or guarded)."""
    t = text.lower()
    found: List[str] = []
    for name, defs in _ANTI_DEFS.items():
        fires = defs["affirm"]
        guards = defs["guard"]
        if any((f.lower() in t for f in fires)) and (not any((g.lower() in t for g in guards))):
            found.append(name)
    return found


def aider_repo_map_decision(ok: bool) -> dict:
    """Decide the repo_map decision.

    Grounded in the Aider idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"repo_map": bool, "reason": str}``.
    """
    if ok:
        return {"repo_map": True, "reason": "Build the repo map from tags and refresh it before context-sensitive edits"}
    return {"repo_map": False, "reason": "the repo_map idiom is not satisfied"}


def aider_edits_decision(ok: bool) -> dict:
    """Decide the edits decision.

    Grounded in the Aider idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"edits": bool, "reason": str}``.
    """
    if ok:
        return {"edits": True, "reason": "Pick the edit format to the change: whole-file for rewrites, edit-block for targeted edits"}
    return {"edits": False, "reason": "the edits idiom is not satisfied"}


def aider_watch_mode_decision(ok: bool) -> dict:
    """Decide the watch_mode decision.

    Grounded in the Aider idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"watch_mode": bool, "reason": str}``.
    """
    if ok:
        return {"watch_mode": True, "reason": "Watch only gitignored-relevant source files and react to AI comments"}
    return {"watch_mode": False, "reason": "the watch_mode idiom is not satisfied"}


def aider_commands_decision(ok: bool) -> dict:
    """Decide the commands decision.

    Grounded in the Aider idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"commands": bool, "reason": str}``.
    """
    if ok:
        return {"commands": True, "reason": "Use commands for repeatable operations instead of free-form prompts"}
    return {"commands": False, "reason": "the commands idiom is not satisfied"}


def aider_browser_chat_decision(ok: bool) -> dict:
    """Decide the browser_chat decision.

    Grounded in the Aider idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"browser_chat": bool, "reason": str}``.
    """
    if ok:
        return {"browser_chat": True, "reason": "Keep the browser chat focused; copy context in and edits out"}
    return {"browser_chat": False, "reason": "the browser_chat idiom is not satisfied"}


def aider_diffs_decision(ok: bool) -> dict:
    """Decide the diffs decision.

    Grounded in the Aider idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"diffs": bool, "reason": str}``.
    """
    if ok:
        return {"diffs": True, "reason": "Review the rendered diff before accepting any change"}
    return {"diffs": False, "reason": "the diffs idiom is not satisfied"}


def aider_lint_decision(ok: bool) -> dict:
    """Decide the lint decision.

    Grounded in the Aider idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"lint": bool, "reason": str}``.
    """
    if ok:
        return {"lint": True, "reason": "Run the linter after edits and fix failures before committing"}
    return {"lint": False, "reason": "the lint idiom is not satisfied"}


def aider_anti_edit_without_context_decision(clean: bool) -> dict:
    """Decide the aider anti-edit_without_context decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: an edit is applied without the relevant file context"}
    return {"clean": False, "reason": "anti-pattern present: an edit is applied without the relevant file context"}


def aider_anti_stale_repo_map_decision(clean: bool) -> dict:
    """Decide the aider anti-stale_repo_map decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: the repo map is not refreshed before a context-sensitive edit"}
    return {"clean": False, "reason": "anti-pattern present: the repo map is not refreshed before a context-sensitive edit"}


def aider_anti_watch_without_gitignore_decision(clean: bool) -> dict:
    """Decide the aider anti-watch_without_gitignore decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: watch mode watches files that should be ignored"}
    return {"clean": False, "reason": "anti-pattern present: watch mode watches files that should be ignored"}


def aider_anti_blind_edit_decision(clean: bool) -> dict:
    """Decide the aider anti-blind_edit decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: an edit is applied without reviewing the rendered diff"}
    return {"clean": False, "reason": "anti-pattern present: an edit is applied without reviewing the rendered diff"}


def aider_anti_unreviewed_diff_decision(clean: bool) -> dict:
    """Decide the aider anti-unreviewed_diff decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: a diff is accepted without visual review"}
    return {"clean": False, "reason": "anti-pattern present: a diff is accepted without visual review"}


def aider_anti_unbounded_chat_decision(clean: bool) -> dict:
    """Decide the aider anti-unbounded_chat decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: the browser chat grows without bound, losing earlier context"}
    return {"clean": False, "reason": "anti-pattern present: the browser chat grows without bound, losing earlier context"}


@dataclass(frozen=True)
class AiderReview:
    """A deterministic Aider coding review."""

    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def format_review(review: AiderReview) -> str:
    """Render the Aider coding review report."""
    lines = ["# Aider Pattern Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    if review.anti_patterns:
        lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}")
    else:
        lines.append("- anti-patterns: none")
    return "\n".join(lines) + "\n"


@dataclass(frozen=True)
class AiderPlan:
    """A deterministic Aider edit plan."""

    concern: str
    area: str
    edit_format: str
    repo_map_strategy: str
    watch_trigger: str
    command_kind: str
    idiom: str
    anti_pattern: Optional[str]


def plan_edit(
    concern: str,
    change: str = "",
    scope: str = "",
    trigger: str = "",
    cmd: str = "",
) -> AiderPlan:
    """Compose a deterministic Aider edit plan from the inputs."""
    area = classify_pattern_area(concern)
    change_text = change or concern
    scope_text = scope or concern
    trigger_text = trigger or concern
    cmd_text = cmd or concern
    hits = detect_anti_pattern(concern + " " + change + " " + trigger)
    return AiderPlan(
        concern=concern,
        area=area,
        edit_format=select_edit_format(change_text),
        repo_map_strategy=select_repo_map_strategy(scope_text),
        watch_trigger=select_watch_trigger(trigger_text),
        command_kind=classify_command_kind(cmd_text),
        idiom=select_idiom(area),
        anti_pattern=hits[0] if hits else None,
    )


def format_plan(plan: AiderPlan) -> str:
    """Render the Aider edit plan."""
    lines = ["# Aider Edit Plan", ""]
    lines.append(f"- concern: {plan.concern}")
    lines.append(f"- area: {plan.area}")
    lines.append(f"- edit format: {plan.edit_format}")
    lines.append(f"- repo map strategy: {plan.repo_map_strategy}")
    lines.append(f"- watch trigger: {plan.watch_trigger}")
    lines.append(f"- command kind: {plan.command_kind}")
    lines.append(f"- idiom: {plan.idiom}")
    if plan.anti_pattern:
        lines.append(f"- WARNING anti-pattern: {plan.anti_pattern}")
    return "\n".join(lines) + "\n"
