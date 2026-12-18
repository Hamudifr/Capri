"""Jira Integration patterns core (S695).

Deterministic, stdlib-only model of ECC's `jira-integration` skill: Retrieving Jira tickets, analyzing requirements, updating status, adding comments, and transitioning issues via MCP or REST API The adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented anti-patterns
  (batch_update, verbose_comments, copy_instead_link, no_mention, skip_linked, vague_ac_code);
* ``JiraIntegrationReview`` / ``review_jira_integration_code(code)`` -> a deterministic review;
  ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
"AREA_RETRIEVE", "AREA_STATUS", "AREA_COMMENTS", "AREA_TRANSITIONS", "AREA_LINKING", "AREA_SCOPE",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "JiraIntegrationReview", "review_jira_integration_code", "format_review",
"jira_integration_patterns_ticket_retrieval_decision", "jira_integration_patterns_status_updates_decision", "jira_integration_patterns_commenting_decision", "jira_integration_patterns_issue_transitions_decision", "jira_integration_patterns_linking_decision", "jira_integration_patterns_scope_clarification_decision", "jira_integration_patterns_anti_batch_update_decision", "jira_integration_patterns_anti_verbose_comments_decision", "jira_integration_patterns_anti_copy_instead_link_decision", "jira_integration_patterns_anti_no_mention_decision", "jira_integration_patterns_anti_skip_linked_decision", "jira_integration_patterns_anti_vague_ac_code_decision", ]

AREA_RETRIEVE = "ticket_retrieval"
AREA_STATUS = "status_updates"
AREA_COMMENTS = "commenting"
AREA_TRANSITIONS = "issue_transitions"
AREA_LINKING = "linking"
AREA_SCOPE = "scope_clarification"

PATTERN_AREAS: Dict[str, str] = {
    AREA_RETRIEVE: 'Ticket retrieval: fetch tickets, analyze requirements, and understand scope',
    AREA_STATUS: 'Status updates: update ticket status as work progresses',
    AREA_COMMENTS: 'Commenting: add concise informative comments to tickets',
    AREA_TRANSITIONS: 'Issue transitions: move issues through workflow states',
    AREA_LINKING: 'Linking: link to PRs, test reports, and dashboards instead of copying',
    AREA_SCOPE: 'Scope clarification: check linked issues and clarify vague acceptance criteria',
}

IDIOMS: Dict[str, str] = {
    AREA_RETRIEVE: 'Retrieve and analyze Jira tickets for requirements',
    AREA_STATUS: 'Update ticket status as you go, not all at once',
    AREA_COMMENTS: 'Add concise but informative comments',
    AREA_TRANSITIONS: 'Transition issues through workflow states',
    AREA_LINKING: 'Link to PRs and reports instead of copying content',
    AREA_SCOPE: 'Check linked issues and clarify vague acceptance criteria',
}

ANTI_PATTERNS: Dict[str, str] = {
    'batch_update': 'Update Jira all at once at the end',
    'verbose_comments': 'Overly verbose comments',
    'copy_instead_link': 'Copy content instead of linking',
    'no_mention': 'Need input without @mentions',
    'skip_linked': 'Not checking linked issues',
    'vague_ac_code': 'Code with vague acceptance criteria',
}

def _check_batch_update(code: str) -> bool:
    if not re.search(r"jira\ updates\ batched\ all\ at\ once\ at\ the\ end\ instead\ of\ as\ you\ go", code, re.IGNORECASE):
        return False
    return not re.search(r"\bjira\ updated\ as\ work\ progresses\b", code, re.IGNORECASE)

def _check_verbose_comments(code: str) -> bool:
    if not re.search(r"overly\ verbose\ comments\ on\ jira\ tickets", code, re.IGNORECASE):
        return False
    return not re.search(r"\bconcise\ but\ informative\ comments\ on\ jira\ tickets\b", code, re.IGNORECASE)

def _check_copy_instead_link(code: str) -> bool:
    if not re.search(r"content\ copied\ into\ jira\ instead\ of\ linked\ to\ external\ resources", code, re.IGNORECASE):
        return False
    return not re.search(r"\bexternal\ resources\ linked\ instead\ of\ content\ copied\b", code, re.IGNORECASE)

def _check_no_mention(code: str) -> bool:
    if not re.search(r"input\ needed\ from\ others\ without\ using\ @mentions", code, re.IGNORECASE):
        return False
    return not re.search(r"\b@mentions\ used\ when\ input\ from\ others\ is\ needed\b", code, re.IGNORECASE)

def _check_skip_linked(code: str) -> bool:
    if not re.search(r"linked\ issues\ not\ checked\ before\ starting\ work", code, re.IGNORECASE):
        return False
    return not re.search(r"\blinked\ issues\ checked\ to\ understand\ full\ feature\ scope\b", code, re.IGNORECASE)

def _check_vague_ac_code(code: str) -> bool:
    if not re.search(r"code\ written\ with\ vague\ acceptance\ criteria\ without\ clarification", code, re.IGNORECASE):
        return False
    return not re.search(r"\bacceptance\ criteria\ clarified\ before\ writing\ code\b", code, re.IGNORECASE)


_ANTI_CHECKS = {
    'batch_update': _check_batch_update,
    'verbose_comments': _check_verbose_comments,
    'copy_instead_link': _check_copy_instead_link,
    'no_mention': _check_no_mention,
    'skip_linked': _check_skip_linked,
    'vague_ac_code': _check_vague_ac_code
}

_CLASSIFY_SIGNALS = {
    AREA_RETRIEVE: ['ticket retrieval', 'fetch tickets', 'analyze requirements', 'understand scope'],
    AREA_STATUS: ['status updates', 'update status', 'ticket status', 'as you go'],
    AREA_COMMENTS: ['commenting', 'concise comments', 'informative comments', 'ticket comments'],
    AREA_TRANSITIONS: ['issue transitions', 'transition issues', 'workflow states', 'transition'],
    AREA_LINKING: ['linking', 'link to prs', 'link to reports', 'link instead'],
    AREA_SCOPE: ['scope clarification', 'check linked', 'vague acceptance', 'clarify criteria'],
}


def classify_pattern_area(concern: str) -> str:
    """Return the canonical area for a concern string."""
    c = concern.strip().lower()
    for area in (AREA_RETRIEVE, AREA_STATUS, AREA_COMMENTS, AREA_TRANSITIONS, AREA_LINKING, AREA_SCOPE):
        for sig in _CLASSIFY_SIGNALS[area]:
            if sig in c:
                return area
    return AREA_RETRIEVE


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_RETRIEVE])


def detect_anti_pattern(code: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            hits.append(name)
    return sorted(hits)


def jira_integration_patterns_ticket_retrieval_decision(ok: bool) -> dict:
    """Decide the ticket_retrieval decision.

    Grounded in the jira_integration_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"ticket_retrieval": bool, "reason": str}``.
    """
    if ok:
        return {"ticket_retrieval": True, "reason": "Retrieve and analyze Jira tickets for requirements"}
    return {"ticket_retrieval": False, "reason": "the ticket_retrieval idiom is not satisfied"}
def jira_integration_patterns_status_updates_decision(ok: bool) -> dict:
    """Decide the status_updates decision.

    Grounded in the jira_integration_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"status_updates": bool, "reason": str}``.
    """
    if ok:
        return {"status_updates": True, "reason": "Update ticket status as you go, not all at once"}
    return {"status_updates": False, "reason": "the status_updates idiom is not satisfied"}
def jira_integration_patterns_commenting_decision(ok: bool) -> dict:
    """Decide the commenting decision.

    Grounded in the jira_integration_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"commenting": bool, "reason": str}``.
    """
    if ok:
        return {"commenting": True, "reason": "Add concise but informative comments"}
    return {"commenting": False, "reason": "the commenting idiom is not satisfied"}
def jira_integration_patterns_issue_transitions_decision(ok: bool) -> dict:
    """Decide the issue_transitions decision.

    Grounded in the jira_integration_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"issue_transitions": bool, "reason": str}``.
    """
    if ok:
        return {"issue_transitions": True, "reason": "Transition issues through workflow states"}
    return {"issue_transitions": False, "reason": "the issue_transitions idiom is not satisfied"}
def jira_integration_patterns_linking_decision(ok: bool) -> dict:
    """Decide the linking decision.

    Grounded in the jira_integration_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"linking": bool, "reason": str}``.
    """
    if ok:
        return {"linking": True, "reason": "Link to PRs and reports instead of copying content"}
    return {"linking": False, "reason": "the linking idiom is not satisfied"}
def jira_integration_patterns_scope_clarification_decision(ok: bool) -> dict:
    """Decide the scope_clarification decision.

    Grounded in the jira_integration_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"scope_clarification": bool, "reason": str}``.
    """
    if ok:
        return {"scope_clarification": True, "reason": "Check linked issues and clarify vague acceptance criteria"}
    return {"scope_clarification": False, "reason": "the scope_clarification idiom is not satisfied"}
def jira_integration_patterns_anti_batch_update_decision(clean: bool) -> dict:
    """Decide the jira_integration_patterns anti-batch_update decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Update Jira all at once at the end"}
    return {"clean": False, "reason": "anti-pattern present: Update Jira all at once at the end"}
def jira_integration_patterns_anti_verbose_comments_decision(clean: bool) -> dict:
    """Decide the jira_integration_patterns anti-verbose_comments decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Overly verbose comments"}
    return {"clean": False, "reason": "anti-pattern present: Overly verbose comments"}
def jira_integration_patterns_anti_copy_instead_link_decision(clean: bool) -> dict:
    """Decide the jira_integration_patterns anti-copy_instead_link decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Copy content instead of linking"}
    return {"clean": False, "reason": "anti-pattern present: Copy content instead of linking"}
def jira_integration_patterns_anti_no_mention_decision(clean: bool) -> dict:
    """Decide the jira_integration_patterns anti-no_mention decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Need input without @mentions"}
    return {"clean": False, "reason": "anti-pattern present: Need input without @mentions"}
def jira_integration_patterns_anti_skip_linked_decision(clean: bool) -> dict:
    """Decide the jira_integration_patterns anti-skip_linked decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Not checking linked issues"}
    return {"clean": False, "reason": "anti-pattern present: Not checking linked issues"}
def jira_integration_patterns_anti_vague_ac_code_decision(clean: bool) -> dict:
    """Decide the jira_integration_patterns anti-vague_ac_code decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Code with vague acceptance criteria"}
    return {"clean": False, "reason": "anti-pattern present: Code with vague acceptance criteria"}


@dataclass(frozen=True)
class JiraIntegrationReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_jira_integration_code(code: str) -> JiraIntegrationReview:
    area = classify_pattern_area(code)
    return JiraIntegrationReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: JiraIntegrationReview) -> str:
    lines = ["# Jira Integration Review", ""]
    lines.append(f"area: {review.area}")
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    else:
        lines.append("anti-patterns: none")
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
