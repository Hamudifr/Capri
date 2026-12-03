"""Scientific DB USPTO patterns core (S547).

Deterministic, stdlib-only model of ECC's `scientific-db-uspto-database`
skill: USPTO patent and trademark data workflow for official record
lookup, PatentSearch queries, TSDR checks, assignment data, and
reproducible IP research logs. The adoptable deterministic core is the
**classification, idiom selection, anti-pattern detection, and
review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> uspto area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (secondary first, stale endpoint, key in files, no
  log date, no rate limit, legal conclusions, unlabeled secondary);
* ``ScientificDbUsptoDatabaseReview`` /
  ``review_scientific_db_uspto_database_code(code)`` -> a
  deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_SOURCES", "AREA_PATENT", "AREA_TSDR", "AREA_FILEWRAPPER", "AREA_ASSIGNMENT", "AREA_LOG",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "ScientificDbUsptoDatabaseReview", "review_scientific_db_uspto_database_code", "format_review",
]

AREA_SOURCES = "source_selection"
AREA_PATENT = "patentsearch_workflow"
AREA_TSDR = "tsdr_workflow"
AREA_FILEWRAPPER = "file_wrapper"
AREA_ASSIGNMENT = "assignment_workflow"
AREA_LOG = "reproducible_output"

PATTERN_AREAS: Dict[str, str] = {
    AREA_SOURCES: "Source selection: official USPTO or USPTO-supported surfaces first, secondary only as convenience",
    AREA_PATENT: "PatentSearch workflow: endpoint, JSON query, explicit filters, deterministic sort and pagination",
    AREA_TSDR: "TSDR workflow: normalize serial, fetch status first, respect lower PDF rate limits",
    AREA_FILEWRAPPER: "File wrapper: ODP search, exact identifiers, record type, cross-check dates and status",
    AREA_ASSIGNMENT: "Assignment workflow: search by number/assignor, record conveyance, distinguish from legal ownership",
    AREA_LOG: "Reproducible output: log source, date, identifier, filters, results, notes; separate facts from inference",
}

IDIOMS: Dict[str, str] = {
    AREA_SOURCES: "Prefer official USPTO surfaces first; use secondary sources only as convenience",
    AREA_PATENT: "Build PatentSearch queries with explicit filters and deterministic pagination",
    AREA_TSDR: "Normalize the serial and fetch status before documents",
    AREA_FILEWRAPPER: "Use exact identifiers and cross-check dates and status",
    AREA_ASSIGNMENT: "Search assignments by identifier and record conveyance details",
    AREA_LOG: "Log every pass with source, date, identifier, and results",
}


def _secondary_first(code: str) -> bool:
    return bool(re.search(r"(?i)(secondary|source)", code)) and bool(
        re.search(r"(?i)(secondary.*first|secondary.*before.*official|use.*secondary.*first)", code)
    ) and not bool(re.search(r"(?i)(official.*first|official.*before.*secondary|uspto.*first)", code))


def _stale_endpoint(code: str) -> bool:
    return bool(re.search(r"(?i)(endpoint|field|api)", code)) and bool(
        re.search(r"(?i)(stale.*endpoint|endpoint.*not.*verified|use.*old.*endpoint)", code)
    ) and not bool(re.search(r"(?i)(verify.*endpoint|endpoint.*verified|current.*endpoint)", code))


def _key_in_files(code: str) -> bool:
    return bool(re.search(r"(?i)(api.*key|key)", code)) and bool(
        re.search(r"(?i)(key.*in.*committed.*file|key.*in.*history|key.*in.*file.*log)", code)
    ) and not bool(re.search(r"(?i)(key.*from.*env|secret.*manager)", code))


def _no_log_date(code: str) -> bool:
    return bool(re.search(r"(?i)(log|date)", code)) and bool(
        re.search(r"(?i)(no.*date.*in.*log|log.*without.*date|date.*omitted.*log)", code)
    ) and not bool(re.search(r"(?i)(date.*in.*log|log.*date.*recorded)", code))


def _no_rate_limit(code: str) -> bool:
    return bool(re.search(r"(?i)(rate.?limit|pdf|download)", code)) and bool(
        re.search(r"(?i)(no.*rate.*limit|ignore.*rate.*limit|rate.*limit.*omitted)", code)
    ) and not bool(re.search(r"(?i)(respect.*rate.*limit|rate.*limit.*handled)", code))


def _legal_conclusions(code: str) -> bool:
    return bool(re.search(r"(?i)(legal|attorney|conclusion)", code)) and bool(
        re.search(r"(?i)(legal.*conclusion|attorney.*advice|give.*legal.*advice)", code)
    ) and not bool(re.search(r"(?i)(avoid.*legal.*advice|escalate.*legal|flag.*for.*attorney)", code))


def _unlabeled_secondary(code: str) -> bool:
    return bool(re.search(r"(?i)(secondary)", code)) and bool(
        re.search(r"(?i)(secondary.*not.*tagged|secondary.*source.*not.*tagged)", code)
    ) and not bool(re.search(r"(?i)(label.*secondary|secondary.*labeled)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "secondary_first": "Using secondary sources before official USPTO records",
    "stale_endpoint": "Using a stale or unverified endpoint or field name",
    "key_in_files": "Storing API keys in files, history, or logs",
    "no_log_date": "A research log without the date searched",
    "no_rate_limit": "Ignoring USPTO rate limits",
    "legal_conclusions": "Giving legal conclusions instead of data-gathering",
    "unlabeled_secondary": "Using secondary sources without labeling them as secondary",
}
_ANTI_CHECKS = {
    "secondary_first": _secondary_first,
    "stale_endpoint": _stale_endpoint,
    "key_in_files": _key_in_files,
    "no_log_date": _no_log_date,
    "no_rate_limit": _no_rate_limit,
    "legal_conclusions": _legal_conclusions,
    "unlabeled_secondary": _unlabeled_secondary,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_SOURCES: ("source selection", "official uspto", "secondary source", "odp"),
        AREA_PATENT: ("patentsearch", "patent search", "patent workflow"),
        AREA_TSDR: ("tsdr", "trademark", "serial number", "status"),
        AREA_FILEWRAPPER: ("file wrapper", "prosecution", "file-wrapper"),
        AREA_ASSIGNMENT: ("assignment", "ownership", "assignor", "assignee"),
        AREA_LOG: ("reproducible output", "research log", "log table"),
    }
    for area in (AREA_SOURCES, AREA_PATENT, AREA_TSDR, AREA_FILEWRAPPER, AREA_ASSIGNMENT, AREA_LOG):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_SOURCES


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_SOURCES])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


@dataclass(frozen=True)
class ScientificDbUsptoDatabaseReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_scientific_db_uspto_database_code(code: str) -> ScientificDbUsptoDatabaseReview:
    area = classify_pattern_area(code)
    return ScientificDbUsptoDatabaseReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: ScientificDbUsptoDatabaseReview) -> str:
    lines = ["# Scientific DB USPTO Database Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
