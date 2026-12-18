"""Conventional commit review patterns core (S457).

Deterministic, stdlib-only model of ECC's `conventional-commit-review`
skill: verifying commit messages follow Conventional Commits — type,
optional scope, imperative subject, optional body, and breaking-change
markers. The adoptable deterministic core is the **classification,
idiom selection, anti-pattern detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> commit
  element;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended format;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (missing type, lowercase subject, past-tense subject,
  body not wrapped, missing issue ref, body not separated, missing
  breaking marker, message too long);
* ``ConventionalCommitReview`` / ``review_conventional_commit_code(code)``
  -> a deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_TYPE", "AREA_SCOPE", "AREA_SUBJECT", "AREA_BODY", "AREA_BREAKING",
    "AREA_REF", "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "ConventionalCommitReview", "review_conventional_commit_code",
    "format_review",
"conventional_commit_review_patterns_type_decision", "conventional_commit_review_patterns_scope_decision", "conventional_commit_review_patterns_subject_decision", "conventional_commit_review_patterns_body_decision", "conventional_commit_review_patterns_breaking_decision", "conventional_commit_review_patterns_issue_ref_decision", "conventional_commit_review_patterns_anti_missing_type_decision", "conventional_commit_review_patterns_anti_capitalized_subject_decision", "conventional_commit_review_patterns_anti_past_tense_subject_decision", "conventional_commit_review_patterns_anti_body_not_wrapped_decision", "conventional_commit_review_patterns_anti_missing_issue_ref_decision", "conventional_commit_review_patterns_anti_body_not_separated_decision", "conventional_commit_review_patterns_anti_missing_breaking_marker_decision", "conventional_commit_review_patterns_anti_message_too_long_decision", ]

AREA_TYPE = "type"
AREA_SCOPE = "scope"
AREA_SUBJECT = "subject"
AREA_BODY = "body"
AREA_BREAKING = "breaking"
AREA_REF = "issue_ref"

PATTERN_AREAS: Dict[str, str] = {
    AREA_TYPE: "Commit type and allowed set",
    AREA_SCOPE: "Optional scope brackets",
    AREA_SUBJECT: "Imperative subject line",
    AREA_BODY: "Wrapped body text",
    AREA_BREAKING: "Breaking-change marker",
    AREA_REF: "Issue/ticket references",
}

IDIOMS: Dict[str, str] = {
    AREA_TYPE: "Use an allowed type (feat, fix, docs, style, refactor, perf, test, build, ci, chore, revert)",
    AREA_SCOPE: "Add an optional scope in parentheses when useful",
    AREA_SUBJECT: "Write an imperative, lowercase, concise subject",
    AREA_BODY: "Wrap the body at 72 chars and separate from the subject with a blank line",
    AREA_BREAKING: "Mark breaking changes with ! or a BREAKING CHANGE footer",
    AREA_REF: "Reference issues with #N or #NNN in the footer",
}


def _missing_type(code: str) -> bool:
    return bool(re.match(r"\s*\S", code)) and not bool(re.match(r"^(feat|fix|docs|style|refactor|perf|test|build|ci|chore|revert)(\(|\s|:|!|$)", code, re.IGNORECASE))


def _capitalized_subject(code: str) -> bool:
    return bool(re.search(r"^(?:feat|fix|docs|style|refactor|perf|test|build|ci|chore|revert)(\(.*?\))?[:!]\s+[A-Z]", code, re.MULTILINE))


def _past_tense_subject(code: str) -> bool:
    return bool(re.search(r"^(?:feat|fix|docs|style|refactor|perf|test|build|ci|chore|revert)(\(.*?\))?[:!]\s+(added|updated|fixed|changed|removed|fixed|renamed|deleted)", code, re.MULTILINE | re.IGNORECASE))


def _body_not_wrapped(code: str) -> bool:
    return bool(re.search(r"(?m)^.{80,}$", code))


def _missing_issue_ref(code: str) -> bool:
    return bool(re.search(r"^(feat|fix|docs|style|refactor|perf|test|build|ci|chore|revert)(\(.*?\))?[:!]\s+\S+", code, re.MULTILINE | re.IGNORECASE)) and bool(
        re.search(r"(?i)(resolves|closes|fixes|addresses|part of)", code)
    ) and not bool(re.search(r"#\d+", code))


def _body_not_separated(code: str) -> bool:
    return bool(re.search(r"(?m)^(feat|fix|docs|style|refactor|perf|test|build|ci|chore|revert)(\(.*?\))?[:!].+\n\S", code)) and bool(
        re.search(r"(?m)^.+\n.+\n.+$", code)
    ) and not bool(re.search(r"(?m)^\S+\n\n\S", code))


def _missing_breaking_marker(code: str) -> bool:
    return bool(re.search(r"(?i)(breaking|incompat|no longer|removes|removed|drops|dropped)", code)) and not bool(
        re.search(r"(?i)(!\s*[:!]|BREAKING CHANGE|BREAKING:)", code)
    )


def _message_too_long(code: str) -> bool:
    return len(code) > 400


ANTI_PATTERNS: Dict[str, str] = {
    "missing_type": "commit message missing a valid type",
    "capitalized_subject": "subject starts with a capital letter",
    "past_tense_subject": "subject uses past tense",
    "body_not_wrapped": "body lines exceed the wrap width",
    "missing_issue_ref": "issue reference missing where promised",
    "body_not_separated": "body not separated from the subject",
    "missing_breaking_marker": "breaking change not marked",
    "message_too_long": "commit message too long",
}
_ANTI_CHECKS = {
    "missing_type": _missing_type,
    "capitalized_subject": _capitalized_subject,
    "past_tense_subject": _past_tense_subject,
    "body_not_wrapped": _body_not_wrapped,
    "missing_issue_ref": _missing_issue_ref,
    "body_not_separated": _body_not_separated,
    "missing_breaking_marker": _missing_breaking_marker,
    "message_too_long": _message_too_long,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower()
    signals = {
        AREA_TYPE: ("type", "conventional commit type", "commit type"),
        AREA_SCOPE: ("scope", "brackets", "scope brackets"),
        AREA_SUBJECT: ("subject", "imperative subject"),
        AREA_BODY: ("body", "wrapped", "message body"),
        AREA_BREAKING: ("breaking", "breaking change", "!"),
        AREA_REF: ("issue ref", "ticket", "issue reference", "#"),
    }
    for area in (AREA_TYPE, AREA_SCOPE, AREA_SUBJECT, AREA_BODY, AREA_BREAKING, AREA_REF):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_TYPE


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_TYPE])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


def conventional_commit_review_patterns_type_decision(ok: bool) -> dict:
    """Decide the type decision.

    Grounded in the conventional_commit_review_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"type": bool, "reason": str}``.
    """
    if ok:
        return {"type": True, "reason": "Use an allowed type (feat, fix, docs, style, refactor, perf, test, build, ci, chore, revert)"}
    return {"type": False, "reason": "the type idiom is not satisfied"}
def conventional_commit_review_patterns_scope_decision(ok: bool) -> dict:
    """Decide the scope decision.

    Grounded in the conventional_commit_review_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"scope": bool, "reason": str}``.
    """
    if ok:
        return {"scope": True, "reason": "Add an optional scope in parentheses when useful"}
    return {"scope": False, "reason": "the scope idiom is not satisfied"}
def conventional_commit_review_patterns_subject_decision(ok: bool) -> dict:
    """Decide the subject decision.

    Grounded in the conventional_commit_review_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"subject": bool, "reason": str}``.
    """
    if ok:
        return {"subject": True, "reason": "Write an imperative, lowercase, concise subject"}
    return {"subject": False, "reason": "the subject idiom is not satisfied"}
def conventional_commit_review_patterns_body_decision(ok: bool) -> dict:
    """Decide the body decision.

    Grounded in the conventional_commit_review_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"body": bool, "reason": str}``.
    """
    if ok:
        return {"body": True, "reason": "Wrap the body at 72 chars and separate from the subject with a blank line"}
    return {"body": False, "reason": "the body idiom is not satisfied"}
def conventional_commit_review_patterns_breaking_decision(ok: bool) -> dict:
    """Decide the breaking decision.

    Grounded in the conventional_commit_review_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"breaking": bool, "reason": str}``.
    """
    if ok:
        return {"breaking": True, "reason": "Mark breaking changes with ! or a BREAKING CHANGE footer"}
    return {"breaking": False, "reason": "the breaking idiom is not satisfied"}
def conventional_commit_review_patterns_issue_ref_decision(ok: bool) -> dict:
    """Decide the issue_ref decision.

    Grounded in the conventional_commit_review_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"issue_ref": bool, "reason": str}``.
    """
    if ok:
        return {"issue_ref": True, "reason": "Reference issues with #N or #NNN in the footer"}
    return {"issue_ref": False, "reason": "the issue_ref idiom is not satisfied"}
def conventional_commit_review_patterns_anti_missing_type_decision(clean: bool) -> dict:
    """Decide the conventional_commit_review_patterns anti-missing_type decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: commit message missing a valid type"}
    return {"clean": False, "reason": "anti-pattern present: commit message missing a valid type"}
def conventional_commit_review_patterns_anti_capitalized_subject_decision(clean: bool) -> dict:
    """Decide the conventional_commit_review_patterns anti-capitalized_subject decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: subject starts with a capital letter"}
    return {"clean": False, "reason": "anti-pattern present: subject starts with a capital letter"}
def conventional_commit_review_patterns_anti_past_tense_subject_decision(clean: bool) -> dict:
    """Decide the conventional_commit_review_patterns anti-past_tense_subject decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: subject uses past tense"}
    return {"clean": False, "reason": "anti-pattern present: subject uses past tense"}
def conventional_commit_review_patterns_anti_body_not_wrapped_decision(clean: bool) -> dict:
    """Decide the conventional_commit_review_patterns anti-body_not_wrapped decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: body lines exceed the wrap width"}
    return {"clean": False, "reason": "anti-pattern present: body lines exceed the wrap width"}
def conventional_commit_review_patterns_anti_missing_issue_ref_decision(clean: bool) -> dict:
    """Decide the conventional_commit_review_patterns anti-missing_issue_ref decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: issue reference missing where promised"}
    return {"clean": False, "reason": "anti-pattern present: issue reference missing where promised"}
def conventional_commit_review_patterns_anti_body_not_separated_decision(clean: bool) -> dict:
    """Decide the conventional_commit_review_patterns anti-body_not_separated decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: body not separated from the subject"}
    return {"clean": False, "reason": "anti-pattern present: body not separated from the subject"}
def conventional_commit_review_patterns_anti_missing_breaking_marker_decision(clean: bool) -> dict:
    """Decide the conventional_commit_review_patterns anti-missing_breaking_marker decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: breaking change not marked"}
    return {"clean": False, "reason": "anti-pattern present: breaking change not marked"}
def conventional_commit_review_patterns_anti_message_too_long_decision(clean: bool) -> dict:
    """Decide the conventional_commit_review_patterns anti-message_too_long decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: commit message too long"}
    return {"clean": False, "reason": "anti-pattern present: commit message too long"}


@dataclass(frozen=True)
class ConventionalCommitReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_conventional_commit_code(code: str) -> ConventionalCommitReview:
    area = classify_pattern_area(code)
    return ConventionalCommitReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: ConventionalCommitReview) -> str:
    lines = ["# Conventional Commit Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
