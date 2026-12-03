"""MLE Workflow patterns core (S518).

Deterministic, stdlib-only model of ECC's `mle-workflow` skill: the
production machine-learning engineering workflow — data contracts,
reproducible training, model evaluation, deployment, monitoring, and
rollback. Reuses the SWE surface with stricter failure modes; scope
calibration keeps only the lanes that fit the system. The adoptable
deterministic core is the **classification, idiom selection,
anti-pattern detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> MLE area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (notebook-only ML, missing data contract, no rollback
  path, no monitoring, leakage unchecked, baseline skipped,
  heavyweight MLOps overkill, unexplicit assumptions),
* ``MleWorkflowReview`` / ``review_mle_workflow_code(code)`` -> a
  deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_CONTRACT", "AREA_TRAINING", "AREA_EVAL", "AREA_DEPLOY", "AREA_MONITOR",
    "AREA_ROLLBACK", "AREA_SCOPE", "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "MleWorkflowReview", "review_mle_workflow_code", "format_review",
]

AREA_CONTRACT = "data_contract"
AREA_TRAINING = "reproducible_training"
AREA_EVAL = "model_evaluation"
AREA_DEPLOY = "deployment"
AREA_MONITOR = "monitoring"
AREA_ROLLBACK = "rollback"
AREA_SCOPE = "scope_calibration"

PATTERN_AREAS: Dict[str, str] = {
    AREA_CONTRACT: "Data contract: entity grain, label timing, splits, snapshots",
    AREA_TRAINING: "Reproducible training: artifacts, determinism, serving parity",
    AREA_EVAL: "Model evaluation: offline/online evals, quality gates, promotion",
    AREA_DEPLOY: "Deployment: artifact promotion, canary, shadow traffic",
    AREA_MONITOR: "Monitoring: drift, latency, cost, delayed-label dashboards",
    AREA_ROLLBACK: "Rollback: explicit rollback paths and drills",
    AREA_SCOPE: "Scope calibration: only the lanes that fit the system",
}

IDIOMS: Dict[str, str] = {
    AREA_CONTRACT: "Define the data contract before training; pin snapshots",
    AREA_TRAINING: "Make training reproducible; keep serving parity",
    AREA_EVAL: "Turn offline metrics and slice checks into repeatable gates",
    AREA_DEPLOY: "Promote artifacts with canary rollouts, not big-bang deploys",
    AREA_MONITOR: "Monitor model-version, slice, drift, latency, and cost",
    AREA_ROLLBACK: "Design rollback paths and drill them",
    AREA_SCOPE: "Keep assumptions explicit; use only the lanes that fit",
}


def _notebook_only(code: str) -> bool:
    return bool(re.search(r"(?i)(model|ml|training)", code)) and bool(
        re.search(r"(?i)(notebook.?only|one.?off.*notebook|no.*pipeline)", code)
    ) and not bool(re.search(r"(?i)(pipeline|production|reusable)", code))


def _missing_contract(code: str) -> bool:
    return bool(re.search(r"(?i)(data|contract|label)", code)) and bool(
        re.search(r"(?i)(no.*contract|missing.*contract|without.*contract)", code)
    ) and not bool(re.search(r"(?i)(data.*contract.*defined|contract.*defined|contract.*set|\bwith\s+contract)", code))


def _no_rollback(code: str) -> bool:
    return bool(re.search(r"(?i)(deploy|rollout|promot|rollback)", code)) and bool(
        re.search(r"(?i)(no.*rollback|missing.*rollback|rollback.*skip)", code)
    ) and not bool(re.search(r"(?i)(rollback.*planned|rollback.*designed|rollback.*ready|rollback.*drilled)", code))


def _no_monitoring(code: str) -> bool:
    return bool(re.search(r"(?i)(deploy|model|monitor)", code)) and bool(
        re.search(r"(?i)(no.*monitor|skip.*monitor|monitoring.*skip)", code)
    ) and not bool(re.search(r"(?i)(monitor.*set|monitoring.*added|monitor.*built|dashboard.*built)", code))


def _leakage_unchecked(code: str) -> bool:
    return bool(re.search(r"(?i)(leakage|label|feature)", code)) and bool(
        re.search(r"(?i)(leakage.*unchecked|no.*leakage.*check|skip.*leakage)", code)
    ) and not bool(re.search(r"(?i)(leakage.*check.*run|leakage.*guard.*set|leakage.*checked.*properly)", code))


def _baseline_skipped(code: str) -> bool:
    return bool(re.search(r"(?i)(model|baseline)", code)) and bool(
        re.search(r"(?i)(skip.*baseline|no.*baseline|baseline.*skip)", code)
    ) and not bool(re.search(r"(?i)(baseline.*built|baseline.*run|baseline.*done|baseline.*scored)", code))


def _heavy_mlops(code: str) -> bool:
    return bool(re.search(r"(?i)(mlops|feature.?store|pipeline)", code)) and bool(
        re.search(r"(?i)(heavy|over.?engineer|overkill|too.*much)", code)
    ) and not bool(re.search(r"(?i)(light|minimal|contract.*baseline)", code))


def _unexplicit_assumptions(code: str) -> bool:
    return bool(re.search(r"(?i)(assumption|label|slice|delay)", code)) and bool(
        re.search(r"(?i)(implicit|unstated|unexplicit|hidden.*assumption)", code)
    ) and not bool(re.search(r"(?i)(explicit|make.*explicit)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "notebook_only": "ML delivered as one-off notebooks with no pipeline",
    "missing_contract": "Training without a data contract",
    "no_rollback": "Deployment with no rollback path",
    "no_monitoring": "No monitoring after deployment",
    "leakage_unchecked": "Label leakage never checked",
    "baseline_skipped": "No baseline model before adding complexity",
    "heavy_mlops": "Heavyweight MLOps machinery when a contract would do",
    "unexplicit_assumptions": "Hidden assumptions about labels, slices, or delays",
}
_ANTI_CHECKS = {
    "notebook_only": _notebook_only,
    "missing_contract": _missing_contract,
    "no_rollback": _no_rollback,
    "no_monitoring": _no_monitoring,
    "leakage_unchecked": _leakage_unchecked,
    "baseline_skipped": _baseline_skipped,
    "heavy_mlops": _heavy_mlops,
    "unexplicit_assumptions": _unexplicit_assumptions,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_CONTRACT: ("data contract", "contract", "label timing", "splits"),
        AREA_TRAINING: ("reproducible training", "training", "serving parity"),
        AREA_EVAL: ("model evaluation", "eval", "promotion gate", "quality gates"),
        AREA_DEPLOY: ("deployment", "deploy", "canary", "promotion"),
        AREA_MONITOR: ("monitoring", "drift", "dashboard", "latency budget"),
        AREA_ROLLBACK: ("rollback", "rollback path", "rollback drill"),
        AREA_SCOPE: ("scope calibration", "scope", "assumptions"),
    }
    for area in (AREA_CONTRACT, AREA_TRAINING, AREA_EVAL, AREA_DEPLOY, AREA_MONITOR, AREA_ROLLBACK, AREA_SCOPE):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_CONTRACT


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_CONTRACT])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


@dataclass(frozen=True)
class MleWorkflowReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_mle_workflow_code(code: str) -> MleWorkflowReview:
    area = classify_pattern_area(code)
    return MleWorkflowReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: MleWorkflowReview) -> str:
    lines = ["# MLE Workflow Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
