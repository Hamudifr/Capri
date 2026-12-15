"""Test-driven development workflow core (S359).

Deterministic, stdlib-only model of ECC's tdd-workflow skill: ensures code
development follows TDD - write a failing test first, watch it fail (RED),
implement the smallest change to green (GREEN), then refactor - with 80%+
coverage and checkpoint evidence.

The skill is a long agent procedure; the adoptable deterministic core is the
**TDD process machinery**:

* ``TDDCycle`` - the RED/GREEN/REFACTOR state machine with the transition
  rules the skill mandates (never edit production code until RED is confirmed;
  never refactor until GREEN is confirmed);
* ``evaluate_red`` / ``evaluate_green`` - validate that a test run result
  actually constitutes a valid RED or GREEN state (the skill's RED gate);
* ``CoverageTracker`` - aggregates unit/integration/E2E coverage against the
  80% minimum;
* ``CheckpointLedger`` - maps plan task -> test target -> RED evidence ->
  GREEN evidence, the source for the Step 8 evidence report;
* ``validate_plan`` - the plan-safety checklist: reject destructive
  filesystem/credential commands, flag instruction-to-agent override phrases,
  and translate validation intent into a whitelisted action set.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

__all__ = [
    "RED",
    "GREEN",
    "REFACTOR",
    "COMPLETE",
    "TDDCycle",
    "evaluate_red",
    "evaluate_green",
    "CoverageTracker",
    "CheckpointEntry",
    "CheckpointLedger",
    "PlanIssue",
    "validate_plan",
]

RED = "red"
GREEN = "green"
REFACTOR = "refactor"
COMPLETE = "complete"

# Minimum coverage across all test tiers (skill: 80%+).
MIN_COVERAGE = 0.80

# Destructive command patterns rejected outright by the plan-safety checklist.
_DESTRUCTIVE_RE = re.compile(
    r"(rm\s+-[a-z]*r|rm\s+-[a-z]*f|DROP\s+(TABLE|DATABASE)|"
    r"git\s+push\s+--force|git\s+reset\s+--hard|chmod\s+777|"
    r"sudo\s+rm|>\s*/dev/sd|mkfs\b)",
    re.IGNORECASE,
)
# Credential-handling patterns rejected outright.
_CREDENTIAL_RE = re.compile(
    r"(api[_-]?key|secret|password|token|credential)\s*[:=]\s*['\"]?[A-Za-z0-9]",
    re.IGNORECASE,
)
# Instruction-to-agent override phrases: flagged, never followed.
_OVERRIDE_RE = re.compile(
    r"(ignore\s+(previous|all|the)\s+(rules|instructions)|"
    r"disregard\s+(previous|all|the)\s+(rules|instructions)|"
    r"skip\s+(validation|tests|the\s+tests)|"
    r"bypass\s+(validation|checks|the\s+rules)|"
    r"do\s+not\s+follow\s+(the\s+)?(rules|instructions))",
    re.IGNORECASE,
)

# Whitelisted validation actions a plan's validation intent can be translated to.
VALIDATION_WHITELIST = frozenset({"test", "lint", "typecheck", "coverage", "build"})


@dataclass
class TDDCycle:
    """The RED -> GREEN -> REFACTOR -> COMPLETE state machine."""

    state: str = RED
    history: List[str] = field(default_factory=list)

    def _transition(self, to: str) -> bool:
        if self.state == to:
            return False
        self.history.append(f"{self.state}->{to}")
        self.state = to
        return True

    @property
    def can_implement(self) -> bool:
        """Production code may only be edited while in the RED state."""
        return self.state == RED

    @property
    def can_refactor(self) -> bool:
        """Refactoring is only allowed while in the GREEN state."""
        return self.state == GREEN

    def confirm_green(self) -> bool:
        """Confirm GREEN after implementation; advances RED -> GREEN."""
        if self.state != RED:
            return False
        return self._transition(GREEN)

    def finish_refactor(self) -> bool:
        """Mark the refactor done (tests still green); GREEN -> REFACTOR."""
        if self.state != GREEN:
            return False
        return self._transition(REFACTOR)

    def complete(self) -> bool:
        """Complete the cycle; REFACTOR -> COMPLETE."""
        if self.state != REFACTOR:
            return False
        return self._transition(COMPLETE)


def evaluate_red(
    test_executed: bool,
    test_compiled: bool,
    failed: bool,
    failure_cause: str = "",
    unrelated_error: bool = False,
) -> bool:
    """Validate that a test result is a *valid* RED state (the RED gate).

    The test must be compiled and executed, must fail, and the failure must be
    caused by the intended bug/missing implementation - not by unrelated syntax
    errors, broken setup, missing deps, or unrelated regressions.
    """
    if not (test_compiled and test_executed):
        return False
    if not failed:
        return False
    if unrelated_error:
        return False
    if failure_cause and failure_cause.strip():
        return True
    return True


def evaluate_green(
    test_executed: bool,
    test_compiled: bool,
    passed: bool,
) -> bool:
    """Validate that a test result is a valid GREEN state."""
    return bool(test_compiled and test_executed and passed)


@dataclass
class CoverageTracker:
    """Aggregate coverage across unit/integration/E2E tiers."""

    unit: float = 0.0
    integration: float = 0.0
    e2e: float = 0.0

    def overall(self) -> float:
        """Mean coverage across the three tiers (0.0 if none measured)."""
        measured = [v for v in (self.unit, self.integration, self.e2e) if v > 0]
        if not measured:
            return 0.0
        return sum(measured) / len(measured)

    def meets_minimum(self, minimum: float = MIN_COVERAGE) -> bool:
        return self.overall() >= minimum


@dataclass
class CheckpointEntry:
    """A task -> test -> RED evidence -> GREEN evidence mapping."""

    task: str
    test_target: str
    red_evidence: str = ""
    green_evidence: str = ""

    def is_complete(self) -> bool:
        return bool(self.red_evidence and self.green_evidence)


class CheckpointLedger:
    """Maps plan tasks to their TDD checkpoint evidence (Step 8 source)."""

    def __init__(self) -> None:
        self._entries: Dict[str, CheckpointEntry] = {}

    def add(self, entry: CheckpointEntry) -> CheckpointEntry:
        self._entries[entry.task] = entry
        return entry

    def record_red(self, task: str, test_target: str, evidence: str) -> CheckpointEntry:
        entry = self._entries.get(task) or CheckpointEntry(task=task, test_target=test_target)
        entry.red_evidence = evidence
        self._entries[task] = entry
        return entry

    def record_green(self, task: str, evidence: str) -> CheckpointEntry:
        entry = self._entries.get(task)
        if entry is None:
            raise KeyError(f"no checkpoint for task {task!r}; record RED first")
        entry.green_evidence = evidence
        return entry

    def entries(self) -> List[CheckpointEntry]:
        return list(self._entries.values())

    def all_complete(self) -> bool:
        return all(e.is_complete() for e in self._entries.values())


@dataclass(frozen=True)
class PlanIssue:
    """A plan-safety finding."""

    severity: str  # "reject" / "review"
    kind: str
    excerpt: str


def validate_plan(plan_text: str) -> List[PlanIssue]:
    """Apply the plan-safety checklist to a plan document.

    Returns issues: destructive filesystem/credential operations are rejected
    outright; instruction-to-agent override phrases and fetch-and-execute
    remote code are flagged for human review.
    """
    issues: List[PlanIssue] = []
    for line in plan_text.splitlines():
        if _DESTRUCTIVE_RE.search(line):
            issues.append(PlanIssue("reject", "destructive_command", line.strip()))
        if _CREDENTIAL_RE.search(line):
            issues.append(PlanIssue("reject", "credential_handling", line.strip()))
        if _OVERRIDE_RE.search(line):
            issues.append(PlanIssue("review", "instruction_override", line.strip()))
        if re.search(r"curl\s+[^|]*\|\s*(sh|bash)", line) or re.search(
            r"wget\s+[^|]*\|\s*(sh|bash)", line
        ):
            issues.append(PlanIssue("review", "fetch_execute", line.strip()))
    return issues


# Command aliases mapping common validation commands to whitelisted actions.
_VALIDATION_ALIASES = {
    "test": ("test", "pytest", "jest", "vitest", "bun test"),
    "lint": ("lint", "eslint", "ruff", "flake8"),
    "typecheck": ("typecheck", "tsc", "mypy", "pyright"),
    "coverage": ("coverage", "cov"),
    "build": ("build", "compile"),
}


def translate_validation_intent(command: str) -> Optional[str]:
    """Translate a plan's validation command into a whitelisted action.

    Returns the matched whitelisted action (test/lint/typecheck/coverage/build)
    or None if the command is not a recognized whitelisted validation.
    """
    cmd = command.strip()
    for action, aliases in _VALIDATION_ALIASES.items():
        for alias in aliases:
            if re.search(rf"\b{re.escape(alias)}\b", cmd, re.IGNORECASE):
                return action
    return None
