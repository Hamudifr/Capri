"""ck (Context Keeper) patterns core (S572).

Deterministic, stdlib-only model of ECC's `ck` skill: persistent
per-project memory driven by deterministic Node.js /ck commands —
init, save, resume, info, list, forget, and v1-to-v2 migrate, plus a
SessionStart hook that injects a compact project brief. The adoptable
deterministic core is the **classification, idiom selection,
anti-pattern detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> ck area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (hand-edited context, echo instead of heredoc, save
  without confirmation, no approval before forget, direct file
  writes bypassing scripts, malformed state ignored);
* ``CkReview`` / ``review_ck_code(code)`` -> a deterministic review;
  ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_INIT", "AREA_SAVE", "AREA_RESUME", "AREA_LIST", "AREA_FORGET", "AREA_MIGRATE",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "CkReview", "review_ck_code", "format_review",
"ck_patterns_init_register_decision", "ck_patterns_save_state_decision", "ck_patterns_resume_briefing_decision", "ck_patterns_list_portfolio_decision", "ck_patterns_forget_remove_decision", "ck_patterns_migrate_v2_decision", "ck_patterns_anti_hand_edited_context_decision", "ck_patterns_anti_echo_instead_of_heredoc_decision", "ck_patterns_anti_save_without_confirmation_decision", "ck_patterns_anti_no_approval_before_forget_decision", "ck_patterns_anti_direct_file_writes_decision", "ck_patterns_anti_malformed_state_ignored_decision", ]

AREA_INIT = "init_register"
AREA_SAVE = "save_state"
AREA_RESUME = "resume_briefing"
AREA_LIST = "list_portfolio"
AREA_FORGET = "forget_remove"
AREA_MIGRATE = "migrate_v2"

PATTERN_AREAS: Dict[str, str] = {
    AREA_INIT: "Init register: auto-detect project info, confirm the draft, save with --init",
    AREA_SAVE: "Save state: LLM summary, leftOff, nextSteps, decisions, blockers; confirm before save",
    AREA_RESUME: "Resume briefing: display the resume output verbatim and check for changes",
    AREA_LIST: "List portfolio: show all projects and offer resume by name or number",
    AREA_FORGET: "Forget remove: resolve the name and confirm before permanent deletion",
    AREA_MIGRATE: "Migrate v2: dry-run first, convert v1 data, back up originals",
}

IDIOMS: Dict[str, str] = {
    AREA_INIT: "Confirm the detected project draft before saving it",
    AREA_SAVE: "Show the summary draft and confirm before writing state",
    AREA_RESUME: "Display resume output verbatim and offer to continue",
    AREA_LIST: "Present the portfolio and offer resume by name or number",
    AREA_FORGET: "Confirm explicitly before permanently deleting context",
    AREA_MIGRATE: "Dry-run the migration before applying it",
}


def _hand_edited_context(code: str) -> bool:
    return bool(re.search(r"(?i)(context|context.json|context.md)", code)) and bool(
        re.search(r"(?i)(hand.*edit.*context|edit.*context.json|edit.*context.md.*direct)", code)
    ) and not bool(re.search(r"(?i)(script.*used|never.*edit.*direct)", code))


def _echo_instead_of_heredoc(code: str) -> bool:
    return bool(re.search(r"(?i)(save|json|heredoc)", code)) and bool(
        re.search(r"(?i)(echo.*json.*instead.*of.*heredoc|echo.*quoted.*string.*json|echo.*save.*json)", code)
    ) and not bool(re.search(r"(?i)(heredoc.*used|quoted.*heredoc)", code))


def _save_without_confirmation(code: str) -> bool:
    return bool(re.search(r"(?i)(save|confirm)", code)) and bool(
        re.search(r"(?i)(save.*without.*confirmation|save.*no.*confirm|save.*silent)", code)
    ) and not bool(re.search(r"(?i)(confirmed.*before.*save|confirm.*then.*save)", code))


def _no_approval_before_forget(code: str) -> bool:
    return bool(re.search(r"(?i)(forget|delete|confirm)", code)) and bool(
        re.search(r"(?i)(forget.*no.*confirmation|delete.*without.*confirm|forget.*without.*approval|forget.*without.*confirmation)", code)
    ) and not bool(re.search(r"(?i)(confirmed.*before.*forget|confirm.*before.*delete)", code))


def _direct_file_writes(code: str) -> bool:
    return bool(re.search(r"(?i)(script|file|write)", code)) and bool(
        re.search(r"(?i)(bypass.*script|write.*file.*bypass.*script|direct.*write.*no.*script)", code)
    ) and not bool(re.search(r"(?i)(script.*used|never.*edit.*direct)", code))


def _malformed_state_ignored(code: str) -> bool:
    return bool(re.search(r"(?i)(malformed|projects.json|state)", code)) and bool(
        re.search(r"(?i)(malformed.*ignored|malformed.*state.*no.*action|projects.json.*malformed.*silent)", code)
    ) and not bool(re.search(r"(?i)(malformed.*told.*user|reset.*offered)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "hand_edited_context": "Hand-editing context.json or CONTEXT.md instead of using the scripts",
    "echo_instead_of_heredoc": "Passing save JSON with echo instead of a quoted heredoc",
    "save_without_confirmation": "Saving session state without showing and confirming the draft",
    "no_approval_before_forget": "Deleting project context without an explicit confirmation",
    "direct_file_writes": "Writing project state files directly, bypassing the ck scripts",
    "malformed_state_ignored": "Ignoring malformed projects.json without telling the user",
}
_ANTI_CHECKS = {
    "hand_edited_context": _hand_edited_context,
    "echo_instead_of_heredoc": _echo_instead_of_heredoc,
    "save_without_confirmation": _save_without_confirmation,
    "no_approval_before_forget": _no_approval_before_forget,
    "direct_file_writes": _direct_file_writes,
    "malformed_state_ignored": _malformed_state_ignored,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_INIT: ("init", "register", "project", "detect"),
        AREA_SAVE: ("save", "state", "summary", "leftoff", "nextsteps"),
        AREA_RESUME: ("resume", "briefing", "continue"),
        AREA_LIST: ("list", "portfolio"),
        AREA_FORGET: ("forget", "remove", "delete"),
        AREA_MIGRATE: ("migrate", "v1", "v2", "dry.?run"),
    }
    for area in (AREA_INIT, AREA_SAVE, AREA_RESUME, AREA_LIST, AREA_FORGET, AREA_MIGRATE):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_INIT


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_INIT])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


def ck_patterns_init_register_decision(ok: bool) -> dict:
    """Decide the init_register decision.

    Grounded in the ck_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"init_register": bool, "reason": str}``.
    """
    if ok:
        return {"init_register": True, "reason": "Confirm the detected project draft before saving it"}
    return {"init_register": False, "reason": "the init_register idiom is not satisfied"}
def ck_patterns_save_state_decision(ok: bool) -> dict:
    """Decide the save_state decision.

    Grounded in the ck_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"save_state": bool, "reason": str}``.
    """
    if ok:
        return {"save_state": True, "reason": "Show the summary draft and confirm before writing state"}
    return {"save_state": False, "reason": "the save_state idiom is not satisfied"}
def ck_patterns_resume_briefing_decision(ok: bool) -> dict:
    """Decide the resume_briefing decision.

    Grounded in the ck_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"resume_briefing": bool, "reason": str}``.
    """
    if ok:
        return {"resume_briefing": True, "reason": "Display resume output verbatim and offer to continue"}
    return {"resume_briefing": False, "reason": "the resume_briefing idiom is not satisfied"}
def ck_patterns_list_portfolio_decision(ok: bool) -> dict:
    """Decide the list_portfolio decision.

    Grounded in the ck_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"list_portfolio": bool, "reason": str}``.
    """
    if ok:
        return {"list_portfolio": True, "reason": "Present the portfolio and offer resume by name or number"}
    return {"list_portfolio": False, "reason": "the list_portfolio idiom is not satisfied"}
def ck_patterns_forget_remove_decision(ok: bool) -> dict:
    """Decide the forget_remove decision.

    Grounded in the ck_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"forget_remove": bool, "reason": str}``.
    """
    if ok:
        return {"forget_remove": True, "reason": "Confirm explicitly before permanently deleting context"}
    return {"forget_remove": False, "reason": "the forget_remove idiom is not satisfied"}
def ck_patterns_migrate_v2_decision(ok: bool) -> dict:
    """Decide the migrate_v2 decision.

    Grounded in the ck_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"migrate_v2": bool, "reason": str}``.
    """
    if ok:
        return {"migrate_v2": True, "reason": "Dry-run the migration before applying it"}
    return {"migrate_v2": False, "reason": "the migrate_v2 idiom is not satisfied"}
def ck_patterns_anti_hand_edited_context_decision(clean: bool) -> dict:
    """Decide the ck_patterns anti-hand_edited_context decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Hand-editing context.json or CONTEXT.md instead of using the scripts"}
    return {"clean": False, "reason": "anti-pattern present: Hand-editing context.json or CONTEXT.md instead of using the scripts"}
def ck_patterns_anti_echo_instead_of_heredoc_decision(clean: bool) -> dict:
    """Decide the ck_patterns anti-echo_instead_of_heredoc decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Passing save JSON with echo instead of a quoted heredoc"}
    return {"clean": False, "reason": "anti-pattern present: Passing save JSON with echo instead of a quoted heredoc"}
def ck_patterns_anti_save_without_confirmation_decision(clean: bool) -> dict:
    """Decide the ck_patterns anti-save_without_confirmation decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Saving session state without showing and confirming the draft"}
    return {"clean": False, "reason": "anti-pattern present: Saving session state without showing and confirming the draft"}
def ck_patterns_anti_no_approval_before_forget_decision(clean: bool) -> dict:
    """Decide the ck_patterns anti-no_approval_before_forget decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Deleting project context without an explicit confirmation"}
    return {"clean": False, "reason": "anti-pattern present: Deleting project context without an explicit confirmation"}
def ck_patterns_anti_direct_file_writes_decision(clean: bool) -> dict:
    """Decide the ck_patterns anti-direct_file_writes decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Writing project state files directly, bypassing the ck scripts"}
    return {"clean": False, "reason": "anti-pattern present: Writing project state files directly, bypassing the ck scripts"}
def ck_patterns_anti_malformed_state_ignored_decision(clean: bool) -> dict:
    """Decide the ck_patterns anti-malformed_state_ignored decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Ignoring malformed projects.json without telling the user"}
    return {"clean": False, "reason": "anti-pattern present: Ignoring malformed projects.json without telling the user"}


@dataclass(frozen=True)
class CkReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_ck_code(code: str) -> CkReview:
    area = classify_pattern_area(code)
    return CkReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: CkReview) -> str:
    lines = ["# ck (Context Keeper) Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
