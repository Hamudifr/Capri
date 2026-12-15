"""CodeHealth MCP patterns core (S538).

Deterministic, stdlib-only model of ECC's `codehealth-mcp` skill:
real-time structural code health via the CodeScene MCP — review before
edits, verify score deltas after changes, gate commits and PRs. The
adoptable deterministic core is the **classification, idiom
selection, anti-pattern detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> health area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (edit first check later, ignore score drop, broad
  refactor on red file, invented scores, skipped gate, missing
  baseline, no delta check, no MCP-down handling),
* ``CodeHealthMcpReview`` / ``review_codehealth_mcp_code(code)`` -> a
  deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_REVIEW", "AREA_SCORE", "AREA_GATE", "AREA_DELTA", "AREA_BASELINE", "AREA_FALLBACK",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "CodeHealthMcpReview", "review_codehealth_mcp_code", "format_review",
"codehealth_mcp_patterns_pre_edit_review_decision", "codehealth_mcp_patterns_post_change_score_decision", "codehealth_mcp_patterns_commit_pr_gate_decision", "codehealth_mcp_patterns_delta_check_decision", "codehealth_mcp_patterns_baseline_decision", "codehealth_mcp_patterns_unavailable_fallback_decision", "codehealth_mcp_patterns_anti_edit_first_check_later_decision", "codehealth_mcp_patterns_anti_ignore_score_drop_decision", "codehealth_mcp_patterns_anti_broad_refactor_red_decision", "codehealth_mcp_patterns_anti_invented_scores_decision", "codehealth_mcp_patterns_anti_skipped_gate_decision", "codehealth_mcp_patterns_anti_missing_baseline_decision", "codehealth_mcp_patterns_anti_no_delta_check_decision", "codehealth_mcp_patterns_anti_no_mcp_down_decision", ]

AREA_REVIEW = "pre_edit_review"
AREA_SCORE = "post_change_score"
AREA_GATE = "commit_pr_gate"
AREA_DELTA = "delta_check"
AREA_BASELINE = "baseline"
AREA_FALLBACK = "unavailable_fallback"

PATTERN_AREAS: Dict[str, str] = {
    AREA_REVIEW: "Pre-edit review: run code_health_review before touching a file",
    AREA_SCORE: "Post-change score: run code_health_score after each change",
    AREA_GATE: "Commit/PR gate: pre_commit safeguard before commit, analyze_change_set before PR",
    AREA_DELTA: "Delta check: compare to the baseline; a regression must be fixed first",
    AREA_BASELINE: "Baseline: record the baseline score and listed smells before editing",
    AREA_FALLBACK: "Unavailable fallback: when the MCP is down, skip the check and say so",
}

IDIOMS: Dict[str, str] = {
    AREA_REVIEW: "Review the file with code_health_review before editing it",
    AREA_SCORE: "Score the file after each change",
    AREA_GATE: "Gate commits with the pre-commit safeguard and PRs with analyze_change_set",
    AREA_DELTA: "Compare the post-change score to the baseline",
    AREA_BASELINE: "Record the baseline score and smells before editing",
    AREA_FALLBACK: "When the MCP is unavailable, skip the check and say so; never invent scores",
}


def _edit_first_check_later(code: str) -> bool:
    return bool(re.search(r"(?i)(edit|check)", code)) and bool(
        re.search(r"(?i)(edit.*first.*check.*later|check.*after.*edit.*only)", code)
    ) and not bool(re.search(r"(?i)(review.*before.*edit|check.*before.*edit)", code))


def _ignore_score_drop(code: str) -> bool:
    return bool(re.search(r"(?i)(score|regress)", code)) and bool(
        re.search(r"(?i)(ignore.*score.*drop|score.*drop.*accepted|mark.*done.*score.*lower)", code)
    ) and not bool(re.search(r"(?i)(fix.*before.*continu|score.*regress.*fix)", code))


def _broad_refactor_red(code: str) -> bool:
    return bool(re.search(r"(?i)(refactor|score)", code)) and bool(
        re.search(r"(?i)(broad.*refactor.*red|refactor.*below.*5|drive.?by.*red)", code)
    ) and not bool(re.search(r"(?i)(narrow.*scope|scope.*narrow)", code))


def _invented_scores(code: str) -> bool:
    return bool(re.search(r"(?i)(score|health)", code)) and bool(
        re.search(r"(?i)(invent.*score|fake.*score|guess.*score)", code)
    ) and not bool(re.search(r"(?i)(measure.*score|from.*tool|actual.*score)", code))


def _skipped_gate(code: str) -> bool:
    return bool(re.search(r"(?i)(commit|pr|gate)", code)) and bool(
        re.search(r"(?i)(skip.*gate|no.*gate|gate.*omitted)", code)
    ) and not bool(re.search(r"(?i)(safeguard.*before.*commit|gate.*passed)", code))


def _missing_baseline(code: str) -> bool:
    return bool(re.search(r"(?i)(baseline|score)", code)) and bool(
        re.search(r"(?i)(missing.*baseline|no.*baseline.*record|baseline.*omitted)", code)
    ) and not bool(re.search(r"(?i)(baseline.*recorded|record.*baseline)", code))


def _no_delta_check(code: str) -> bool:
    return bool(re.search(r"(?i)(delta|score)", code)) and bool(
        re.search(r"(?i)(no.*delta.*check|delta.*omitted|skip.*delta)", code)
    ) and not bool(re.search(r"(?i)(delta.*check.*performed|delta.*checked|compare.*to.*baseline)", code))


def _no_mcp_down(code: str) -> bool:
    return bool(re.search(r"(?i)(mcp|unavailable)", code)) and bool(
        re.search(r"(?i)(no.*mcp.*down.*handling|mcp.*down.*ignored|invent.*when.*down)", code)
    ) and not bool(re.search(r"(?i)(skip.*check.*say.*so|when.*mcp.*unavailable)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "edit_first_check_later": "Editing first and checking code health later",
    "ignore_score_drop": "Ignoring a code health score drop and marking done",
    "broad_refactor_red": "Broad refactoring on a red-score file instead of narrow scope",
    "invented_scores": "Inventing or guessing code health scores",
    "skipped_gate": "Skipping the commit or PR code health gate",
    "missing_baseline": "Editing without recording a baseline score",
    "no_delta_check": "No delta check against the baseline after changes",
    "no_mcp_down": "No handling when the MCP is unavailable; inventing scores",
}
_ANTI_CHECKS = {
    "edit_first_check_later": _edit_first_check_later,
    "ignore_score_drop": _ignore_score_drop,
    "broad_refactor_red": _broad_refactor_red,
    "invented_scores": _invented_scores,
    "skipped_gate": _skipped_gate,
    "missing_baseline": _missing_baseline,
    "no_delta_check": _no_delta_check,
    "no_mcp_down": _no_mcp_down,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_REVIEW: ("pre-edit review", "review before", "before editing", "code_health_review"),
        AREA_SCORE: ("post-change score", "score after", "after each change"),
        AREA_GATE: ("commit pr gate", "commit gate", "pr gate", "safeguard", "analyze_change_set"),
        AREA_DELTA: ("delta check", "delta", "compare to baseline", "regression"),
        AREA_BASELINE: ("baseline", "record baseline"),
        AREA_FALLBACK: ("unavailable fallback", "mcp down", "unavailable", "fallback"),
    }
    for area in (AREA_REVIEW, AREA_SCORE, AREA_GATE, AREA_DELTA, AREA_BASELINE, AREA_FALLBACK):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_REVIEW


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_REVIEW])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


def codehealth_mcp_patterns_pre_edit_review_decision(ok: bool) -> dict:
    """Decide the pre_edit_review decision.

    Grounded in the codehealth_mcp_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"pre_edit_review": bool, "reason": str}``.
    """
    if ok:
        return {"pre_edit_review": True, "reason": "Review the file with code_health_review before editing it"}
    return {"pre_edit_review": False, "reason": "the pre_edit_review idiom is not satisfied"}
def codehealth_mcp_patterns_post_change_score_decision(ok: bool) -> dict:
    """Decide the post_change_score decision.

    Grounded in the codehealth_mcp_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"post_change_score": bool, "reason": str}``.
    """
    if ok:
        return {"post_change_score": True, "reason": "Score the file after each change"}
    return {"post_change_score": False, "reason": "the post_change_score idiom is not satisfied"}
def codehealth_mcp_patterns_commit_pr_gate_decision(ok: bool) -> dict:
    """Decide the commit_pr_gate decision.

    Grounded in the codehealth_mcp_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"commit_pr_gate": bool, "reason": str}``.
    """
    if ok:
        return {"commit_pr_gate": True, "reason": "Gate commits with the pre-commit safeguard and PRs with analyze_change_set"}
    return {"commit_pr_gate": False, "reason": "the commit_pr_gate idiom is not satisfied"}
def codehealth_mcp_patterns_delta_check_decision(ok: bool) -> dict:
    """Decide the delta_check decision.

    Grounded in the codehealth_mcp_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"delta_check": bool, "reason": str}``.
    """
    if ok:
        return {"delta_check": True, "reason": "Compare the post-change score to the baseline"}
    return {"delta_check": False, "reason": "the delta_check idiom is not satisfied"}
def codehealth_mcp_patterns_baseline_decision(ok: bool) -> dict:
    """Decide the baseline decision.

    Grounded in the codehealth_mcp_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"baseline": bool, "reason": str}``.
    """
    if ok:
        return {"baseline": True, "reason": "Record the baseline score and smells before editing"}
    return {"baseline": False, "reason": "the baseline idiom is not satisfied"}
def codehealth_mcp_patterns_unavailable_fallback_decision(ok: bool) -> dict:
    """Decide the unavailable_fallback decision.

    Grounded in the codehealth_mcp_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"unavailable_fallback": bool, "reason": str}``.
    """
    if ok:
        return {"unavailable_fallback": True, "reason": "When the MCP is unavailable, skip the check and say so; never invent scores"}
    return {"unavailable_fallback": False, "reason": "the unavailable_fallback idiom is not satisfied"}
def codehealth_mcp_patterns_anti_edit_first_check_later_decision(clean: bool) -> dict:
    """Decide the codehealth_mcp_patterns anti-edit_first_check_later decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Editing first and checking code health later"}
    return {"clean": False, "reason": "anti-pattern present: Editing first and checking code health later"}
def codehealth_mcp_patterns_anti_ignore_score_drop_decision(clean: bool) -> dict:
    """Decide the codehealth_mcp_patterns anti-ignore_score_drop decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Ignoring a code health score drop and marking done"}
    return {"clean": False, "reason": "anti-pattern present: Ignoring a code health score drop and marking done"}
def codehealth_mcp_patterns_anti_broad_refactor_red_decision(clean: bool) -> dict:
    """Decide the codehealth_mcp_patterns anti-broad_refactor_red decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Broad refactoring on a red-score file instead of narrow scope"}
    return {"clean": False, "reason": "anti-pattern present: Broad refactoring on a red-score file instead of narrow scope"}
def codehealth_mcp_patterns_anti_invented_scores_decision(clean: bool) -> dict:
    """Decide the codehealth_mcp_patterns anti-invented_scores decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Inventing or guessing code health scores"}
    return {"clean": False, "reason": "anti-pattern present: Inventing or guessing code health scores"}
def codehealth_mcp_patterns_anti_skipped_gate_decision(clean: bool) -> dict:
    """Decide the codehealth_mcp_patterns anti-skipped_gate decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Skipping the commit or PR code health gate"}
    return {"clean": False, "reason": "anti-pattern present: Skipping the commit or PR code health gate"}
def codehealth_mcp_patterns_anti_missing_baseline_decision(clean: bool) -> dict:
    """Decide the codehealth_mcp_patterns anti-missing_baseline decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Editing without recording a baseline score"}
    return {"clean": False, "reason": "anti-pattern present: Editing without recording a baseline score"}
def codehealth_mcp_patterns_anti_no_delta_check_decision(clean: bool) -> dict:
    """Decide the codehealth_mcp_patterns anti-no_delta_check decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: No delta check against the baseline after changes"}
    return {"clean": False, "reason": "anti-pattern present: No delta check against the baseline after changes"}
def codehealth_mcp_patterns_anti_no_mcp_down_decision(clean: bool) -> dict:
    """Decide the codehealth_mcp_patterns anti-no_mcp_down decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: No handling when the MCP is unavailable; inventing scores"}
    return {"clean": False, "reason": "anti-pattern present: No handling when the MCP is unavailable; inventing scores"}


@dataclass(frozen=True)
class CodeHealthMcpReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_codehealth_mcp_code(code: str) -> CodeHealthMcpReview:
    area = classify_pattern_area(code)
    return CodeHealthMcpReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: CodeHealthMcpReview) -> str:
    lines = ["# CodeHealth MCP Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
