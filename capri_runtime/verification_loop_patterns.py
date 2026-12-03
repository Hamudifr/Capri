"""Verification Loop patterns core (S748).

Deterministic, stdlib-only model of ECC's `verification-loop` skill: Six-phase verification loop running build, type check, lint, test suite, security scan, and diff review into a PASS-FAIL verification report The adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented anti-patterns
  (pipefail_missing, type_ignored, lint_truncated, coverage_skipped, secret_unscanned, report_omitted);
* ``VerificationLoopReview`` / ``review_verification_loop_code(code)`` -> a deterministic review;
  ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
"AREA_BUILD", "AREA_TYPES", "AREA_LINT", "AREA_TESTS", "AREA_SECURITY", "AREA_REPORT",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "VerificationLoopReview", "review_verification_loop_code", "format_review",
]

AREA_BUILD = "build_verification"
AREA_TYPES = "type_check"
AREA_LINT = "lint_check"
AREA_TESTS = "test_suite"
AREA_SECURITY = "security_scan"
AREA_REPORT = "diff_review_report"

PATTERN_AREAS: Dict[str, str] = {
    AREA_BUILD: 'Build verification: the build phase with pipefail and a stop on failure',
    AREA_TYPES: 'Type check: the type checker phase reporting type errors',
    AREA_LINT: 'Lint check: the lint phase with sed-limited output and pipefail',
    AREA_TESTS: 'Test suite: the test run with coverage and a pass fail report',
    AREA_SECURITY: 'Security scan: the secrets and console.log scan of the source',
    AREA_REPORT: 'Diff review report: diff stat, target acceptance, and the PASS FAIL report',
}

IDIOMS: Dict[str, str] = {
    AREA_BUILD: 'Run the build first and stop on failure before continuing',
    AREA_TYPES: 'Run the type checker and report every type error before continuing',
    AREA_LINT: 'Run the linter with sed-limited output and pipefail',
    AREA_TESTS: 'Run the test suite with coverage and report the pass and fail counts',
    AREA_SECURITY: 'Scan the source for secrets and console.log statements',
    AREA_REPORT: 'Review the diff and produce the final PASS-FAIL verification report',
}

ANTI_PATTERNS: Dict[str, str] = {
    'pipefail_missing': 'Build without pipefail',
    'type_ignored': 'Type errors not reported',
    'lint_truncated': 'Lint output silently truncated',
    'coverage_skipped': 'Coverage not reported in tests',
    'secret_unscanned': 'Source scan for secrets skipped',
    'report_omitted': 'No final verification report',
}

def _check_pipefail_missing(code: str) -> bool:
    if not re.search(r"build run without pipefail so the exit status is masked", code, re.IGNORECASE):
        return False
    return not re.search(r"build run with pipefail so the exit status is reported", code, re.IGNORECASE)

def _check_type_ignored(code: str) -> bool:
    if not re.search(r"type errors found but not reported before continuing", code, re.IGNORECASE):
        return False
    return not re.search(r"all type errors reported before continuing", code, re.IGNORECASE)

def _check_lint_truncated(code: str) -> bool:
    if not re.search(r"linter allowed to fail on SIGPIPE from a truncated pipe", code, re.IGNORECASE):
        return False
    return not re.search(r"linter output consumed with sed so SIGPIPE does not fail it", code, re.IGNORECASE)

def _check_coverage_skipped(code: str) -> bool:
    if not re.search(r"test suite run without coverage and a pass fail report", code, re.IGNORECASE):
        return False
    return not re.search(r"test suite run with coverage and pass fail counts reported", code, re.IGNORECASE)

def _check_secret_unscanned(code: str) -> bool:
    if not re.search(r"source scanned for neither secrets nor console.log", code, re.IGNORECASE):
        return False
    return not re.search(r"source scanned for both secrets and console.log", code, re.IGNORECASE)

def _check_report_omitted(code: str) -> bool:
    if not re.search(r"verification run without a final PASS-FAIL report", code, re.IGNORECASE):
        return False
    return not re.search(r"verification run producing a final PASS-FAIL report", code, re.IGNORECASE)


_ANTI_CHECKS = {
    'pipefail_missing': _check_pipefail_missing,
    'type_ignored': _check_type_ignored,
    'lint_truncated': _check_lint_truncated,
    'coverage_skipped': _check_coverage_skipped,
    'secret_unscanned': _check_secret_unscanned,
    'report_omitted': _check_report_omitted
}

_CLASSIFY_SIGNALS = {
    AREA_BUILD: ['build verification', 'build phase', 'stop on failure'],
    AREA_TYPES: ['type check', 'type checker phase', 'type errors'],
    AREA_LINT: ['lint check', 'lint phase', 'sed-limited output'],
    AREA_TESTS: ['test suite', 'test run', 'pass fail report'],
    AREA_SECURITY: ['security scan', 'secrets and console', 'source scanned'],
    AREA_REPORT: ['diff review report', 'diff stat', 'pass-fail report'],
}


def classify_pattern_area(concern: str) -> str:
    """Return the canonical area for a concern string."""
    c = concern.strip().lower()
    for area in (AREA_BUILD, AREA_TYPES, AREA_LINT, AREA_TESTS, AREA_SECURITY, AREA_REPORT):
        for sig in _CLASSIFY_SIGNALS[area]:
            if sig in c:
                return area
    return AREA_BUILD


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_BUILD])


def detect_anti_pattern(code: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            hits.append(name)
    return sorted(hits)


@dataclass(frozen=True)
class VerificationLoopReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_verification_loop_code(code: str) -> VerificationLoopReview:
    area = classify_pattern_area(code)
    return VerificationLoopReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: VerificationLoopReview) -> str:
    lines = ["# Verification Loop Review", ""]
    lines.append(f"area: {review.area}")
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    else:
        lines.append("anti-patterns: none")
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
