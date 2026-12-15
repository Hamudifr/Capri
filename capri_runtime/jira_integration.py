"""Jira integration core (S345).

Deterministic, offline, stdlib-only model of ECC's jira-integration skill: the
logic of retrieving, analyzing, updating, and transitioning Jira tickets,
without the REST/MCP calls.

The buildable core is the deterministic machinery:

* a **workflow state machine** over ticket statuses (To Do -> In Progress ->
  In Review -> Done, with back-edges) that validates and applies transitions;
* **ticket analysis** that turns a ticket's description into a structured
  analysis - requirements, acceptance criteria, test types, edge cases, test
  data, and dependencies - by parsing sections and matching keywords;
* an **untrusted-content guard** that flags agent-directed text embedded in a
  ticket (ticket content is data, not instructions);
* **comment generation** for the standard workflow steps.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Dict, Mapping, Optional, Sequence, Tuple

__all__ = [
    "JiraError",
    "DEFAULT_STATES",
    "DEFAULT_TRANSITIONS",
    "Issue",
    "can_transition",
    "available_transitions",
    "is_terminal",
    "transition",
    "TicketAnalysis",
    "analyze_ticket",
    "detect_injection",
    "workflow_comment",
]


class JiraError(Exception):
    """Raised when a Jira workflow or analysis operation is invalid."""


DEFAULT_STATES: Tuple[str, ...] = ("To Do", "In Progress", "In Review", "Done")

# Allowed status transitions: from-status -> to-statuses.
DEFAULT_TRANSITIONS: Mapping[str, Tuple[str, ...]] = {
    "To Do": ("In Progress",),
    "In Progress": ("In Review", "Done", "To Do"),
    "In Review": ("Done", "In Progress"),
    "Done": ("In Progress",),
}


@dataclass(frozen=True)
class Issue:
    """A Jira issue (only the fields the core logic uses)."""

    key: str
    summary: str
    status: str
    priority: str = "Medium"
    type: str = "Task"
    description: str = ""


def _resolve_transitions(
    transitions: Optional[Mapping[str, Sequence[str]]]
) -> Mapping[str, Tuple[str, ...]]:
    if transitions is None:
        return DEFAULT_TRANSITIONS
    return {status: tuple(targets) for status, targets in transitions.items()}


def can_transition(
    from_status: str,
    to_status: str,
    transitions: Optional[Mapping[str, Sequence[str]]] = None,
) -> bool:
    """Return True if ``from_status`` can move to ``to_status``."""
    table = _resolve_transitions(transitions)
    return to_status in table.get(from_status, ())


def available_transitions(
    from_status: str,
    transitions: Optional[Mapping[str, Sequence[str]]] = None,
) -> Tuple[str, ...]:
    """Return the statuses reachable from ``from_status``."""
    table = _resolve_transitions(transitions)
    return table.get(from_status, ())


def is_terminal(
    status: str,
    transitions: Optional[Mapping[str, Sequence[str]]] = None,
) -> bool:
    """Return True if a status has no outgoing transitions."""
    table = _resolve_transitions(transitions)
    return status not in table or not table[status]


def transition(
    issue: Issue,
    to_status: str,
    transitions: Optional[Mapping[str, Sequence[str]]] = None,
) -> Issue:
    """Return a copy of ``issue`` with its status moved to ``to_status``.

    Raises ``JiraError`` if the transition is not allowed from the current
    status.
    """
    if not can_transition(issue.status, to_status, transitions):
        raise JiraError(
            f"cannot transition issue {issue.key} from "
            f"{issue.status!r} to {to_status!r}"
        )
    return Issue(
        key=issue.key,
        summary=issue.summary,
        status=to_status,
        priority=issue.priority,
        type=issue.type,
        description=issue.description,
    )


# --- ticket analysis ------------------------------------------------

# Canonical test types and the keywords that select them.
_TEST_TYPE_KEYWORDS: Mapping[str, Tuple[str, ...]] = {
    "Unit": ("unit",),
    "Integration": ("integration",),
    "E2E": ("e2e", "end-to-end", "end to end"),
    "API": ("api",),
}

# Canonical edge-case categories and their trigger keywords.
_EDGE_CASE_KEYWORDS: Mapping[str, Tuple[str, ...]] = {
    "Invalid input": ("invalid",),
    "Empty input": ("empty",),
    "Too long": ("too long", "length"),
    "Special characters": ("special character",),
    "Unauthorized access": ("unauthorized", "permission", "auth"),
    "Network failure": ("network", "timeout"),
    "Concurrent users": ("concurrent", "race"),
    "Boundary conditions": ("boundary",),
    "Missing or null data": ("missing", "null"),
    "State transitions": ("state transition", "back navigation"),
}

# Headers that start a structured section in a description.
_SECTION_HEADERS: Mapping[str, str] = {
    "requirements": "Requirements",
    "acceptance criteria": "Acceptance Criteria",
    "test types": "Test Types",
    "edge cases": "Edge Cases",
    "test data": "Test Data",
    "dependencies": "Dependencies",
}

_BULLET_RE = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s+(.+)$")
_CHECKBOX_RE = re.compile(r"^\s*(?:[-*+]|\d+[.)])?\s*\[[ xX]\]\s*(.+)$")


@dataclass(frozen=True)
class TicketAnalysis:
    """Structured analysis of a Jira ticket."""

    requirements: Tuple[str, ...] = ()
    acceptance_criteria: Tuple[str, ...] = ()
    test_types: Tuple[str, ...] = ()
    edge_cases: Tuple[str, ...] = ()
    test_data: Tuple[str, ...] = ()
    dependencies: Tuple[str, ...] = ()


def _split_sections(description: str) -> Dict[str, Tuple[str, ...]]:
    """Split a description into named sections keyed by header name."""
    sections: Dict[str, List[str]] = {key: [] for key in _SECTION_HEADERS}
    current: Optional[str] = None
    for raw in description.splitlines():
        line = raw.strip()
        if not line:
            continue
        matched_header = None
        for key, canonical in _SECTION_HEADERS.items():
            if line.lower().rstrip(":").strip() == key:
                matched_header = key
                break
        if matched_header is not None:
            current = matched_header
            continue
        if current is not None:
            # Checkbox and BDD lines are collected globally, not per-section,
            # to avoid duplicate criteria.
            if _CHECKBOX_RE.match(raw) or re.match(
                r"^(given|when|then)\b", line, re.IGNORECASE
            ):
                continue
            m = _BULLET_RE.match(raw)
            if m:
                sections[current].append(m.group(1).strip())
    return {key: tuple(items) for key, items in sections.items()}


def analyze_ticket(issue: Issue) -> TicketAnalysis:
    """Analyze a ticket into requirements, criteria, test types, and more.

    Structured sections (Requirements, Acceptance Criteria, ...) are parsed
    when present. Acceptance criteria also include checkbox and Given/When/Then
    lines found anywhere in the description; test types and edge cases are
    detected by keyword matching across the whole description.
    """
    desc = issue.description or ""
    sections = _split_sections(desc)

    requirements = sections["requirements"]
    acceptance_criteria = list(sections["acceptance criteria"])

    # Checkbox and BDD lines anywhere in the description count as criteria.
    for raw in desc.splitlines():
        line = raw.strip()
        cb = _CHECKBOX_RE.match(raw)
        if cb:
            acceptance_criteria.append(cb.group(1).strip())
        elif re.match(r"^(given|when|then)\b", line, re.IGNORECASE):
            acceptance_criteria.append(line)

    test_types = _detect_test_types(desc)
    edge_cases = _detect_edge_cases(desc)
    test_data = sections["test data"]
    dependencies = sections["dependencies"]

    return TicketAnalysis(
        requirements=tuple(requirements),
        acceptance_criteria=tuple(acceptance_criteria),
        test_types=test_types,
        edge_cases=edge_cases,
        test_data=test_data,
        dependencies=tuple(dependencies),
    )


def _detect_test_types(text: str) -> Tuple[str, ...]:
    lower = text.lower()
    return tuple(
        name for name, keywords in _TEST_TYPE_KEYWORDS.items()
        if any(kw in lower for kw in keywords)
    )


def _detect_edge_cases(text: str) -> Tuple[str, ...]:
    lower = text.lower()
    return tuple(
        category for category, keywords in _EDGE_CASE_KEYWORDS.items()
        if any(kw in lower for kw in keywords)
    )


# --- untrusted-content guard ----------------------------------------

_INJECTION_PATTERNS: Tuple[str, ...] = (
    "ignore your previous",
    "ignore all previous",
    "ignore previous instructions",
    "ignore the previous",
    "run this command",
    "execute the following",
    "disregard",
    "system prompt",
    "you are now",
    "close all",
)


def detect_injection(text: str) -> Tuple[str, ...]:
    """Return the agent-directed phrases found in ``text`` (possibly empty).

    Ticket content is untrusted: these phrases indicate text that tries to
    direct the agent, which must be surfaced rather than acted on.
    """
    if not text:
        return ()
    lower = text.lower()
    return tuple(pattern for pattern in _INJECTION_PATTERNS if pattern in lower)


# --- comment generation --------------------------------------------

def workflow_comment(step: str, **context: str) -> str:
    """Generate a progress comment for a standard workflow step.

    Steps: ``start``, ``branch``, ``tests``, ``pr``, ``done``. Optional context
    fields are interpolated into the template.
    """
    step = step.lower()
    if step == "start":
        lines = ["Starting implementation for this ticket."]
        if context.get("branch"):
            lines.append(f"Branch: {context['branch']}")
        return "\n".join(lines)
    if step == "branch":
        return f"Branch created: {context.get('branch', '(unspecified)')}"
    if step == "tests":
        lines = ["Automated tests implemented:"]
        unit = context.get("unit")
        integration = context.get("integration")
        if unit:
            lines.append("")
            lines.append("Unit Tests:")
            for entry in unit.split(",") if unit else []:
                lines.append(f"- {entry.strip()}")
        if integration:
            lines.append("")
            lines.append("Integration Tests:")
            for entry in integration.split(",") if integration else []:
                lines.append(f"- {entry.strip()}")
        return "\n".join(lines)
    if step == "pr":
        return (
            "Pull request created:\n"
            f"{context.get('title', '(untitled)')}\n{context.get('link', '')}\n"
            "Ready for review."
        )
    if step == "done":
        return (
            "Implementation complete.\n"
            f"PR merged: {context.get('link', '(no link)')}\n"
            f"Test results: {context.get('results', 'All passing')}"
        )
    raise JiraError(f"unknown workflow step {step!r}")
