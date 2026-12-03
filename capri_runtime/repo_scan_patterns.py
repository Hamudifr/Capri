"""Repo Scan patterns core (S731).

Deterministic, stdlib-only model of ECC's `repo-scan` skill: Cross-stack source-code asset audit that classifies files, detects embedded libraries, scores modules with verdicts, and produces HTML reports at chosen depths The adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented anti-patterns
  (single_ecosystem, unclassified_files, missed_libraries, no_verdicts, summary_only, full_depth_default);
* ``RepoScanReview`` / ``review_repo_scan_code(code)`` -> a deterministic review;
  ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
"AREA_SCAN", "AREA_CLASSIFY", "AREA_LIBS", "AREA_SCORE", "AREA_REPORT", "AREA_DEPTH",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "RepoScanReview", "review_repo_scan_code", "format_review",
]

AREA_SCAN = "cross_stack_scan"
AREA_CLASSIFY = "file_classification"
AREA_LIBS = "library_detection"
AREA_SCORE = "module_scoring"
AREA_REPORT = "report_generation"
AREA_DEPTH = "depth_selection"

PATTERN_AREAS: Dict[str, str] = {
    AREA_SCAN: 'Cross-stack scan: one pass across C++, Android, iOS, and Web surfaces',
    AREA_CLASSIFY: 'File classification: tag every file as project code, third-party, or build artifact',
    AREA_LIBS: 'Library detection: identify embedded libraries and versions from headers and licenses',
    AREA_SCORE: 'Module scoring: assign Core Asset, Extract and Merge, Rebuild, or Deprecate verdicts',
    AREA_REPORT: 'Report generation: concise summary plus interactive HTML with drill-down',
    AREA_DEPTH: 'Depth selection: fast, standard, deep, and full scan depths by use case',
}

IDIOMS: Dict[str, str] = {
    AREA_SCAN: 'Scan all ecosystems in one pass before judging the repo',
    AREA_CLASSIFY: 'Tag every file as project code third-party or build artifact',
    AREA_LIBS: 'Detect embedded libraries from headers licenses and version markers',
    AREA_SCORE: 'Score each module with a four-level verdict from ownership and duplication',
    AREA_REPORT: 'Produce a concise summary plus the interactive HTML report',
    AREA_DEPTH: 'Start with standard depth and escalate to deep on flagged modules',
}

ANTI_PATTERNS: Dict[str, str] = {
    'single_ecosystem': 'Single ecosystem scan',
    'unclassified_files': 'Files left unclassified',
    'missed_libraries': 'Embedded libraries missed',
    'no_verdicts': 'Modules without verdicts',
    'summary_only': 'Summary without the HTML report',
    'full_depth_default': 'Full depth used as the default',
}

def _check_single_ecosystem(code: str) -> bool:
    if not re.search(r"repo\ scanned\ within\ a\ single\ ecosystem\ instead\ of\ cross\ stack", code, re.IGNORECASE):
        return False
    return not re.search(r"\brepo\ scanned\ across\ all\ ecosystems\ in\ one\ pass\b", code, re.IGNORECASE)

def _check_unclassified_files(code: str) -> bool:
    if not re.search(r"files\ left\ without\ project\ third-party\ or\ artifact\ classification", code, re.IGNORECASE):
        return False
    return not re.search(r"\bevery\ file\ tagged\ with\ a\ classification\b", code, re.IGNORECASE)

def _check_missed_libraries(code: str) -> bool:
    if not re.search(r"embedded\ third-party\ libraries\ missed\ during\ detection", code, re.IGNORECASE):
        return False
    return not re.search(r"\bembedded\ libraries\ detected\ from\ headers\ and\ licenses\b", code, re.IGNORECASE)

def _check_no_verdicts(code: str) -> bool:
    if not re.search(r"modules\ scored\ without\ a\ four\ level\ verdict", code, re.IGNORECASE):
        return False
    return not re.search(r"\bmodules\ scored\ with\ a\ four\ level\ verdict\b", code, re.IGNORECASE)

def _check_summary_only(code: str) -> bool:
    if not re.search(r"audit\ delivered\ as\ summary\ only\ without\ the\ html\ report", code, re.IGNORECASE):
        return False
    return not re.search(r"\baudit\ delivered\ with\ summary\ and\ interactive\ html\ report\b", code, re.IGNORECASE)

def _check_full_depth_default(code: str) -> bool:
    if not re.search(r"full\ depth\ scan\ used\ as\ the\ default\ for\ every\ audit", code, re.IGNORECASE):
        return False
    return not re.search(r"\bstandard\ depth\ used\ as\ the\ default\ for\ first\ audits\b", code, re.IGNORECASE)


_ANTI_CHECKS = {
    'single_ecosystem': _check_single_ecosystem,
    'unclassified_files': _check_unclassified_files,
    'missed_libraries': _check_missed_libraries,
    'no_verdicts': _check_no_verdicts,
    'summary_only': _check_summary_only,
    'full_depth_default': _check_full_depth_default
}

_CLASSIFY_SIGNALS = {
    AREA_SCAN: ['cross stack scan', 'one pass scan', 'cross stack scanning'],
    AREA_CLASSIFY: ['file classification', 'file tagging', 'project code'],
    AREA_LIBS: ['library detection', 'embedded libraries', 'vendored libraries'],
    AREA_SCORE: ['module scoring', 'module verdicts', 'four level verdicts'],
    AREA_REPORT: ['report generation', 'html reports', 'drill down reports'],
    AREA_DEPTH: ['depth selection', 'scan depth', 'fast standard deep'],
}


def classify_pattern_area(concern: str) -> str:
    """Return the canonical area for a concern string."""
    c = concern.strip().lower()
    for area in (AREA_SCAN, AREA_CLASSIFY, AREA_LIBS, AREA_SCORE, AREA_REPORT, AREA_DEPTH):
        for sig in _CLASSIFY_SIGNALS[area]:
            if sig in c:
                return area
    return AREA_SCAN


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_SCAN])


def detect_anti_pattern(code: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            hits.append(name)
    return sorted(hits)


@dataclass(frozen=True)
class RepoScanReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_repo_scan_code(code: str) -> RepoScanReview:
    area = classify_pattern_area(code)
    return RepoScanReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: RepoScanReview) -> str:
    lines = ["# Repo Scan Review", ""]
    lines.append(f"area: {review.area}")
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    else:
        lines.append("anti-patterns: none")
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
