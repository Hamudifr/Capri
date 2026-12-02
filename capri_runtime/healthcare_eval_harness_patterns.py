"""Healthcare eval harness patterns core (S462).

Deterministic, stdlib-only model of ECC's `healthcare-eval-harness`
skill: the patient-safety evaluation harness that gates healthcare
deployments. Five test categories — CDSS Accuracy, PHI Exposure, and
Data Integrity are CRITICAL (100% required, a single failure blocks
deployment); Clinical Workflow and Integration are HIGH (95%+). The
adoptable deterministic core is the **classification, idiom selection,
anti-pattern detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> eval gate;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended gate technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (missing CRITICAL gate, no --bail, no coverage
  threshold, missing test category, pass rate below threshold,
  no CI gate);
* ``HealthcareEvalHarnessReview`` /
  ``review_healthcare_eval_harness_code(code)`` -> a deterministic
  review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_CDSS", "AREA_PHI", "AREA_DATA", "AREA_WORKFLOW", "AREA_INTEGRATION",
    "AREA_CI", "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "HealthcareEvalHarnessReview", "review_healthcare_eval_harness_code",
    "format_review",
]

AREA_CDSS = "cdss_accuracy"
AREA_PHI = "phi_exposure"
AREA_DATA = "data_integrity"
AREA_WORKFLOW = "clinical_workflow"
AREA_INTEGRATION = "integration"
AREA_CI = "ci_gates"

PATTERN_AREAS: Dict[str, str] = {
    AREA_CDSS: "CDSS Accuracy gate (CRITICAL, 100% required)",
    AREA_PHI: "PHI Exposure gate (CRITICAL, 100% required)",
    AREA_DATA: "Data Integrity gate (CRITICAL, 100% required)",
    AREA_WORKFLOW: "Clinical Workflow gate (HIGH, 95%+ required)",
    AREA_INTEGRATION: "Integration Compliance gate (HIGH, 95%+ required)",
    AREA_CI: "CI/CD safety-gate pipeline integration",
}

IDIOMS: Dict[str, str] = {
    AREA_CDSS: "Run CDSS tests with --bail; a single failure blocks deployment",
    AREA_PHI: "Run PHI-exposure tests with --bail; 100% required",
    AREA_DATA: "Run data-integrity tests with --bail; 100% required",
    AREA_WORKFLOW: "Run clinical workflow tests and enforce a 95%+ pass rate",
    AREA_INTEGRATION: "Run integration tests and enforce a 95%+ pass rate",
    AREA_CI: "Wire CRITICAL gates with --bail and coverage thresholds into CI",
}


def _missing_critical_gate(code: str) -> bool:
    return bool(re.search(r"(?i)(cdss|phi|data.integrity|deploy)", code)) and bool(
        re.search(r"(?i)(test|jest|pytest|gate)", code)
    ) and not bool(re.search(r"(?i)(--bail|critical|100%)", code))


def _no_bail(code: str) -> bool:
    return bool(re.search(r"(?i)(jest|pytest|test|--ci)", code)) and bool(
        re.search(r"(?i)(critical|cdss|phi|data.integrity)", code)
    ) and not bool(re.search(r"(?i)(--bail|bail)", code))


def _no_coverage_threshold(code: str) -> bool:
    return bool(re.search(r"(?i)(coverage|--coverage)", code)) and not bool(
        re.search(r"(?i)(coverageThreshold|--coverageThreshold|fail.under|threshold)", code)
    )


def _missing_test_category(code: str) -> bool:
    return bool(re.search(r"(?i)(cdss|phi|data.integrity|workflow|integration)", code)) and bool(
        re.search(r"(?i)(deploy|gate|ci|test)", code)
    ) and not bool(re.search(r"(?i)(testPathPattern|test_path|--test)", code))


def _pass_rate_below_threshold(code: str) -> bool:
    return bool(re.search(r"(?i)(pass.?rate|numPassedTests|passed.*total|rate)", code)) and bool(
        re.search(r"(?i)(95|threshold|required)", code)
    ) and not bool(re.search(r"(?i)(>=?\s*95|95%|95\s*%|pass|ok|met)", code))


def _no_ci_gate(code: str) -> bool:
    return bool(re.search(r"(?i)(deploy|release|push|pull_request|pipeline)", code)) and bool(
        re.search(r"(?i)(healthcare|patient.safety|cdss|phi)", code)
    ) and not bool(re.search(r"(?i)(safety.gate|safety-gate|safety_gate|on:\s*\[|jobs:)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "missing_critical_gate": "CRITICAL safety gate not enforced",
    "no_bail": "CRITICAL gate runs without --bail",
    "no_coverage_threshold": "coverage run without a threshold",
    "missing_test_category": "a required eval category has no test path",
    "pass_rate_below_threshold": "HIGH gate pass rate below the 95% threshold",
    "no_ci_gate": "healthcare deployment lacks a CI safety gate",
}
_ANTI_CHECKS = {
    "missing_critical_gate": _missing_critical_gate,
    "no_bail": _no_bail,
    "no_coverage_threshold": _no_coverage_threshold,
    "missing_test_category": _missing_test_category,
    "pass_rate_below_threshold": _pass_rate_below_threshold,
    "no_ci_gate": _no_ci_gate,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower()
    signals = {
        AREA_CDSS: ("cdss accuracy", "cdss", "drug interaction", "dose validation"),
        AREA_PHI: ("phi exposure", "phi", "phi leak", "protected health"),
        AREA_DATA: ("data integrity", "data-integrity", "locked encounter", "audit trail"),
        AREA_WORKFLOW: ("clinical workflow", "workflow", "encounter lifecycle"),
        AREA_INTEGRATION: ("integration", "hl7", "fhir", "lab mapping"),
        AREA_CI: ("ci/cd", "ci gate", "pipeline", "safety gate", "cicd"),
    }
    for area in (AREA_CDSS, AREA_PHI, AREA_DATA, AREA_WORKFLOW, AREA_INTEGRATION, AREA_CI):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_CDSS


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_CDSS])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


@dataclass(frozen=True)
class HealthcareEvalHarnessReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_healthcare_eval_harness_code(code: str) -> HealthcareEvalHarnessReview:
    area = classify_pattern_area(code)
    return HealthcareEvalHarnessReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: HealthcareEvalHarnessReview) -> str:
    lines = ["# Healthcare Eval Harness Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
