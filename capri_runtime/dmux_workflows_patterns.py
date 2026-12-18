"""dmux workflows patterns core (S586).

Deterministic, stdlib-only model of ECC's `dmux-workflows` skill:
multi-agent orchestration using dmux, a tmux pane manager for AI
agents — parallel agent workflows across Claude Code, Codex, OpenCode,
and other harnesses, with git worktree integration. The adoptable
deterministic core is the **classification, idiom selection,
anti-pattern detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> workflow area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (dependent parallel, no worktree, blind merge, too many
  panes, unclear boundaries, stale pane);
* ``DmuxWorkflowsReview`` / ``review_dmux_workflows_code(code)``
  -> a deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_PANE_PLAN", "AREA_WORKTREE", "AREA_MERGE", "AREA_BOUNDARIES",
    "AREA_RESOURCES", "AREA_HARNESS",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "DmuxWorkflowsReview", "review_dmux_workflows_code", "format_review",
"dmux_workflows_patterns_pane_planning_decision", "dmux_workflows_patterns_worktree_isolation_decision", "dmux_workflows_patterns_merge_strategy_decision", "dmux_workflows_patterns_task_boundaries_decision", "dmux_workflows_patterns_resource_budget_decision", "dmux_workflows_patterns_harness_selection_decision", "dmux_workflows_patterns_anti_dependent_parallel_decision", "dmux_workflows_patterns_anti_no_worktree_decision", "dmux_workflows_patterns_anti_blind_merge_decision", "dmux_workflows_patterns_anti_too_many_panes_decision", "dmux_workflows_patterns_anti_unclear_boundaries_decision", "dmux_workflows_patterns_anti_stale_pane_decision", ]

AREA_PANE_PLAN = "pane_planning"
AREA_WORKTREE = "worktree_isolation"
AREA_MERGE = "merge_strategy"
AREA_BOUNDARIES = "task_boundaries"
AREA_RESOURCES = "resource_budget"
AREA_HARNESS = "harness_selection"

PATTERN_AREAS: Dict[str, str] = {
    AREA_PANE_PLAN: "Pane planning: split work into independent parallel tracks with clear prompts",
    AREA_WORKTREE: "Worktree isolation: use branch-backed git worktrees for file-conflict-prone work",
    AREA_MERGE: "Merge strategy: review pane output before merging to avoid conflicts",
    AREA_BOUNDARIES: "Task boundaries: each pane works on distinct files or concerns",
    AREA_RESOURCES: "Resource budget: keep total parallel panes under 5-6 for token and cost control",
    AREA_HARNESS: "Harness selection: match the agent harness to the task, including cross-harness panes",
}

IDIOMS: Dict[str, str] = {
    AREA_PANE_PLAN: "Plan independent tasks per pane and merge findings into the implementer's context",
    AREA_WORKTREE: "Isolate conflicting work in git worktrees and merge branches when done",
    AREA_MERGE: "Review each pane's output before merging it back",
    AREA_BOUNDARIES: "Give each pane a distinct file or concern boundary",
    AREA_RESOURCES: "Cap parallel panes at 5-6 and reduce tokens when usage climbs",
    AREA_HARNESS: "Pick the harness per task and mix them deliberately for different strengths",
}


def _dependent_parallel(code: str) -> bool:
    return bool(re.search(r"(?i)(pane|parallel|depend)", code)) and bool(
        re.search(r"(?i)(parallel.*dependent.*task|depend.*parallelized|dependent.*tasks.*split)", code)
    ) and not bool(re.search(r"(?i)(independent.*tasks.*only|dependencies.*checked.*before.*parallel)", code))


def _no_worktree(code: str) -> bool:
    return bool(re.search(r"(?i)(worktree|conflict|overlap)", code)) and bool(
        re.search(r"(?i)(overlapping.*files.*without.*worktree|no.*worktree.*isolation|conflict.*without.*worktree)", code)
    ) and not bool(re.search(r"(?i)(worktree.*used|worktree.*isolation.*applied)", code))


def _blind_merge(code: str) -> bool:
    return bool(re.search(r"(?i)(merge|review|output)", code)) and bool(
        re.search(r"(?i)(merge.*without.*review|blind.*merge|pane.*output.*merged.*unreviewed)", code)
    ) and not bool(re.search(r"(?i)(merge.*reviewed|output.*reviewed.*before.*merge)", code))


def _too_many_panes(code: str) -> bool:
    return bool(re.search(r"(?i)(pane|token|resource)", code)) and bool(
        re.search(r"(?i)(more.*than.*six.*panes|too.*many.*panes|pane.*budget.*exceeded)", code)
    ) and not bool(re.search(r"(?i)(panes.*reduced|under.*five.*panes)", code))


def _unclear_boundaries(code: str) -> bool:
    return bool(re.search(r"(?i)(boundary|file|concern|pane)", code)) and bool(
        re.search(r"(?i)(overlapping.*file.*ownership|unclear.*boundary|boundaries.*not.*distinct)", code)
    ) and not bool(re.search(r"(?i)(boundaries.*distinct|file.*ownership.*clear)", code))


def _stale_pane(code: str) -> bool:
    return bool(re.search(r"(?i)(pane|stale|output|session)", code)) and bool(
        re.search(r"(?i)(act.*on.*stale.*pane|stale.*pane.*output.*used|pane.*output.*outdated)", code)
    ) and not bool(re.search(r"(?i)(pane.*re-read|fresh.*output.*used)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "dependent_parallel": "Parallelizing tasks that depend on each other's output",
    "no_worktree": "Running conflict-prone work without git worktree isolation",
    "blind_merge": "Merging pane output back without reviewing it first",
    "too_many_panes": "Running more than 5-6 parallel panes, exhausting tokens and budget",
    "unclear_boundaries": "Assigning panes overlapping file ownership or unclear boundaries",
    "stale_pane": "Acting on stale pane output instead of re-reading the pane",
}

_ANTI_CHECKS = {
    "dependent_parallel": _dependent_parallel,
    "no_worktree": _no_worktree,
    "blind_merge": _blind_merge,
    "too_many_panes": _too_many_panes,
    "unclear_boundaries": _unclear_boundaries,
    "stale_pane": _stale_pane,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_PANE_PLAN: ("pane", "plan", "split", "parallel", "track"),
        AREA_WORKTREE: ("worktree", "isolation", "conflict", "branch"),
        AREA_MERGE: ("merge", "combine", "integration"),
        AREA_BOUNDARIES: ("boundary", "boundaries", "file", "concern", "ownership"),
        AREA_RESOURCES: ("resource", "token", "budget", "pane count"),
        AREA_HARNESS: ("harness", "codex", "claude", "opencode", "cross-harness"),
    }
    for area in (AREA_PANE_PLAN, AREA_WORKTREE, AREA_MERGE,
                 AREA_BOUNDARIES, AREA_RESOURCES, AREA_HARNESS):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_PANE_PLAN


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_PANE_PLAN])


def detect_anti_pattern(code: str) -> Tuple[str, ...]:
    return tuple(
        name for name, check in _ANTI_CHECKS.items() if check(code)
    )


def dmux_workflows_patterns_pane_planning_decision(ok: bool) -> dict:
    """Decide the pane_planning decision.

    Grounded in the dmux_workflows_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"pane_planning": bool, "reason": str}``.
    """
    if ok:
        return {"pane_planning": True, "reason": "Plan independent tasks per pane and merge findings into the implementer's context"}
    return {"pane_planning": False, "reason": "the pane_planning idiom is not satisfied"}
def dmux_workflows_patterns_worktree_isolation_decision(ok: bool) -> dict:
    """Decide the worktree_isolation decision.

    Grounded in the dmux_workflows_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"worktree_isolation": bool, "reason": str}``.
    """
    if ok:
        return {"worktree_isolation": True, "reason": "Isolate conflicting work in git worktrees and merge branches when done"}
    return {"worktree_isolation": False, "reason": "the worktree_isolation idiom is not satisfied"}
def dmux_workflows_patterns_merge_strategy_decision(ok: bool) -> dict:
    """Decide the merge_strategy decision.

    Grounded in the dmux_workflows_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"merge_strategy": bool, "reason": str}``.
    """
    if ok:
        return {"merge_strategy": True, "reason": "Review each pane's output before merging it back"}
    return {"merge_strategy": False, "reason": "the merge_strategy idiom is not satisfied"}
def dmux_workflows_patterns_task_boundaries_decision(ok: bool) -> dict:
    """Decide the task_boundaries decision.

    Grounded in the dmux_workflows_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"task_boundaries": bool, "reason": str}``.
    """
    if ok:
        return {"task_boundaries": True, "reason": "Give each pane a distinct file or concern boundary"}
    return {"task_boundaries": False, "reason": "the task_boundaries idiom is not satisfied"}
def dmux_workflows_patterns_resource_budget_decision(ok: bool) -> dict:
    """Decide the resource_budget decision.

    Grounded in the dmux_workflows_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"resource_budget": bool, "reason": str}``.
    """
    if ok:
        return {"resource_budget": True, "reason": "Cap parallel panes at 5-6 and reduce tokens when usage climbs"}
    return {"resource_budget": False, "reason": "the resource_budget idiom is not satisfied"}
def dmux_workflows_patterns_harness_selection_decision(ok: bool) -> dict:
    """Decide the harness_selection decision.

    Grounded in the dmux_workflows_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"harness_selection": bool, "reason": str}``.
    """
    if ok:
        return {"harness_selection": True, "reason": "Pick the harness per task and mix them deliberately for different strengths"}
    return {"harness_selection": False, "reason": "the harness_selection idiom is not satisfied"}
def dmux_workflows_patterns_anti_dependent_parallel_decision(clean: bool) -> dict:
    """Decide the dmux_workflows_patterns anti-dependent_parallel decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Parallelizing tasks that depend on each other's output"}
    return {"clean": False, "reason": "anti-pattern present: Parallelizing tasks that depend on each other's output"}
def dmux_workflows_patterns_anti_no_worktree_decision(clean: bool) -> dict:
    """Decide the dmux_workflows_patterns anti-no_worktree decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Running conflict-prone work without git worktree isolation"}
    return {"clean": False, "reason": "anti-pattern present: Running conflict-prone work without git worktree isolation"}
def dmux_workflows_patterns_anti_blind_merge_decision(clean: bool) -> dict:
    """Decide the dmux_workflows_patterns anti-blind_merge decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Merging pane output back without reviewing it first"}
    return {"clean": False, "reason": "anti-pattern present: Merging pane output back without reviewing it first"}
def dmux_workflows_patterns_anti_too_many_panes_decision(clean: bool) -> dict:
    """Decide the dmux_workflows_patterns anti-too_many_panes decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Running more than 5-6 parallel panes, exhausting tokens and budget"}
    return {"clean": False, "reason": "anti-pattern present: Running more than 5-6 parallel panes, exhausting tokens and budget"}
def dmux_workflows_patterns_anti_unclear_boundaries_decision(clean: bool) -> dict:
    """Decide the dmux_workflows_patterns anti-unclear_boundaries decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Assigning panes overlapping file ownership or unclear boundaries"}
    return {"clean": False, "reason": "anti-pattern present: Assigning panes overlapping file ownership or unclear boundaries"}
def dmux_workflows_patterns_anti_stale_pane_decision(clean: bool) -> dict:
    """Decide the dmux_workflows_patterns anti-stale_pane decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Acting on stale pane output instead of re-reading the pane"}
    return {"clean": False, "reason": "anti-pattern present: Acting on stale pane output instead of re-reading the pane"}


@dataclass(frozen=True)
class DmuxWorkflowsReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_dmux_workflows_code(code: str) -> DmuxWorkflowsReview:
    area = classify_pattern_area(code)
    return DmuxWorkflowsReview(
        area=area,
        anti_patterns=detect_anti_pattern(code),
        idiom=select_idiom(area),
    )


def format_review(review: DmuxWorkflowsReview) -> str:
    lines = [
        "# dmux Workflows Review",
        "",
        f"- area: {review.area}",
        f"- idiom: {review.idiom}",
        f"- anti-patterns: {', '.join(review.anti_patterns) if review.anti_patterns else 'none'}",
    ]
    return "\n".join(lines)
