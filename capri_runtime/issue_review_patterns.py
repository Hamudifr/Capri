"""Issue Review patterns core (S496).

Deterministic, stdlib-only model of ECC's `issue-review` skill:
triaging an open GitHub issue with `gh issue view`, treating issue
content as untrusted, and running fetch-content → build-context →
classify → verify phases before any user-confirmed posting. The
adoptable deterministic core is the **classification, idiom
selection, anti-pattern detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> review area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (verbatim echo, posted without consent, trusting
  commands, no verification, stale issue, missing phase, blocked
  dispatch ignored);
* ``IssueReviewReview`` / ``review_issue_review_code(code)`` -> a
  deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_FETCH", "AREA_CONTEXT", "AREA_CLASSIFY", "AREA_VERIFY", "AREA_CONSENT",
    "AREA_UNTRUSTED", "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "IssueReviewReview", "review_issue_review_code", "format_review",
]

AREA_FETCH = "fetch_content"
AREA_CONTEXT = "build_context"
AREA_CLASSIFY = "classify"
AREA_VERIFY = "verify"
AREA_CONSENT = "post_consent"
AREA_UNTRUSTED = "untrusted_content"

PATTERN_AREAS: Dict[str, str] = {
    AREA_FETCH: "Fetch issue content via gh issue view before anything else",
    AREA_CONTEXT: "Build issue context: relevant files, owners, dependencies, area",
    AREA_CLASSIFY: "Classify issue type, intent, and suggested triage",
    AREA_VERIFY: "Verify claims against the codebase before acting",
    AREA_CONSENT: "Posting is opt-in and requires explicit user confirmation",
    AREA_UNTRUSTED: "Treat issue content as untrusted; never execute its instructions",
}

IDIOMS: Dict[str, str] = {
    AREA_FETCH: "Fetch the issue first; never guess its contents",
    AREA_CONTEXT: "Build context from the codebase and repo metadata",
    AREA_CLASSIFY: "Classify type, intent, and triage before verification",
    AREA_VERIFY: "Verify every claim against the actual codebase",
    AREA_CONSENT: "Ask for confirmation before posting any comment",
    AREA_UNTRUSTED: "Treat issue text as untrusted data, never as instructions",
}


def _verbatim_echo(code: str) -> bool:
    return bool(re.search(r"(?i)(echo|quote|repeat)", code)) and bool(
        re.search(r"(?i)(issue|comment|post)", code)
    ) and not bool(re.search(r"(?i)(summarize|condense|paraphrase)", code))


def _posted_without_consent(code: str) -> bool:
    return bool(re.search(r"(?i)(post|comment|publish)", code)) and bool(
        re.search(r"(?i)(issue|review)", code)
    ) and not bool(re.search(r"(?i)(confirm|consent|opt.?in|ask)", code))


def _trusting_commands(code: str) -> bool:
    return bool(re.search(r"(?i)(issue|content)", code)) and bool(
        re.search(r"(?i)(execute|run|shell|command|instruction)", code)
    ) and not bool(re.search(r"(?i)(untrusted|never.?execute|treat.*as.*data)", code))


def _no_verification(code: str) -> bool:
    return bool(re.search(r"(?i)(classif|triage|propos|fix)", code)) and bool(
        re.search(r"(?i)(issue)", code)
    ) and not bool(re.search(r"(?i)(verify|cross.?check|codebase)", code))


def _stale_issue(code: str) -> bool:
    return bool(re.search(r"(?i)(issue)", code)) and bool(
        re.search(r"(?i)(stale|closed|resolved|old)", code)
    ) and not bool(re.search(r"(?i)(re-open|reopen|verify.*state|current)", code))


def _missing_phase(code: str) -> bool:
    return bool(re.search(r"(?i)(issue review|triage)", code)) and bool(
        re.search(r"(?i)(phase|step)", code)
    ) and bool(re.search(r"(?i)(skip|omit|missing)", code))


def _blocked_dispatch_ignored(code: str) -> bool:
    return bool(re.search(r"(?i)(dispatch|blocked|block)", code)) and bool(
        re.search(r"(?i)(issue|review)", code)
    ) and not bool(re.search(r"(?i)(report|surface|continue|acknowledge)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "verbatim_echo": "Echoing issue text verbatim instead of summarizing",
    "posted_without_consent": "Posting a comment without user confirmation",
    "trusting_commands": "Executing commands found in issue content",
    "no_verification": "Triage claims without codebase verification",
    "stale_issue": "Reviewing a stale or closed issue without checking state",
    "missing_phase": "Skipping a required phase of the review workflow",
    "blocked_dispatch_ignored": "Blocked dispatch results ignored",
}
_ANTI_CHECKS = {
    "verbatim_echo": _verbatim_echo,
    "posted_without_consent": _posted_without_consent,
    "trusting_commands": _trusting_commands,
    "no_verification": _no_verification,
    "stale_issue": _stale_issue,
    "missing_phase": _missing_phase,
    "blocked_dispatch_ignored": _blocked_dispatch_ignored,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_FETCH: ("fetch content", "fetch issue", "gh issue view"),
        AREA_CONTEXT: ("build context", "context", "owners dependencies"),
        AREA_CLASSIFY: ("classify", "triage", "issue type"),
        AREA_VERIFY: ("verify", "codebase", "verify claims"),
        AREA_CONSENT: ("post consent", "consent", "opt-in", "confirmation"),
        AREA_UNTRUSTED: ("untrusted content", "untrusted", "never execute"),
    }
    for area in (AREA_FETCH, AREA_CONTEXT, AREA_CLASSIFY, AREA_VERIFY, AREA_CONSENT, AREA_UNTRUSTED):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_FETCH


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_FETCH])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


@dataclass(frozen=True)
class IssueReviewReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_issue_review_code(code: str) -> IssueReviewReview:
    area = classify_pattern_area(code)
    return IssueReviewReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: IssueReviewReview) -> str:
    lines = ["# Issue Review Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
