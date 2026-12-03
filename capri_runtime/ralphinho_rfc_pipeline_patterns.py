"""Ralphinho RFC Pipeline patterns core (S517).

Deterministic, stdlib-only model of ECC's `ralphinho-rfc-pipeline`
skill: splitting an RFC into a multi-agent execution DAG —
decomposing into work units with dependencies and acceptance tests,
running research, plan, implement, test, and review per unit, then
merging through a queue with re-based branches and final system
verification. The adoptable deterministic core is the
**classification, idiom selection, anti-pattern detection, and
review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> pipeline area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (merged with unresolved deps, stale branch base,
  skipped integration tests, no acceptance tests per unit, no rollback
  plan, stalled unit never recovered, no final verification),
* ``RalphinhoRfcPipelineReview`` / ``review_ralphinho_rfc_pipeline_code(code)``
  -> a deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_DECOMPOSITION", "AREA_UNITS", "AREA_QUALITY", "AREA_MERGE_QUEUE", "AREA_REBASE",
    "AREA_RECOVERY", "AREA_VERIFICATION", "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "RalphinhoRfcPipelineReview", "review_ralphinho_rfc_pipeline_code", "format_review",
]

AREA_DECOMPOSITION = "dag_decomposition"
AREA_UNITS = "unit_specs"
AREA_QUALITY = "quality_pipeline"
AREA_MERGE_QUEUE = "merge_queue"
AREA_REBASE = "rebase_branches"
AREA_RECOVERY = "stall_recovery"
AREA_VERIFICATION = "final_verification"

PATTERN_AREAS: Dict[str, str] = {
    AREA_DECOMPOSITION: "DAG decomposition: RFC split into work units with dependencies",
    AREA_UNITS: "Unit specs: id, depends_on, scope, acceptance tests, risk, rollback",
    AREA_QUALITY: "Quality pipeline: research, plan, implement, tests, review per unit",
    AREA_MERGE_QUEUE: "Merge queue: only dependency-satisfied units merge",
    AREA_REBASE: "Rebase: unit branches re-based on latest integration branch",
    AREA_RECOVERY: "Stall recovery: evict, snapshot, narrow scope, retry",
    AREA_VERIFICATION: "Final verification: integration tests re-run after merges",
}

IDIOMS: Dict[str, str] = {
    AREA_DECOMPOSITION: "Decompose the RFC into a dependency-ordered unit DAG",
    AREA_UNITS: "Give each unit an id, depends_on, scope, and acceptance tests",
    AREA_QUALITY: "Run research -> plan -> implement -> tests -> review per unit",
    AREA_MERGE_QUEUE: "Merge only units with resolved dependency failures",
    AREA_REBASE: "Always rebase unit branches on the latest integration branch",
    AREA_RECOVERY: "On stall: evict, snapshot findings, narrow scope, retry",
    AREA_VERIFICATION: "Re-run integration tests after each queued merge",
}


def _merged_bad_deps(code: str) -> bool:
    return bool(re.search(r"(?i)(merge|queue)", code)) and bool(
        re.search(r"(?i)(unresolved|dep.*fail|merge.*with.*fail)", code)
    ) and not bool(re.search(r"(?i)(dep.*resolved|dependencies.*satisfied|dep.*ok|\bresolved\b.*deps)", code))


def _stale_branch(code: str) -> bool:
    return bool(re.search(r"(?i)(branch|rebase)", code)) and bool(
        re.search(r"(?i)(stale.*base|not.*rebased|old.*base)", code)
    ) and not bool(re.search(r"(?i)(rebased.*on|rebase.*latest|latest.*branch|rebased.*current)", code))


def _skipped_integration(code: str) -> bool:
    return bool(re.search(r"(?i)(integration.*test|test)", code)) and bool(
        re.search(r"(?i)(skip.*integration|no.*integration.*test|omit.*integration)", code)
    ) and not bool(re.search(r"(?i)(re-?run.*integration.*after|integration.*re-?run|integration.*pass)", code))


def _no_acceptance(code: str) -> bool:
    return bool(re.search(r"(?i)(unit|acceptance)", code)) and bool(
        re.search(r"(?i)(no.*acceptance|missing.*acceptance|unit.*without.*test)", code)
    ) and not bool(re.search(r"(?i)(acceptance.*test.*present|acceptance.*written|acceptance.*defined)", code))


def _no_rollback(code: str) -> bool:
    return bool(re.search(r"(?i)(unit|rollback)", code)) and bool(
        re.search(r"(?i)(no.*rollback|missing.*rollback|rollback.*missing)", code)
    ) and not bool(re.search(r"(?i)(rollback.*planned|rollback.*defined|rollback.*ready)", code))


def _stall_ignored(code: str) -> bool:
    return bool(re.search(r"(?i)(stall|unit)", code)) and bool(
        re.search(r"(?i)(stall.*ignore|never.*recover|no.*recovery|stall.*never)", code)
    ) and not bool(re.search(r"(?i)(evict.*stall|snapshot.*findings|narrow.*scope.*retry|recovered.*properly)", code))


def _no_final_verify(code: str) -> bool:
    return bool(re.search(r"(?i)(final|system|verif)", code)) and bool(
        re.search(r"(?i)(no.*final.*verif|skip.*final|missing.*final)", code)
    ) and not bool(re.search(r"(?i)(final.*verif.*run|final.*verif.*done|system.*verif.*pass)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "merged_bad_deps": "Unit merged with unresolved dependency failures",
    "stale_branch": "Unit branch merged without rebase on the integration branch",
    "skipped_integration": "Integration tests skipped after queued merges",
    "no_acceptance": "Work unit without acceptance tests",
    "no_rollback": "Unit spec without a rollback plan",
    "stall_ignored": "Stalled unit never evicted or recovered",
    "no_final_verify": "No final system verification after the queue drains",
}
_ANTI_CHECKS = {
    "merged_bad_deps": _merged_bad_deps,
    "stale_branch": _stale_branch,
    "skipped_integration": _skipped_integration,
    "no_acceptance": _no_acceptance,
    "no_rollback": _no_rollback,
    "stall_ignored": _stall_ignored,
    "no_final_verify": _no_final_verify,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_DECOMPOSITION: ("dag decomposition", "decompose", "work units"),
        AREA_UNITS: ("unit spec", "unit specs", "depends_on", "acceptance tests"),
        AREA_QUALITY: ("quality pipeline", "per unit", "research plan implement"),
        AREA_MERGE_QUEUE: ("merge queue", "merge queue", "queue"),
        AREA_REBASE: ("rebase", "re-based", "rebase branches"),
        AREA_RECOVERY: ("stall recovery", "recovery", "stall"),
        AREA_VERIFICATION: ("final verification", "final system", "system verification"),
    }
    for area in (AREA_DECOMPOSITION, AREA_UNITS, AREA_QUALITY, AREA_MERGE_QUEUE, AREA_REBASE, AREA_RECOVERY, AREA_VERIFICATION):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_DECOMPOSITION


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_DECOMPOSITION])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


@dataclass(frozen=True)
class RalphinhoRfcPipelineReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_ralphinho_rfc_pipeline_code(code: str) -> RalphinhoRfcPipelineReview:
    area = classify_pattern_area(code)
    return RalphinhoRfcPipelineReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: RalphinhoRfcPipelineReview) -> str:
    lines = ["# Ralphinho RFC Pipeline Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
