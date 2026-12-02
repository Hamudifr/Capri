"""Git workflow patterns core (S377).

Deterministic, stdlib-only model of ECC's git-workflow skill: branching
strategies, commit conventions, merge vs rebase, branch naming, semantic
versioning, and collaborative best practices. The skill ships strategy tables,
the Conventional Commits format, and anti-pattern lists; the adoptable
deterministic core is:

* ``BRANCHING_STRATEGIES`` / ``select_branching_strategy(team_size,
  release_cadence)`` -> deterministic branching-strategy selection;
* ``COMMIT_TYPES`` / ``parse_commit(message)`` / ``validate_commit(message)``
  -> Conventional Commits parsing and validation;
* ``classify_branch(name)`` -> branch-purpose classification
  (feature/fix/hotfix/release/experiment/other);
* ``decide_merge_or_rebase(...)`` -> merge-vs-rebase decision from branch
  properties (pushed, shared, protected);
* ``bump_version(version, change)`` -> semantic-version bump;
* ``ANTI_PATTERNS`` / ``detect_git_anti_pattern(text)`` -> bad-practice
  detection;
* ``GitPlan`` / ``plan_git_operation(...)`` / ``format_report`` -> the
  combined plan report.

No live git repo is needed; selection, parsing, and decisions are
deterministic.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional

__all__ = [
    "BRANCHING_STRATEGIES",
    "COMMIT_TYPES",
    "ANTI_PATTERNS",
    "select_branching_strategy",
    "parse_commit",
    "validate_commit",
    "classify_branch",
    "decide_merge_or_rebase",
    "bump_version",
    "detect_git_anti_pattern",
    "GitPlan",
    "plan_git_operation",
    "format_report",
]

BRANCHING_STRATEGIES: Dict[str, str] = {
    "github_flow": "GitHub Flow: main always deployable, feature branches + PR",
    "trunk_based": "Trunk-Based: short-lived branches, feature flags, high CI/CD",
    "gitflow": "GitFlow: main/develop/release/hotfix for scheduled releases",
}

COMMIT_TYPES: List[str] = [
    "feat", "fix", "docs", "style", "refactor", "test", "chore", "perf", "ci", "revert",
]

# Anti-pattern -> detection signal (substring in text).
ANTI_PATTERNS: Dict[str, str] = {
    "commit_direct_to_main": "commit to main",
    "commit_secrets": ".env",
    "giant_pr": "giant pr",
    "vague_commit": "update",
    "rewrite_public_history": "force push",
    "long_lived_branch": "long-lived",
    "commit_generated": "node_modules",
}

_COMMIT_RE = re.compile(r"^(?P<type>[a-z]+)(?:\((?P<scope>[^)]*)\))?:\s*(?P<subject>.+)$")
_BRANCH_PREFIXES = [
    ("feature", "feature"),
    ("fix", "fix"),
    ("hotfix", "hotfix"),
    ("release", "release"),
    ("experiment", "experiment"),
    ("poc", "experiment"),
]


def select_branching_strategy(team_size: int, release_cadence: str) -> str:
    """Select a branching strategy from team size and release cadence.

    Cadence is normalized to ``continuous``, ``multiple_per_day``, or
    ``scheduled``. Deterministic mapping: GitFlow for large scheduled teams,
    trunk-based for high-velocity, GitHub Flow otherwise.
    """
    cadence = release_cadence.strip().lower()
    if cadence in ("scheduled", "monthly", "quarterly"):
        return "gitflow"
    if cadence in ("multiple_per_day", "multiple/day", "per_day", "daily"):
        return "trunk_based"
    # continuous / unknown
    if team_size >= 10:
        return "gitflow"
    return "github_flow"


@dataclass(frozen=True, slots=True)
class CommitInfo:
    """A parsed Conventional Commit message."""

    type: str
    scope: Optional[str]
    subject: str
    valid: bool


def parse_commit(message: str) -> CommitInfo:
    """Parse a commit message into type/scope/subject and validity."""
    match = _COMMIT_RE.match(message.strip())
    if not match:
        return CommitInfo(type="", scope=None, subject=message.strip(), valid=False)
    ctype = match.group("type")
    valid = ctype in COMMIT_TYPES
    return CommitInfo(
        type=ctype,
        scope=match.group("scope"),
        subject=match.group("subject"),
        valid=valid,
    )


def validate_commit(message: str) -> bool:
    """Return True if the message is a valid Conventional Commit."""
    return parse_commit(message).valid


def classify_branch(name: str) -> str:
    """Classify a branch name into its purpose prefix."""
    lowered = name.lower()
    for prefix, kind in _BRANCH_PREFIXES:
        if lowered.startswith(prefix + "/"):
            return kind
    return "other"


def decide_merge_or_rebase(
    pushed: bool, shared: bool, protected: bool, local_only: bool = False
) -> str:
    """Decide merge vs rebase from branch properties.

    Rebase rewrites history; never rebase pushed/shared/protected branches.
    Returns ``"rebase"`` only for local-only, unpushed, unshared branches;
    otherwise ``"merge"``.
    """
    if local_only and not pushed and not shared and not protected:
        return "rebase"
    return "merge"


def bump_version(version: str, change: str) -> str:
    """Bump a semantic version (``major.minor.patch``) by ``change``."""
    parts = version.strip().lstrip("v").split(".")
    if len(parts) != 3:
        raise ValueError(f"version must be MAJOR.MINOR.PATCH, got {version}")
    major, minor, patch = (int(p) for p in parts)
    change_norm = change.strip().lower()
    if change_norm == "major":
        major += 1
        minor = 0
        patch = 0
    elif change_norm == "minor":
        minor += 1
        patch = 0
    elif change_norm == "patch":
        patch += 1
    else:
        raise ValueError(f"change must be major/minor/patch, got {change}")
    return f"{major}.{minor}.{patch}"


def detect_git_anti_pattern(text: str) -> List[str]:
    """Detect documented git anti-patterns in text."""
    found: List[str] = []
    lowered = text.lower()
    for name, signal in ANTI_PATTERNS.items():
        if signal in lowered:
            found.append(name)
    return found


@dataclass(frozen=True, slots=True)
class GitPlan:
    """A deterministic git workflow plan."""

    strategy: str
    commit_valid: bool
    branch_kind: str
    merge_or_rebase: str
    new_version: str
    anti_patterns: List[str] = field(default_factory=list)


def plan_git_operation(
    *,
    team_size: int,
    release_cadence: str,
    commit_message: str,
    branch_name: str,
    version: str,
    change: str,
    branch_pushed: bool = False,
    branch_shared: bool = False,
    branch_protected: bool = False,
) -> GitPlan:
    """Combine strategy, commit, branch, merge/rebase, and version decisions."""
    return GitPlan(
        strategy=select_branching_strategy(team_size, release_cadence),
        commit_valid=validate_commit(commit_message),
        branch_kind=classify_branch(branch_name),
        merge_or_rebase=decide_merge_or_rebase(
            pushed=branch_pushed, shared=branch_shared, protected=branch_protected
        ),
        new_version=bump_version(version, change),
        anti_patterns=detect_git_anti_pattern(commit_message),
    )


def format_report(plan: GitPlan) -> str:
    """Render the git workflow plan report."""
    lines = ["# Git Workflow Plan", ""]
    lines.append(f"- strategy: {plan.strategy} ({BRANCHING_STRATEGIES[plan.strategy]})")
    lines.append(f"- commit valid: {plan.commit_valid}")
    lines.append(f"- branch kind: {plan.branch_kind}")
    lines.append(f"- merge/rebase: {plan.merge_or_rebase}")
    lines.append(f"- new version: {plan.new_version}")
    if plan.anti_patterns:
        lines.append("- anti-patterns: " + ", ".join(plan.anti_patterns))
    return "\n".join(lines) + "\n"
