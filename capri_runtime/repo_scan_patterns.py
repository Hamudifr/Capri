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
"repo_scan_patterns_cross_stack_scan_decision", "repo_scan_patterns_file_classification_decision", "repo_scan_patterns_library_detection_decision", "repo_scan_patterns_module_scoring_decision", "repo_scan_patterns_report_generation_decision", "repo_scan_patterns_depth_selection_decision", "repo_scan_patterns_anti_single_ecosystem_decision", "repo_scan_patterns_anti_unclassified_files_decision", "repo_scan_patterns_anti_missed_libraries_decision", "repo_scan_patterns_anti_no_verdicts_decision", "repo_scan_patterns_anti_summary_only_decision", "repo_scan_patterns_anti_full_depth_default_decision", ]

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


def repo_scan_patterns_cross_stack_scan_decision(ok: bool) -> dict:
    """Decide the cross_stack_scan decision.

    Grounded in the repo_scan_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"cross_stack_scan": bool, "reason": str}``.
    """
    if ok:
        return {"cross_stack_scan": True, "reason": "Scan all ecosystems in one pass before judging the repo"}
    return {"cross_stack_scan": False, "reason": "the cross_stack_scan idiom is not satisfied"}
def repo_scan_patterns_file_classification_decision(ok: bool) -> dict:
    """Decide the file_classification decision.

    Grounded in the repo_scan_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"file_classification": bool, "reason": str}``.
    """
    if ok:
        return {"file_classification": True, "reason": "Tag every file as project code third-party or build artifact"}
    return {"file_classification": False, "reason": "the file_classification idiom is not satisfied"}
def repo_scan_patterns_library_detection_decision(ok: bool) -> dict:
    """Decide the library_detection decision.

    Grounded in the repo_scan_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"library_detection": bool, "reason": str}``.
    """
    if ok:
        return {"library_detection": True, "reason": "Detect embedded libraries from headers licenses and version markers"}
    return {"library_detection": False, "reason": "the library_detection idiom is not satisfied"}
def repo_scan_patterns_module_scoring_decision(ok: bool) -> dict:
    """Decide the module_scoring decision.

    Grounded in the repo_scan_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"module_scoring": bool, "reason": str}``.
    """
    if ok:
        return {"module_scoring": True, "reason": "Score each module with a four-level verdict from ownership and duplication"}
    return {"module_scoring": False, "reason": "the module_scoring idiom is not satisfied"}
def repo_scan_patterns_report_generation_decision(ok: bool) -> dict:
    """Decide the report_generation decision.

    Grounded in the repo_scan_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"report_generation": bool, "reason": str}``.
    """
    if ok:
        return {"report_generation": True, "reason": "Produce a concise summary plus the interactive HTML report"}
    return {"report_generation": False, "reason": "the report_generation idiom is not satisfied"}
def repo_scan_patterns_depth_selection_decision(ok: bool) -> dict:
    """Decide the depth_selection decision.

    Grounded in the repo_scan_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"depth_selection": bool, "reason": str}``.
    """
    if ok:
        return {"depth_selection": True, "reason": "Start with standard depth and escalate to deep on flagged modules"}
    return {"depth_selection": False, "reason": "the depth_selection idiom is not satisfied"}
def repo_scan_patterns_anti_single_ecosystem_decision(clean: bool) -> dict:
    """Decide the repo_scan_patterns anti-single_ecosystem decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Single ecosystem scan"}
    return {"clean": False, "reason": "anti-pattern present: Single ecosystem scan"}
def repo_scan_patterns_anti_unclassified_files_decision(clean: bool) -> dict:
    """Decide the repo_scan_patterns anti-unclassified_files decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Files left unclassified"}
    return {"clean": False, "reason": "anti-pattern present: Files left unclassified"}
def repo_scan_patterns_anti_missed_libraries_decision(clean: bool) -> dict:
    """Decide the repo_scan_patterns anti-missed_libraries decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Embedded libraries missed"}
    return {"clean": False, "reason": "anti-pattern present: Embedded libraries missed"}
def repo_scan_patterns_anti_no_verdicts_decision(clean: bool) -> dict:
    """Decide the repo_scan_patterns anti-no_verdicts decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Modules without verdicts"}
    return {"clean": False, "reason": "anti-pattern present: Modules without verdicts"}
def repo_scan_patterns_anti_summary_only_decision(clean: bool) -> dict:
    """Decide the repo_scan_patterns anti-summary_only decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Summary without the HTML report"}
    return {"clean": False, "reason": "anti-pattern present: Summary without the HTML report"}
def repo_scan_patterns_anti_full_depth_default_decision(clean: bool) -> dict:
    """Decide the repo_scan_patterns anti-full_depth_default decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Full depth used as the default"}
    return {"clean": False, "reason": "anti-pattern present: Full depth used as the default"}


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
