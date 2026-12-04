"""Google Workspace Ops patterns core (S529).

Deterministic, stdlib-only model of ECC's `google-workspace-ops`
skill: daily google-workspace maintenance — finding files,
inspecting drives, understanding documents, editing through safe
tools, and cleaning up stale content. The adoptable deterministic
core is the **classification, idiom selection, anti-pattern
detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> workspace area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (edits without confirmation, no read before edit,
  title-only analysis, raw API edits, missing confirmation,
  missing dedup, missing cleanup, overreach);
* ``GoogleWorkspaceOpsReview`` / ``review_google_workspace_ops_code(code)``
  -> a deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_FIND", "AREA_INSPECT", "AREA_UNDERSTAND", "AREA_EDIT", "AREA_CLEAN", "AREA_SCOPE",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "GoogleWorkspaceOpsReview", "review_google_workspace_ops_code", "format_review",
"google_workspace_ops_patterns_find_decision", "google_workspace_ops_patterns_inspect_decision", "google_workspace_ops_patterns_understand_decision", "google_workspace_ops_patterns_edit_decision", "google_workspace_ops_patterns_clean_decision", "google_workspace_ops_patterns_scope_decision", "google_workspace_ops_patterns_anti_edits_without_confirm_decision", "google_workspace_ops_patterns_anti_no_read_before_edit_decision", "google_workspace_ops_patterns_anti_title_only_analysis_decision", "google_workspace_ops_patterns_anti_raw_api_edits_decision", "google_workspace_ops_patterns_anti_missing_confirmation_decision", "google_workspace_ops_patterns_anti_missing_dedup_decision", "google_workspace_ops_patterns_anti_missing_cleanup_decision", "google_workspace_ops_patterns_anti_overreach_decision", ]

AREA_FIND = "find"
AREA_INSPECT = "inspect"
AREA_UNDERSTAND = "understand"
AREA_EDIT = "edit"
AREA_CLEAN = "clean"
AREA_SCOPE = "scope"

PATTERN_AREAS: Dict[str, str] = {
    AREA_FIND: "Find: start with Drive search to scope the task, list every matching item",
    AREA_INSPECT: "Inspect: use Drive file.get to understand names, owners, sharing, and content",
    AREA_UNDERSTAND: "Understand: read the whole document or sheet before acting on it",
    AREA_EDIT: "Edit: modify through safe tools and confirm before applying changes",
    AREA_CLEAN: "Clean: remove or archive stale items only with explicit confirmation",
    AREA_SCOPE: "Scope: define the target item set before any action; no batch overreach",
}

IDIOMS: Dict[str, str] = {
    AREA_FIND: "Scope with Drive search first and list every match",
    AREA_INSPECT: "Inspect with file.get to learn owner, sharing, and content",
    AREA_UNDERSTAND: "Read the entire document or sheet before acting",
    AREA_EDIT: "Edit through safe tools and confirm before applying",
    AREA_CLEAN: "Remove or archive stale items only on explicit confirmation",
    AREA_SCOPE: "Define the target item set before acting; avoid batch overreach",
}


def _edits_without_confirm(code: str) -> bool:
    return bool(re.search(r"(?i)(edit|modify|apply)", code)) and bool(
        re.search(r"(?i)(without.*confirm|no.*confirm.*edit|edit.*no.*confirm)", code)
    ) and not bool(re.search(r"(?i)(confirm.*before.*edit|confirm.*first)", code))


def _no_read_before_edit(code: str) -> bool:
    return bool(re.search(r"(?i)(edit|write)", code)) and bool(
        re.search(r"(?i)(no.*read.*before.*edit|edit.*without.*reading|skip.*reading)", code)
    ) and not bool(re.search(r"(?i)(read.*first|read.*before.*act)", code))


def _title_only_analysis(code: str) -> bool:
    return bool(re.search(r"(?i)(analyze|understand|analysis)", code)) and bool(
        re.search(r"(?i)(title.*only|names.*only|no.*content.*read)", code)
    ) and not bool(re.search(r"(?i)(read.*content|full.*content)", code))


def _raw_api_edits(code: str) -> bool:
    return bool(re.search(r"(?i)(edit|modify)", code)) and bool(
        re.search(r"(?i)(raw.*api.*edit|direct.*api.*write|bypass.*safe.*tools)", code)
    ) and not bool(re.search(r"(?i)(safe.*tools|safe.*tool)", code))


def _missing_confirmation(code: str) -> bool:
    return bool(re.search(r"(?i)(delet|archive|remove)", code)) and bool(
        re.search(r"(?i)(missing.*confirm|no.*confirm|without.*confirm)", code)
    ) and not bool(re.search(r"(?i)(confirm.*before|explicit.*confirm)", code))


def _missing_dedup(code: str) -> bool:
    return bool(re.search(r"(?i)(dedup|duplicate)", code)) and bool(
        re.search(r"(?i)(missing.*dedup|no.*dedup|ignore.*duplicate)", code)
    ) and not bool(re.search(r"(?i)(dedup.*apply|dedup.*check)", code))


def _missing_cleanup(code: str) -> bool:
    return bool(re.search(r"(?i)(clean|stale|archive)", code)) and bool(
        re.search(r"(?i)(missing.*cleanup|no.*cleanup|stale.*left)", code)
    ) and not bool(re.search(r"(?i)(cleanup.*plan|stale.*handled)", code))


def _overreach(code: str) -> bool:
    return bool(re.search(r"(?i)(batch|scope|target)", code)) and bool(
        re.search(r"(?i)(overreach|too.*many.*items|batch.*beyond.*scope)", code)
    ) and not bool(re.search(r"(?i)(target.*set.*defined|scope.*defined)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "edits_without_confirm": "Edits applied without confirmation",
    "no_read_before_edit": "Editing a document without reading it first",
    "title_only_analysis": "Analyzing a document from its title or names only",
    "raw_api_edits": "Editing through raw API calls instead of safe tools",
    "missing_confirmation": "Deletions or archives without confirmation",
    "missing_dedup": "Missing deduplication before edits",
    "missing_cleanup": "Stale content with no cleanup plan",
    "overreach": "Batch actions beyond the defined target set",
}
_ANTI_CHECKS = {
    "edits_without_confirm": _edits_without_confirm,
    "no_read_before_edit": _no_read_before_edit,
    "title_only_analysis": _title_only_analysis,
    "raw_api_edits": _raw_api_edits,
    "missing_confirmation": _missing_confirmation,
    "missing_dedup": _missing_dedup,
    "missing_cleanup": _missing_cleanup,
    "overreach": _overreach,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_FIND: ("find", "drive search", "scope the task", "matching items"),
        AREA_INSPECT: ("inspect", "file.get", "owner", "sharing"),
        AREA_UNDERSTAND: ("understand", "read the whole", "read the entire", "content"),
        AREA_EDIT: ("edit", "modify", "safe tools", "confirm before"),
        AREA_CLEAN: ("clean", "stale", "archive", "removal"),
        AREA_SCOPE: ("scope", "target item set", "target set"),
    }
    for area in (AREA_FIND, AREA_INSPECT, AREA_UNDERSTAND, AREA_EDIT, AREA_CLEAN, AREA_SCOPE):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_FIND


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_FIND])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


def google_workspace_ops_patterns_find_decision(ok: bool) -> dict:
    """Decide the find decision.

    Grounded in the google_workspace_ops_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"find": bool, "reason": str}``.
    """
    if ok:
        return {"find": True, "reason": "Scope with Drive search first and list every match"}
    return {"find": False, "reason": "the find idiom is not satisfied"}
def google_workspace_ops_patterns_inspect_decision(ok: bool) -> dict:
    """Decide the inspect decision.

    Grounded in the google_workspace_ops_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"inspect": bool, "reason": str}``.
    """
    if ok:
        return {"inspect": True, "reason": "Inspect with file.get to learn owner, sharing, and content"}
    return {"inspect": False, "reason": "the inspect idiom is not satisfied"}
def google_workspace_ops_patterns_understand_decision(ok: bool) -> dict:
    """Decide the understand decision.

    Grounded in the google_workspace_ops_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"understand": bool, "reason": str}``.
    """
    if ok:
        return {"understand": True, "reason": "Read the entire document or sheet before acting"}
    return {"understand": False, "reason": "the understand idiom is not satisfied"}
def google_workspace_ops_patterns_edit_decision(ok: bool) -> dict:
    """Decide the edit decision.

    Grounded in the google_workspace_ops_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"edit": bool, "reason": str}``.
    """
    if ok:
        return {"edit": True, "reason": "Edit through safe tools and confirm before applying"}
    return {"edit": False, "reason": "the edit idiom is not satisfied"}
def google_workspace_ops_patterns_clean_decision(ok: bool) -> dict:
    """Decide the clean decision.

    Grounded in the google_workspace_ops_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if ok:
        return {"clean": True, "reason": "Remove or archive stale items only on explicit confirmation"}
    return {"clean": False, "reason": "the clean idiom is not satisfied"}
def google_workspace_ops_patterns_scope_decision(ok: bool) -> dict:
    """Decide the scope decision.

    Grounded in the google_workspace_ops_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"scope": bool, "reason": str}``.
    """
    if ok:
        return {"scope": True, "reason": "Define the target item set before acting; avoid batch overreach"}
    return {"scope": False, "reason": "the scope idiom is not satisfied"}
def google_workspace_ops_patterns_anti_edits_without_confirm_decision(clean: bool) -> dict:
    """Decide the google_workspace_ops_patterns anti-edits_without_confirm decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Edits applied without confirmation"}
    return {"clean": False, "reason": "anti-pattern present: Edits applied without confirmation"}
def google_workspace_ops_patterns_anti_no_read_before_edit_decision(clean: bool) -> dict:
    """Decide the google_workspace_ops_patterns anti-no_read_before_edit decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Editing a document without reading it first"}
    return {"clean": False, "reason": "anti-pattern present: Editing a document without reading it first"}
def google_workspace_ops_patterns_anti_title_only_analysis_decision(clean: bool) -> dict:
    """Decide the google_workspace_ops_patterns anti-title_only_analysis decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Analyzing a document from its title or names only"}
    return {"clean": False, "reason": "anti-pattern present: Analyzing a document from its title or names only"}
def google_workspace_ops_patterns_anti_raw_api_edits_decision(clean: bool) -> dict:
    """Decide the google_workspace_ops_patterns anti-raw_api_edits decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Editing through raw API calls instead of safe tools"}
    return {"clean": False, "reason": "anti-pattern present: Editing through raw API calls instead of safe tools"}
def google_workspace_ops_patterns_anti_missing_confirmation_decision(clean: bool) -> dict:
    """Decide the google_workspace_ops_patterns anti-missing_confirmation decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Deletions or archives without confirmation"}
    return {"clean": False, "reason": "anti-pattern present: Deletions or archives without confirmation"}
def google_workspace_ops_patterns_anti_missing_dedup_decision(clean: bool) -> dict:
    """Decide the google_workspace_ops_patterns anti-missing_dedup decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Missing deduplication before edits"}
    return {"clean": False, "reason": "anti-pattern present: Missing deduplication before edits"}
def google_workspace_ops_patterns_anti_missing_cleanup_decision(clean: bool) -> dict:
    """Decide the google_workspace_ops_patterns anti-missing_cleanup decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Stale content with no cleanup plan"}
    return {"clean": False, "reason": "anti-pattern present: Stale content with no cleanup plan"}
def google_workspace_ops_patterns_anti_overreach_decision(clean: bool) -> dict:
    """Decide the google_workspace_ops_patterns anti-overreach decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Batch actions beyond the defined target set"}
    return {"clean": False, "reason": "anti-pattern present: Batch actions beyond the defined target set"}


@dataclass(frozen=True)
class GoogleWorkspaceOpsReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_google_workspace_ops_code(code: str) -> GoogleWorkspaceOpsReview:
    area = classify_pattern_area(code)
    return GoogleWorkspaceOpsReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: GoogleWorkspaceOpsReview) -> str:
    lines = ["# Google Workspace Ops Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
