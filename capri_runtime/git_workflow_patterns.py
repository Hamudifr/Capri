"""Git Workflow patterns core (S685).

Deterministic, stdlib-only model of ECC's `git-workflow` skill: Git workflow patterns for branching strategies, commit conventions, history cleanup, merge vs rebase, conflict resolution, and collaborative flow The adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented anti-patterns
  (direct_main, secrets_in_repo, merge_conflict_commit, force_push_shared, no_pr_review, rebase_public);
* ``GitWorkflowReview`` / ``review_git_workflow_code(code)`` -> a deterministic review;
  ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
"AREA_BRANCH", "AREA_COMMITS", "AREA_HISTORY", "AREA_MERGE", "AREA_CONFLICTS", "AREA_COLLAB",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "GitWorkflowReview", "review_git_workflow_code", "format_review",
]

AREA_BRANCH = "branching_strategy"
AREA_COMMITS = "commit_conventions"
AREA_HISTORY = "history_cleanup"
AREA_MERGE = "merge_vs_rebase"
AREA_CONFLICTS = "conflict_resolution"
AREA_COLLAB = "collaborative_flow"

PATTERN_AREAS: Dict[str, str] = {
    AREA_BRANCH: 'Branching strategy: feature branches, trunk-based, and git flow models',
    AREA_COMMITS: 'Commit conventions: conventional commits, message style, and commit hygiene',
    AREA_HISTORY: 'History cleanup: rebase, squash, and tidy local commits before merge',
    AREA_MERGE: 'Merge vs rebase: choose the right integration strategy per context',
    AREA_CONFLICTS: 'Conflict resolution: resolve locally, test, and document resolution',
    AREA_COLLAB: 'Collaborative flow: pull requests, reviews, and team coordination',
}

IDIOMS: Dict[str, str] = {
    AREA_BRANCH: 'Use feature branches with pull requests',
    AREA_COMMITS: 'Write conventional commit messages',
    AREA_HISTORY: 'Tidy local commits with rebase and squash before merging',
    AREA_MERGE: 'Choose merge or rebase based on context',
    AREA_CONFLICTS: 'Resolve conflicts locally and test before merging',
    AREA_COLLAB: 'Use pull requests with code review for collaboration',
}

ANTI_PATTERNS: Dict[str, str] = {
    'direct_main': 'Commit directly to main',
    'secrets_in_repo': 'Commit secrets to the repository',
    'merge_conflict_commit': 'Commit merge conflict markers',
    'force_push_shared': 'Force push to shared branches',
    'no_pr_review': 'Merge without pull request review',
    'rebase_public': 'Rebase already-pushed shared branches',
}

def _check_direct_main(code: str) -> bool:
    if not re.search(r"commits\ made\ directly\ to\ the\ main\ branch", code, re.IGNORECASE):
        return False
    return not re.search(r"\bchanges\ made\ on\ feature\ branches\ with\ pull\ requests\b", code, re.IGNORECASE)

def _check_secrets_in_repo(code: str) -> bool:
    if not re.search(r"secrets\ committed\ to\ the\ repository\ without\ protection", code, re.IGNORECASE):
        return False
    return not re.search(r"\bsecrets\ kept\ in\ environment\ variables\ and\ gitignore\b", code, re.IGNORECASE)

def _check_merge_conflict_commit(code: str) -> bool:
    if not re.search(r"merge\ conflict\ markers\ committed\ to\ the\ repository", code, re.IGNORECASE):
        return False
    return not re.search(r"\bconflicts\ resolved\ locally\ before\ committing\b", code, re.IGNORECASE)

def _check_force_push_shared(code: str) -> bool:
    if not re.search(r"force\ push\ used\ on\ shared\ branches", code, re.IGNORECASE):
        return False
    return not re.search(r"\bhistory\ rewritten\ only\ on\ local\ branches\ before\ merge\b", code, re.IGNORECASE)

def _check_no_pr_review(code: str) -> bool:
    if not re.search(r"changes\ merged\ without\ pull\ request\ review", code, re.IGNORECASE):
        return False
    return not re.search(r"\bchanges\ merged\ through\ reviewed\ pull\ requests\b", code, re.IGNORECASE)

def _check_rebase_public(code: str) -> bool:
    if not re.search(r"already-pushed\ shared\ branches\ rebased\ with\ history\ rewrite", code, re.IGNORECASE):
        return False
    return not re.search(r"\bshared\ history\ preserved\ through\ merge\ commits\b", code, re.IGNORECASE)


_ANTI_CHECKS = {
    'direct_main': _check_direct_main,
    'secrets_in_repo': _check_secrets_in_repo,
    'merge_conflict_commit': _check_merge_conflict_commit,
    'force_push_shared': _check_force_push_shared,
    'no_pr_review': _check_no_pr_review,
    'rebase_public': _check_rebase_public
}

_CLASSIFY_SIGNALS = {
    AREA_BRANCH: ['branching strategy', 'feature branches', 'trunk-based', 'git flow'],
    AREA_COMMITS: ['commit conventions', 'conventional commits', 'message style', 'commit hygiene'],
    AREA_HISTORY: ['history cleanup', 'tidy local commits', 'rebase and squash'],
    AREA_MERGE: ['merge vs rebase', 'integration strategy', 'merge strategy'],
    AREA_CONFLICTS: ['conflict resolution', 'resolve locally', 'conflict resolution'],
    AREA_COLLAB: ['collaborative flow', 'pull requests', 'code review', 'team coordination'],
}


def classify_pattern_area(concern: str) -> str:
    """Return the canonical area for a concern string."""
    c = concern.strip().lower()
    for area in (AREA_BRANCH, AREA_COMMITS, AREA_HISTORY, AREA_MERGE, AREA_CONFLICTS, AREA_COLLAB):
        for sig in _CLASSIFY_SIGNALS[area]:
            if sig in c:
                return area
    return AREA_BRANCH


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_BRANCH])


def detect_anti_pattern(code: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            hits.append(name)
    return sorted(hits)


@dataclass(frozen=True)
class GitWorkflowReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_git_workflow_code(code: str) -> GitWorkflowReview:
    area = classify_pattern_area(code)
    return GitWorkflowReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: GitWorkflowReview) -> str:
    lines = ["# Git Workflow Review", ""]
    lines.append(f"area: {review.area}")
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    else:
        lines.append("anti-patterns: none")
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
