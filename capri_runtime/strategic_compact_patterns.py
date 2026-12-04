"""Strategic Compact patterns core (S741).

Deterministic, stdlib-only model of ECC's `strategic-compact` skill: Strategic compaction guidance with a PreToolUse suggest-compact hook that signals when context size and tool count suggest compacting safely The adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented anti-patterns
  (mid_implementation, no_signal, assume_todo_survives, hook_missing, eager_load, compact_without_save);
* ``StrategicCompactReview`` / ``review_strategic_compact_code(code)`` -> a deterministic review;
  ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
"AREA_TIMING", "AREA_SIGNALS", "AREA_SURVIVES", "AREA_HOOKS", "AREA_TOKEN", "AREA_WRITE",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "StrategicCompactReview", "review_strategic_compact_code", "format_review",
"strategic_compact_patterns_compaction_timing_decision", "strategic_compact_patterns_trigger_signals_decision", "strategic_compact_patterns_what_survives_decision", "strategic_compact_patterns_hook_setup_decision", "strategic_compact_patterns_token_optimization_decision", "strategic_compact_patterns_write_before_compact_decision", "strategic_compact_patterns_anti_mid_implementation_decision", "strategic_compact_patterns_anti_no_signal_decision", "strategic_compact_patterns_anti_assume_todo_survives_decision", "strategic_compact_patterns_anti_hook_missing_decision", "strategic_compact_patterns_anti_eager_load_decision", "strategic_compact_patterns_anti_compact_without_save_decision", ]

AREA_TIMING = "compaction_timing"
AREA_SIGNALS = "trigger_signals"
AREA_SURVIVES = "what_survives"
AREA_HOOKS = "hook_setup"
AREA_TOKEN = "token_optimization"
AREA_WRITE = "write_before_compact"

PATTERN_AREAS: Dict[str, str] = {
    AREA_TIMING: 'Compaction timing: the phase transitions where compacting is safe and where it is not',
    AREA_SIGNALS: 'Trigger signals: context-size and tool-count signals that prompt a compact suggestion',
    AREA_SURVIVES: 'What survives: CLAUDE.md, files, memory, and git state that persists after compaction',
    AREA_HOOKS: 'Hook setup: the PreToolUse suggest-compact.js hook configuration and activation',
    AREA_TOKEN: 'Token optimization: trigger-table lazy loading and duplicate instruction detection',
    AREA_WRITE: 'Write before compacting: saving the plan to a file before freeing context',
}

IDIOMS: Dict[str, str] = {
    AREA_TIMING: 'Compact after planning or debugging, never mid-implementation',
    AREA_SIGNALS: 'Let the hook signal compacting from context size and tool-count signals',
    AREA_SURVIVES: 'Remember that CLAUDE.md, files, memory, and git state survive compaction',
    AREA_HOOKS: 'Install the PreToolUse suggest-compact.js hook to suggest compaction automatically',
    AREA_TOKEN: 'Reduce baseline context with trigger-table lazy loading and duplicate detection',
    AREA_WRITE: 'Write the plan to a file before compacting so it persists',
}

ANTI_PATTERNS: Dict[str, str] = {
    'mid_implementation': 'Compacting mid-implementation',
    'no_signal': 'Compact suggestion with no measurable signal',
    'assume_todo_survives': 'Assuming the todo list survives compaction',
    'hook_missing': 'Compact guidance without a hook',
    'eager_load': 'Loading full skill content eagerly',
    'compact_without_save': 'Compacting without saving state',
}

def _check_mid_implementation(code: str) -> bool:
    if not re.search(r"compaction triggered in the middle of implementation work", code, re.IGNORECASE):
        return False
    return not re.search(r"compaction delayed until after the implementation phase", code, re.IGNORECASE)

def _check_no_signal(code: str) -> bool:
    if not re.search(r"compact suggestion issued without context-size or tool-count signals", code, re.IGNORECASE):
        return False
    return not re.search(r"compact suggestion issued from context-size and tool-count signals", code, re.IGNORECASE)

def _check_assume_todo_survives(code: str) -> bool:
    if not re.search(r"compaction relies on the todo list surviving as the durable record", code, re.IGNORECASE):
        return False
    return not re.search(r"compaction persists the plan to a file that survives", code, re.IGNORECASE)

def _check_hook_missing(code: str) -> bool:
    if not re.search(r"compact guidance offered with no PreToolUse hook installed", code, re.IGNORECASE):
        return False
    return not re.search(r"compact guidance driven by an installed PreToolUse hook", code, re.IGNORECASE)

def _check_eager_load(code: str) -> bool:
    if not re.search(r"full skill content loaded at session start instead of lazily", code, re.IGNORECASE):
        return False
    return not re.search(r"skills loaded lazily through a trigger table", code, re.IGNORECASE)

def _check_compact_without_save(code: str) -> bool:
    if not re.search(r"compaction run without saving the plan or context to a file", code, re.IGNORECASE):
        return False
    return not re.search(r"compaction preceded by writing the plan to a file", code, re.IGNORECASE)


_ANTI_CHECKS = {
    'mid_implementation': _check_mid_implementation,
    'no_signal': _check_no_signal,
    'assume_todo_survives': _check_assume_todo_survives,
    'hook_missing': _check_hook_missing,
    'eager_load': _check_eager_load,
    'compact_without_save': _check_compact_without_save
}

_CLASSIFY_SIGNALS = {
    AREA_TIMING: ['compaction timing', 'phase transitions', 'mid-implementation'],
    AREA_SIGNALS: ['trigger signals', 'context-size', 'tool-count signals'],
    AREA_SURVIVES: ['what survives', 'claude.md survives', 'git state survives'],
    AREA_HOOKS: ['hook setup', 'pretooluse hook', 'suggest-compact'],
    AREA_TOKEN: ['token optimization', 'trigger-table lazy loading', 'duplicate instruction'],
    AREA_WRITE: ['write before compacting', 'plan to a file', 'saving the plan'],
}


def classify_pattern_area(concern: str) -> str:
    """Return the canonical area for a concern string."""
    c = concern.strip().lower()
    for area in (AREA_TIMING, AREA_SIGNALS, AREA_SURVIVES, AREA_HOOKS, AREA_TOKEN, AREA_WRITE):
        for sig in _CLASSIFY_SIGNALS[area]:
            if sig in c:
                return area
    return AREA_TIMING


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_TIMING])


def detect_anti_pattern(code: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            hits.append(name)
    return sorted(hits)


def strategic_compact_patterns_compaction_timing_decision(ok: bool) -> dict:
    """Decide the compaction_timing decision.

    Grounded in the strategic_compact_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"compaction_timing": bool, "reason": str}``.
    """
    if ok:
        return {"compaction_timing": True, "reason": "Compact after planning or debugging, never mid-implementation"}
    return {"compaction_timing": False, "reason": "the compaction_timing idiom is not satisfied"}
def strategic_compact_patterns_trigger_signals_decision(ok: bool) -> dict:
    """Decide the trigger_signals decision.

    Grounded in the strategic_compact_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"trigger_signals": bool, "reason": str}``.
    """
    if ok:
        return {"trigger_signals": True, "reason": "Let the hook signal compacting from context size and tool-count signals"}
    return {"trigger_signals": False, "reason": "the trigger_signals idiom is not satisfied"}
def strategic_compact_patterns_what_survives_decision(ok: bool) -> dict:
    """Decide the what_survives decision.

    Grounded in the strategic_compact_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"what_survives": bool, "reason": str}``.
    """
    if ok:
        return {"what_survives": True, "reason": "Remember that CLAUDE.md, files, memory, and git state survive compaction"}
    return {"what_survives": False, "reason": "the what_survives idiom is not satisfied"}
def strategic_compact_patterns_hook_setup_decision(ok: bool) -> dict:
    """Decide the hook_setup decision.

    Grounded in the strategic_compact_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"hook_setup": bool, "reason": str}``.
    """
    if ok:
        return {"hook_setup": True, "reason": "Install the PreToolUse suggest-compact.js hook to suggest compaction automatically"}
    return {"hook_setup": False, "reason": "the hook_setup idiom is not satisfied"}
def strategic_compact_patterns_token_optimization_decision(ok: bool) -> dict:
    """Decide the token_optimization decision.

    Grounded in the strategic_compact_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"token_optimization": bool, "reason": str}``.
    """
    if ok:
        return {"token_optimization": True, "reason": "Reduce baseline context with trigger-table lazy loading and duplicate detection"}
    return {"token_optimization": False, "reason": "the token_optimization idiom is not satisfied"}
def strategic_compact_patterns_write_before_compact_decision(ok: bool) -> dict:
    """Decide the write_before_compact decision.

    Grounded in the strategic_compact_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"write_before_compact": bool, "reason": str}``.
    """
    if ok:
        return {"write_before_compact": True, "reason": "Write the plan to a file before compacting so it persists"}
    return {"write_before_compact": False, "reason": "the write_before_compact idiom is not satisfied"}
def strategic_compact_patterns_anti_mid_implementation_decision(clean: bool) -> dict:
    """Decide the strategic_compact_patterns anti-mid_implementation decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Compacting mid-implementation"}
    return {"clean": False, "reason": "anti-pattern present: Compacting mid-implementation"}
def strategic_compact_patterns_anti_no_signal_decision(clean: bool) -> dict:
    """Decide the strategic_compact_patterns anti-no_signal decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Compact suggestion with no measurable signal"}
    return {"clean": False, "reason": "anti-pattern present: Compact suggestion with no measurable signal"}
def strategic_compact_patterns_anti_assume_todo_survives_decision(clean: bool) -> dict:
    """Decide the strategic_compact_patterns anti-assume_todo_survives decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Assuming the todo list survives compaction"}
    return {"clean": False, "reason": "anti-pattern present: Assuming the todo list survives compaction"}
def strategic_compact_patterns_anti_hook_missing_decision(clean: bool) -> dict:
    """Decide the strategic_compact_patterns anti-hook_missing decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Compact guidance without a hook"}
    return {"clean": False, "reason": "anti-pattern present: Compact guidance without a hook"}
def strategic_compact_patterns_anti_eager_load_decision(clean: bool) -> dict:
    """Decide the strategic_compact_patterns anti-eager_load decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Loading full skill content eagerly"}
    return {"clean": False, "reason": "anti-pattern present: Loading full skill content eagerly"}
def strategic_compact_patterns_anti_compact_without_save_decision(clean: bool) -> dict:
    """Decide the strategic_compact_patterns anti-compact_without_save decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Compacting without saving state"}
    return {"clean": False, "reason": "anti-pattern present: Compacting without saving state"}


@dataclass(frozen=True)
class StrategicCompactReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_strategic_compact_code(code: str) -> StrategicCompactReview:
    area = classify_pattern_area(code)
    return StrategicCompactReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: StrategicCompactReview) -> str:
    lines = ["# Strategic Compact Review", ""]
    lines.append(f"area: {review.area}")
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    else:
        lines.append("anti-patterns: none")
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
