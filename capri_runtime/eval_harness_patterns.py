"""Eval Harness patterns core (S495).

Deterministic, stdlib-only model of ECC's `eval-harness` skill: the
EDD framework (evidence, discriminating tests, desired behavior)
applied to capability and regression evals, with code/model/rule/
human graders, pass@k/pass^k, and storage under `.claude/evals/`.
Candidate execution is disabled (`gate.isolation_required`). The
adoptable deterministic core is the **classification, idiom
selection, anti-pattern detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> eval area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (uncalibrated grading, missing eval, unsandboxed
  execution, no discriminating power, stale evals, candidate exec,
  mixed graders, weak baseline);
* ``EvalHarnessReview`` / ``review_eval_harness_code(code)`` -> a
  deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_EDD", "AREA_CAPABILITY", "AREA_REGRESSION", "AREA_GRADING",
    "AREA_STATS", "AREA_ISOLATION", "PATTERN_AREAS", "IDIOMS",
    "ANTI_PATTERNS", "classify_pattern_area", "select_idiom",
    "detect_anti_pattern", "EvalHarnessReview", "review_eval_harness_code",
    "format_review",
]

AREA_EDD = "edd_framework"
AREA_CAPABILITY = "capability_eval"
AREA_REGRESSION = "regression_eval"
AREA_GRADING = "grading"
AREA_STATS = "statistics"
AREA_ISOLATION = "isolation_gate"

PATTERN_AREAS: Dict[str, str] = {
    AREA_EDD: "EDD: evidence, discriminating tests, desired behavior",
    AREA_CAPABILITY: "Capability evals for prompts/components",
    AREA_REGRESSION: "Regression evals gating changes",
    AREA_GRADING: "Code, model, rule, or human graders",
    AREA_STATS: "pass@k / pass^k statistical summaries",
    AREA_ISOLATION: "Candidate execution isolated; gate.isolation_required",
}

IDIOMS: Dict[str, str] = {
    AREA_EDD: "Write EDD before executing: evidence, discriminating tests, desired behavior",
    AREA_CAPABILITY: "Define capability evals with canonical prompts and components",
    AREA_REGRESSION: "Run regression evals to gate every change",
    AREA_GRADING: "Pick a grader type per check; keep it deterministic where possible",
    AREA_STATS: "Report pass@k / pass^k; require enough trials for the metric",
    AREA_ISOLATION: "Execute candidates only in isolated mode; refuse unsandboxed runs",
}


def _uncalibrated_grading(code: str) -> bool:
    return bool(re.search(r"(?i)(grad|score|grade)", code)) and bool(
        re.search(r"(?i)(eval|harness)", code)
    ) and not bool(re.search(r"(?i)(calibrat|threshold|ground.?truth)", code))


def _missing_eval(code: str) -> bool:
    return bool(re.search(r"(?i)(capability|regression|eval)", code)) and bool(
        re.search(r"(?i)(change|feature|update)", code)
    ) and not bool(re.search(r"(?i)(eval.?spec|eval.?set|eval.?check|eval.?file)", code))


def _unsandboxed_execution(code: str) -> bool:
    return bool(re.search(r"(?i)(execute|run|candidate)", code)) and bool(
        re.search(r"(?i)(eval|harness|candidate)", code)
    ) and not bool(re.search(r"(?i)(isolat|sandbox|isolation_required|container)", code))


def _no_discriminating_power(code: str) -> bool:
    return bool(re.search(r"(?i)(eval|test|check)", code)) and bool(
        re.search(r"(?i)(discriminating|weak|not.?discrimin)", code)
    ) and not bool(re.search(r"(?i)(fix|strengthen|add.*discrimin)", code))


def _stale_evals(code: str) -> bool:
    return bool(re.search(r"(?i)(eval|harness)", code)) and bool(
        re.search(r"(?i)(stale|old|outdated|unchanged)", code)
    ) and not bool(re.search(r"(?i)(refresh|update|re.?run)", code))


def _candidate_exec(code: str) -> bool:
    return bool(re.search(r"(?i)(execute|run|execution)", code)) and bool(
        re.search(r"(?i)(candidate|candidate.?execution)", code)
    ) and not bool(re.search(r"(?i)(disabled|isolation|sandbox|no.?exec)", code))


def _mixed_graders(code: str) -> bool:
    return bool(re.search(r"(?i)(grader|grading)", code)) and bool(
        re.search(r"(?i)(code.*model|model.*code|mixed|inconsistent)", code)
    ) and not bool(re.search(r"(?i)(deterministic|single.?grader|one grader)", code))


def _weak_baseline(code: str) -> bool:
    return bool(re.search(r"(?i)(baseline|comparison)", code)) and bool(
        re.search(r"(?i)(weak|no.*baseline|unfair)", code)
    ) and not bool(re.search(r"(?i)(fix|strengthen|establish)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "uncalibrated_grading": "Grading without calibration or a threshold",
    "missing_eval": "A capability/regression change without an eval",
    "unsandboxed_execution": "Executing candidates without isolation",
    "no_discriminating_power": "Eval checks with no discriminating power",
    "stale_evals": "Eval set stale and not refreshed",
    "candidate_exec": "Candidate execution enabled instead of disabled",
    "mixed_graders": "Graders mixed inconsistently across checks",
    "weak_baseline": "Weak or missing baseline for comparison",
}
_ANTI_CHECKS = {
    "uncalibrated_grading": _uncalibrated_grading,
    "missing_eval": _missing_eval,
    "unsandboxed_execution": _unsandboxed_execution,
    "no_discriminating_power": _no_discriminating_power,
    "stale_evals": _stale_evals,
    "candidate_exec": _candidate_exec,
    "mixed_graders": _mixed_graders,
    "weak_baseline": _weak_baseline,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_EDD: ("edd framework", "edd", "evidence discriminating desired"),
        AREA_CAPABILITY: ("capability eval", "capability"),
        AREA_REGRESSION: ("regression eval", "regression"),
        AREA_GRADING: ("grading", "grader", "code model rule human"),
        AREA_STATS: ("statistics", "pass@k", "pass^k", "pass rate"),
        AREA_ISOLATION: ("isolation gate", "isolation", "isolation required", "sandbox"),
    }
    for area in (AREA_EDD, AREA_CAPABILITY, AREA_REGRESSION, AREA_GRADING, AREA_STATS, AREA_ISOLATION):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_EDD


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_EDD])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


@dataclass(frozen=True)
class EvalHarnessReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_eval_harness_code(code: str) -> EvalHarnessReview:
    area = classify_pattern_area(code)
    return EvalHarnessReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: EvalHarnessReview) -> str:
    lines = ["# Eval Harness Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
