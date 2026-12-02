"""USPTO database patterns core (S465).

Deterministic, stdlib-only model of ECC's `scientific-db-uspto-database`
skill: USPTO patent and trademark data workflow for official record
lookup, PatentSearch queries, TSDR checks, assignment data, and
reproducible IP research logs. The adoptable deterministic core is the
**classification, idiom selection, anti-pattern detection, and review**
machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> USPTO
  workflow area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (API key in committed file, secondary-source-only, no
  cross-check, no retrieval log, legal advice given, no source
  selection);
* ``UsptoReview`` / ``review_uspto_code(code)`` -> a deterministic
  review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_PATENTSEARCH", "AREA_TSDR", "AREA_FILEWRAPPER", "AREA_ASSIGNMENT",
    "AREA_SOURCE", "AREA_AUTH", "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "UsptoReview", "review_uspto_code", "format_review",
]

AREA_PATENTSEARCH = "patentsearch_workflow"
AREA_TSDR = "trademark_tsdr_workflow"
AREA_FILEWRAPPER = "file_wrapper_history"
AREA_ASSIGNMENT = "assignment_workflow"
AREA_SOURCE = "source_selection"
AREA_AUTH = "auth_and_secrets"

PATTERN_AREAS: Dict[str, str] = {
    AREA_PATENTSEARCH: "PatentSearch API queries for patents and pre-grant publications",
    AREA_TSDR: "TSDR trademark status and document retrieval",
    AREA_FILEWRAPPER: "Patent file wrapper and prosecution history",
    AREA_ASSIGNMENT: "Patent/trademark assignment and ownership records",
    AREA_SOURCE: "Official USPTO source selection vs secondary indexes",
    AREA_AUTH: "API-key authentication and secret handling",
}

IDIOMS: Dict[str, str] = {
    AREA_PATENTSEARCH: "Build a JSON query with explicit filters and X-Api-Key header",
    AREA_TSDR: "Fetch trademark status first, then documents; respect rate limits",
    AREA_FILEWRAPPER: "Use ODP file-wrapper search with exact identifiers",
    AREA_ASSIGNMENT: "Search official assignment data and record conveyance details",
    AREA_SOURCE: "Prefer official USPTO surfaces; cross-check secondary indexes",
    AREA_AUTH: "Store USPTO/PatentsView keys in env vars, never in committed files",
}


def _api_key_in_committed_file(code: str) -> bool:
    return bool(re.search(r"(?i)(USPTO_API_KEY|PATENTSVIEW_API_KEY|api_key|apikey)", code)) and bool(
        re.search(r"(?i)(=\s*['\"][^'\"\s]{8,}['\"]|= ['\"]sk-)", code)
    ) and not bool(re.search(r"(?i)(os\.environ|getenv|environ)", code))


def _secondary_source_only(code: str) -> bool:
    return bool(re.search(r"(?i)(google.patents|lens\.org|semantic.scholar|patent pages)", code)) and bool(
        re.search(r"(?i)(patent|trademark|record)", code)
    ) and not bool(re.search(r"(?i)(uspto|odp|official|cross.check)", code))


def _no_cross_check(code: str) -> bool:
    return bool(re.search(r"(?i)(patent|trademark|record|assignment)", code)) and bool(
        re.search(r"(?i)(cite|cites|reference|citing)", code)
    ) and not bool(re.search(r"(?i)(cross.check|crosscheck|official record|verify)", code))


def _no_retrieval_log(code: str) -> bool:
    return bool(re.search(r"(?i)(patent|trademark|tsdr|patentsearch|assignment)", code)) and bool(
        re.search(r"(?i)(requests\.|def\s+\w+|fetch)", code)
    ) and not bool(re.search(r"(?i)(log|record|retrieval|retrieval date|output)", code))


def _legal_advice(code: str) -> bool:
    return bool(re.search(r"(?i)(legal advice|advice|enforceable|infringement|validity)", code)) and bool(
        re.search(r"(?i)(patent|trademark|ip)", code)
    ) and not bool(re.search(r"(?i)(data.gathering|record.verification|not legal|workflow)", code))


def _no_source_selection(code: str) -> bool:
    return bool(re.search(r"(?i)(patent|trademark|record)", code)) and bool(
        re.search(r"(?i)(fetch|search|lookup|query)", code)
    ) and not bool(re.search(r"(?i)(official|uspto|odp|source|primary)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "api_key_in_committed_file": "USPTO/PatentsView API key hardcoded instead of from env",
    "secondary_source_only": "secondary index used without official USPTO source",
    "no_cross_check": "USPTO record cited without cross-checking the official record",
    "no_retrieval_log": "USPTO retrieval not recorded with date and identifier",
    "legal_advice": "USPTO workflow framed as legal advice",
    "no_source_selection": "USPTO query without explicit official source selection",
}
_ANTI_CHECKS = {
    "api_key_in_committed_file": _api_key_in_committed_file,
    "secondary_source_only": _secondary_source_only,
    "no_cross_check": _no_cross_check,
    "no_retrieval_log": _no_retrieval_log,
    "legal_advice": _legal_advice,
    "no_source_selection": _no_source_selection,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower()
    signals = {
        AREA_PATENTSEARCH: ("patentsearch", "patent search", "patentsearch workflow"),
        AREA_TSDR: ("tsdr", "trademark", "trademark status", "tsdr workflow"),
        AREA_FILEWRAPPER: ("file wrapper", "filewrapper", "prosecution history", "file-wrapper"),
        AREA_ASSIGNMENT: ("assignment", "ownership", "assignment workflow"),
        AREA_SOURCE: ("source selection", "official source", "secondary source", "source"),
        AREA_AUTH: ("auth", "authentication", "secret", "api key", "api-key"),
    }
    for area in (AREA_PATENTSEARCH, AREA_TSDR, AREA_FILEWRAPPER, AREA_ASSIGNMENT, AREA_SOURCE, AREA_AUTH):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_PATENTSEARCH


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_PATENTSEARCH])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


@dataclass(frozen=True)
class UsptoReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_uspto_code(code: str) -> UsptoReview:
    area = classify_pattern_area(code)
    return UsptoReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: UsptoReview) -> str:
    lines = ["# USPTO Database Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
