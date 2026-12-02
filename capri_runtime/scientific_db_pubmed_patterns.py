"""PubMed database patterns core (S464).

Deterministic, stdlib-only model of ECC's `scientific-db-pubmed-database`
skill: direct PubMed and NCBI E-utilities search workflows for
biomedical literature, MeSH queries, PMID lookup, citation retrieval,
and API-backed literature monitoring. The adoptable deterministic core
is the **classification, idiom selection, anti-pattern detection, and
review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> PubMed
  workflow area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (invalid field tags, MeSH without synonyms, missing
  date range, no search log, API key in committed file, no
  raise_for_status, no rate limiting);
* ``PubMedReview`` / ``review_pubmed_code(code)`` -> a deterministic
  review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_QUERY", "AREA_MESH", "AREA_FILTERS", "AREA_EUTILS", "AREA_LOG",
    "AREA_REVIEW", "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "PubMedReview", "review_pubmed_code", "format_review",
]

AREA_QUERY = "query_construction"
AREA_MESH = "mesh_and_subheadings"
AREA_FILTERS = "filters"
AREA_EUTILS = "e_utilities_workflow"
AREA_LOG = "output_discipline"
AREA_REVIEW = "review_checklist"

PATTERN_AREAS: Dict[str, str] = {
    AREA_QUERY: "Boolean query construction with field tags",
    AREA_MESH: "MeSH terms and subheading syntax",
    AREA_FILTERS: "Publication-type, date, and availability filters",
    AREA_EUTILS: "NCBI E-utilities (esearch/esummary/efetch/elink) workflow",
    AREA_LOG: "Reproducible search passes and output discipline",
    AREA_REVIEW: "PubMed review checklist",
}

IDIOMS: Dict[str, str] = {
    AREA_QUERY: "Combine concepts with Boolean operators and field tags",
    AREA_MESH: "Prefer MeSH; combine with free-text synonyms for newer topics",
    AREA_FILTERS: "Apply publication-type, date, and availability filters",
    AREA_EUTILS: "Use esearch/esummary/efetch/elink with email and API key",
    AREA_LOG: "Record the exact search string, date, filters, and result count",
    AREA_REVIEW: "Run the review checklist before finalizing a search",
}


def _invalid_field_tags(code: str) -> bool:
    return bool(re.search(r"\[[a-z]+\]", code)) and bool(
        re.search(r"(?i)(pubmed|mesh|query|esearch)", code)
    ) and not bool(re.search(r"(?i)(\[ti\]|\[ab\]|\[tiab\]|\[au\]|\[ta\]|\[mh\]|\[majr\]|\[pt\]|\[dp\]|\[la\])", code))


def _mesh_without_synonyms(code: str) -> bool:
    return bool(re.search(r"(?i)\[mh\]|\[majr\]|mesh", code)) and bool(
        re.search(r"(?i)(new|novel|emerging)", code)
    ) and not bool(re.search(r"(?i)(OR|synonym|free.text|tiab)", code))


def _missing_date_range(code: str) -> bool:
    return bool(re.search(r"(?i)(pubmed|esearch|query|search)", code)) and bool(
        re.search(r"(?i)(filter|date|dp\])", code)
    ) and not bool(re.search(r"(?i)(\d{4}\[dp\]|\d{4}:\d{4}\[dp\]|date)", code))


def _no_search_log(code: str) -> bool:
    return bool(re.search(r"(?i)(esearch|query|search|pmid)", code)) and bool(
        re.search(r"(?i)(def\s+\w+|requests)", code)
    ) and not bool(re.search(r"(?i)(log|record|search log|search_log)", code))


def _api_key_in_committed_file(code: str) -> bool:
    return bool(re.search(r"(?i)(NCBI_API_KEY|api_key|apikey)", code)) and bool(
        re.search(r"(?i)(=\s*['\"][^'\"\s]{8,}['\"]|= ['\"]sk-)", code)
    ) and not bool(re.search(r"(?i)(os\.environ|getenv|environ)", code))


def _no_raise_for_status(code: str) -> bool:
    return bool(re.search(r"(?i)(requests\.get|response\.json)", code)) and not bool(
        re.search(r"(?i)(raise_for_status|status_code)", code)
    )


def _no_rate_limit(code: str) -> bool:
    return bool(re.search(r"(?i)(esearch|esummary|efetch|elink)", code)) and bool(
        re.search(r"(?i)(requests\.|for\s+|while\s+)", code)
    ) and not bool(re.search(r"(?i)(sleep|rate.?limit|delay|throttle)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "invalid_field_tags": "PubMed field tags that are not valid tags",
    "mesh_without_synonyms": "MeSH used for new topics without free-text synonyms",
    "missing_date_range": "search filter without an explicit date range",
    "no_search_log": "search pass not recorded in a reproducible log",
    "api_key_in_committed_file": "NCBI API key hardcoded instead of from env",
    "no_raise_for_status": "E-utilities response parsed without raise_for_status",
    "no_rate_limit": "E-utilities calls without rate-limit/sleep handling",
}
_ANTI_CHECKS = {
    "invalid_field_tags": _invalid_field_tags,
    "mesh_without_synonyms": _mesh_without_synonyms,
    "missing_date_range": _missing_date_range,
    "no_search_log": _no_search_log,
    "api_key_in_committed_file": _api_key_in_committed_file,
    "no_raise_for_status": _no_raise_for_status,
    "no_rate_limit": _no_rate_limit,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower()
    signals = {
        AREA_QUERY: ("query construction", "boolean", "field tag", "query"),
        AREA_MESH: ("mesh", "subheading", "controlled vocabulary"),
        AREA_FILTERS: ("filter", "publication type", "date filter", "availability"),
        AREA_EUTILS: ("e-utilities", "eutilities", "esearch", "esummary", "efetch", "elink"),
        AREA_LOG: ("output discipline", "search log", "reproducible", "log"),
        AREA_REVIEW: ("review checklist", "checklist", "review"),
    }
    for area in (AREA_QUERY, AREA_MESH, AREA_FILTERS, AREA_EUTILS, AREA_LOG, AREA_REVIEW):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_QUERY


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_QUERY])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


@dataclass(frozen=True)
class PubMedReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_pubmed_code(code: str) -> PubMedReview:
    area = classify_pattern_area(code)
    return PubMedReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: PubMedReview) -> str:
    lines = ["# PubMed Database Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
