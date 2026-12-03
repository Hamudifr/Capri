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
]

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
