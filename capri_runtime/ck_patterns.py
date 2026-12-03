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
]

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
