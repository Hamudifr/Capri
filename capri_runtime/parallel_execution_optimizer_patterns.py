"""Parallel Execution Optimizer patterns core (S715).

Deterministic, stdlib-only model of ECC's `parallel-execution-optimizer` skill: Speeding up tasks by turning them into a dependency graph of parallel lanes with a lane matrix, batched reads and checks, isolated write surfaces, and verification tables The adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented anti-patterns
  (no_graph, no_lane_matrix, no_batching, shared_writes, no_verification, unbounded_work);
* ``ParallelExecutionOptimizerReview`` / ``review_parallel_execution_optimizer_code(code)`` -> a deterministic review;
  ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
"AREA_GRAPH", "AREA_LANES", "AREA_BATCH", "AREA_ISOLATION", "AREA_VERIFY", "AREA_BOUNDED",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "ParallelExecutionOptimizerReview", "review_parallel_execution_optimizer_code", "format_review",
"parallel_execution_optimizer_patterns_dependency_graph_decision", "parallel_execution_optimizer_patterns_lane_matrix_decision", "parallel_execution_optimizer_patterns_batched_reads_decision", "parallel_execution_optimizer_patterns_write_isolation_decision", "parallel_execution_optimizer_patterns_verification_table_decision", "parallel_execution_optimizer_patterns_bounded_work_decision", "parallel_execution_optimizer_patterns_anti_no_graph_decision", "parallel_execution_optimizer_patterns_anti_no_lane_matrix_decision", "parallel_execution_optimizer_patterns_anti_no_batching_decision", "parallel_execution_optimizer_patterns_anti_shared_writes_decision", "parallel_execution_optimizer_patterns_anti_no_verification_decision", "parallel_execution_optimizer_patterns_anti_unbounded_work_decision", ]

AREA_GRAPH = "dependency_graph"
AREA_LANES = "lane_matrix"
AREA_BATCH = "batched_reads"
AREA_ISOLATION = "write_isolation"
AREA_VERIFY = "verification_table"
AREA_BOUNDED = "bounded_work"

PATTERN_AREAS: Dict[str, str] = {
    AREA_GRAPH: 'Dependency graph: constructing a dependency graph of parallel lanes',
    AREA_LANES: 'Lane matrix: defining parallel lanes and their work assignments',
    AREA_BATCH: 'Batched reads: batching reads and checks across lanes',
    AREA_ISOLATION: 'Write isolation: isolating write surfaces by file, worktree, branch, or service',
    AREA_VERIFY: 'Verification table: final verification across all lanes',
    AREA_BOUNDED: 'Bounded work: bounding homogeneous work with shared preparation',
}

IDIOMS: Dict[str, str] = {
    AREA_GRAPH: 'Construct a dependency graph of parallel lanes',
    AREA_LANES: 'Define a lane matrix with work assignments',
    AREA_BATCH: 'Batch reads and checks across lanes',
    AREA_ISOLATION: 'Isolate write surfaces by file, worktree, branch, or service',
    AREA_VERIFY: 'Verify all lanes with a final verification table',
    AREA_BOUNDED: 'Bound homogeneous work with shared preparation',
}

ANTI_PATTERNS: Dict[str, str] = {
    'no_graph': 'Parallel work without a dependency graph',
    'no_lane_matrix': 'No lane matrix for work assignment',
    'no_batching': 'No batched reads or checks',
    'shared_writes': 'Shared write surfaces causing conflicts',
    'no_verification': 'No final verification across lanes',
    'unbounded_work': 'Unbounded homogeneous work',
}

def _check_no_graph(code: str) -> bool:
    if not re.search(r"parallel\ work\ executed\ without\ a\ dependency\ graph", code, re.IGNORECASE):
        return False
    return not re.search(r"\bparallel\ work\ organized\ through\ a\ dependency\ graph\b", code, re.IGNORECASE)

def _check_no_lane_matrix(code: str) -> bool:
    if not re.search(r"parallel\ lanes\ defined\ without\ a\ lane\ matrix\ or\ work\ assignment", code, re.IGNORECASE):
        return False
    return not re.search(r"\bparallel\ lanes\ defined\ with\ a\ lane\ matrix\ and\ work\ assignment\b", code, re.IGNORECASE)

def _check_no_batching(code: str) -> bool:
    if not re.search(r"reads\ and\ checks\ executed\ without\ batching\ across\ lanes", code, re.IGNORECASE):
        return False
    return not re.search(r"\breads\ and\ checks\ batched\ across\ lanes\b", code, re.IGNORECASE)

def _check_shared_writes(code: str) -> bool:
    if not re.search(r"write\ surfaces\ shared\ across\ lanes\ causing\ conflicts", code, re.IGNORECASE):
        return False
    return not re.search(r"\bwrite\ surfaces\ isolated\ by\ file\ worktree\ branch\ or\ service\b", code, re.IGNORECASE)

def _check_no_verification(code: str) -> bool:
    if not re.search(r"parallel\ lanes\ completed\ without\ a\ final\ verification\ table", code, re.IGNORECASE):
        return False
    return not re.search(r"\bparallel\ lanes\ verified\ with\ a\ final\ verification\ table\b", code, re.IGNORECASE)

def _check_unbounded_work(code: str) -> bool:
    if not re.search(r"homogeneous\ work\ executed\ without\ bounds\ or\ shared\ preparation", code, re.IGNORECASE):
        return False
    return not re.search(r"\bhomogeneous\ work\ bounded\ with\ shared\ preparation\b", code, re.IGNORECASE)


_ANTI_CHECKS = {
    'no_graph': _check_no_graph,
    'no_lane_matrix': _check_no_lane_matrix,
    'no_batching': _check_no_batching,
    'shared_writes': _check_shared_writes,
    'no_verification': _check_no_verification,
    'unbounded_work': _check_unbounded_work
}

_CLASSIFY_SIGNALS = {
    AREA_GRAPH: ['dependency graph', 'parallel lanes', 'dependency graph of lanes'],
    AREA_LANES: ['lane matrix', 'work assignments', 'parallel lanes defined'],
    AREA_BATCH: ['batched reads', 'batched checks', 'batching across lanes'],
    AREA_ISOLATION: ['write isolation', 'write surfaces', 'isolated by file', 'worktree', 'branch', 'service'],
    AREA_VERIFY: ['verification table', 'final verification', 'verify all lanes'],
    AREA_BOUNDED: ['bounded work', 'homogeneous work', 'shared preparation'],
}


def classify_pattern_area(concern: str) -> str:
    """Return the canonical area for a concern string."""
    c = concern.strip().lower()
    for area in (AREA_GRAPH, AREA_LANES, AREA_BATCH, AREA_ISOLATION, AREA_VERIFY, AREA_BOUNDED):
        for sig in _CLASSIFY_SIGNALS[area]:
            if sig in c:
                return area
    return AREA_GRAPH


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_GRAPH])


def detect_anti_pattern(code: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            hits.append(name)
    return sorted(hits)


def parallel_execution_optimizer_patterns_dependency_graph_decision(ok: bool) -> dict:
    """Decide the dependency_graph decision.

    Grounded in the parallel_execution_optimizer_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"dependency_graph": bool, "reason": str}``.
    """
    if ok:
        return {"dependency_graph": True, "reason": "Construct a dependency graph of parallel lanes"}
    return {"dependency_graph": False, "reason": "the dependency_graph idiom is not satisfied"}
def parallel_execution_optimizer_patterns_lane_matrix_decision(ok: bool) -> dict:
    """Decide the lane_matrix decision.

    Grounded in the parallel_execution_optimizer_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"lane_matrix": bool, "reason": str}``.
    """
    if ok:
        return {"lane_matrix": True, "reason": "Define a lane matrix with work assignments"}
    return {"lane_matrix": False, "reason": "the lane_matrix idiom is not satisfied"}
def parallel_execution_optimizer_patterns_batched_reads_decision(ok: bool) -> dict:
    """Decide the batched_reads decision.

    Grounded in the parallel_execution_optimizer_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"batched_reads": bool, "reason": str}``.
    """
    if ok:
        return {"batched_reads": True, "reason": "Batch reads and checks across lanes"}
    return {"batched_reads": False, "reason": "the batched_reads idiom is not satisfied"}
def parallel_execution_optimizer_patterns_write_isolation_decision(ok: bool) -> dict:
    """Decide the write_isolation decision.

    Grounded in the parallel_execution_optimizer_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"write_isolation": bool, "reason": str}``.
    """
    if ok:
        return {"write_isolation": True, "reason": "Isolate write surfaces by file, worktree, branch, or service"}
    return {"write_isolation": False, "reason": "the write_isolation idiom is not satisfied"}
def parallel_execution_optimizer_patterns_verification_table_decision(ok: bool) -> dict:
    """Decide the verification_table decision.

    Grounded in the parallel_execution_optimizer_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"verification_table": bool, "reason": str}``.
    """
    if ok:
        return {"verification_table": True, "reason": "Verify all lanes with a final verification table"}
    return {"verification_table": False, "reason": "the verification_table idiom is not satisfied"}
def parallel_execution_optimizer_patterns_bounded_work_decision(ok: bool) -> dict:
    """Decide the bounded_work decision.

    Grounded in the parallel_execution_optimizer_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"bounded_work": bool, "reason": str}``.
    """
    if ok:
        return {"bounded_work": True, "reason": "Bound homogeneous work with shared preparation"}
    return {"bounded_work": False, "reason": "the bounded_work idiom is not satisfied"}
def parallel_execution_optimizer_patterns_anti_no_graph_decision(clean: bool) -> dict:
    """Decide the parallel_execution_optimizer_patterns anti-no_graph decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Parallel work without a dependency graph"}
    return {"clean": False, "reason": "anti-pattern present: Parallel work without a dependency graph"}
def parallel_execution_optimizer_patterns_anti_no_lane_matrix_decision(clean: bool) -> dict:
    """Decide the parallel_execution_optimizer_patterns anti-no_lane_matrix decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: No lane matrix for work assignment"}
    return {"clean": False, "reason": "anti-pattern present: No lane matrix for work assignment"}
def parallel_execution_optimizer_patterns_anti_no_batching_decision(clean: bool) -> dict:
    """Decide the parallel_execution_optimizer_patterns anti-no_batching decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: No batched reads or checks"}
    return {"clean": False, "reason": "anti-pattern present: No batched reads or checks"}
def parallel_execution_optimizer_patterns_anti_shared_writes_decision(clean: bool) -> dict:
    """Decide the parallel_execution_optimizer_patterns anti-shared_writes decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Shared write surfaces causing conflicts"}
    return {"clean": False, "reason": "anti-pattern present: Shared write surfaces causing conflicts"}
def parallel_execution_optimizer_patterns_anti_no_verification_decision(clean: bool) -> dict:
    """Decide the parallel_execution_optimizer_patterns anti-no_verification decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: No final verification across lanes"}
    return {"clean": False, "reason": "anti-pattern present: No final verification across lanes"}
def parallel_execution_optimizer_patterns_anti_unbounded_work_decision(clean: bool) -> dict:
    """Decide the parallel_execution_optimizer_patterns anti-unbounded_work decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Unbounded homogeneous work"}
    return {"clean": False, "reason": "anti-pattern present: Unbounded homogeneous work"}


@dataclass(frozen=True)
class ParallelExecutionOptimizerReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_parallel_execution_optimizer_code(code: str) -> ParallelExecutionOptimizerReview:
    area = classify_pattern_area(code)
    return ParallelExecutionOptimizerReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: ParallelExecutionOptimizerReview) -> str:
    lines = ["# Parallel Execution Optimizer Review", ""]
    lines.append(f"area: {review.area}")
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    else:
        lines.append("anti-patterns: none")
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
