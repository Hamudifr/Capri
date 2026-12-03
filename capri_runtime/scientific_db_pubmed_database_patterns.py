"""Scientific DB PubMed patterns core (S546).

Deterministic, stdlib-only model of ECC's `scientific-db-pubmed-database`
skill: direct PubMed and NCBI E-utilities search workflows for
biomedical literature, MeSH queries, PMID lookup, citation retrieval,
and API-backed literature monitoring. The adoptable deterministic
core is the **classification, idiom selection, anti-pattern
detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> pubmed area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (mesh only for new topics, invalid field tags, no
  date range, no raise_for_status, no rate limit, key in files);
* ``ScientificDbPubmedDatabaseReview`` /
  ``review_scientific_db_pubmed_database_code(code)`` -> a
  deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_QUERY", "AREA_MESH", "AREA_FILTERS", "AREA_EUTILS", "AREA_LOG", "AREA_CHECKLIST",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "ScientificDbPubmedDatabaseReview", "review_scientific_db_pubmed_database_code", "format_review",
]

AREA_QUERY = "query_construction"
AREA_MESH = "mesh_and_subheadings"
AREA_FILTERS = "filters"
AREA_EUTILS = "e_utilities_workflow"
AREA_LOG = "output_discipline"
AREA_CHECKLIST = "review_checklist"

PATTERN_AREAS: Dict[str, str] = {
    AREA_QUERY: "Query construction: concepts with Boolean operators and PubMed field tags",
    AREA_MESH: "MeSH and subheadings: controlled vocabulary with subheading before field tag, majr for precision",
    AREA_FILTERS: "Filters: publication types, date ranges, availability, language",
    AREA_EUTILS: "E-utilities: esearch, esummary, efetch, elink with email/key and history server",
    AREA_LOG: "Output discipline: record search string, database, date, filters, count, export",
    AREA_CHECKLIST: "Review checklist: valid tags, MeSH + synonyms, explicit range, env key, raise_for_status, rate limit",
}

IDIOMS: Dict[str, str] = {
    AREA_QUERY: "Build queries from concepts with Boolean operators and field tags",
    AREA_MESH: "Pair MeSH with free-text synonyms and use majr only when precision matters",
    AREA_FILTERS: "Apply publication, date, availability, and language filters explicitly",
    AREA_EUTILS: "Use esearch/esummary/efetch/elink with email, key, and history server",
    AREA_LOG: "Record the search string, database, date, filters, and count",
    AREA_CHECKLIST: "Verify tags, MeSH pairing, range, env key, status handling, and rate limits",
}


def _mesh_only_new(code: str) -> bool:
    return bool(re.search(r"(?i)(mesh)", code)) and bool(
        re.search(r"(?i)(mesh.*only.*new|mesh.*alone.*for.*new|mesh.*without.*synonym|mesh.*only.*no.*free.*text)", code)
    ) and not bool(re.search(r"(?i)(mesh.*with.*synonym|mesh.*pair.*synonym|mesh.*and.*free.*text)", code))


def _invalid_field_tags(code: str) -> bool:
    return bool(re.search(r"(?i)(field.*tag|tag)", code)) and bool(
        re.search(r"(?i)(invalid.*field.*tag|wrong.*field.*tag|field.*tag.*invalid)", code)
    ) and not bool(re.search(r"(?i)(valid.*field.*tag|check.*field.*tag)", code))


def _no_date_range(code: str) -> bool:
    return bool(re.search(r"(?i)(date|range)", code)) and bool(
        re.search(r"(?i)(no.*date.*range|date.*range.*omitted|without.*date.*range)", code)
    ) and not bool(re.search(r"(?i)(explicit.*date.*range|date.*range.*set)", code))


def _no_raise_for_status(code: str) -> bool:
    return bool(re.search(r"(?i)(status|raise_for_status|http)", code)) and bool(
        re.search(r"(?i)(no.*raise_for_status|skip.*raise_for_status|raise_for_status.*omitted)", code)
    ) and not bool(re.search(r"(?i)(raise_for_status.*called|call.*raise_for_status)", code))


def _no_rate_limit(code: str) -> bool:
    return bool(re.search(r"(?i)(rate.?limit|e.utilities)", code)) and bool(
        re.search(r"(?i)(no.*rate.*limit|ignore.*rate.*limit|rate.*limit.*omitted)", code)
    ) and not bool(re.search(r"(?i)(respect.*rate.*limit|rate.*limit.*handled)", code))


def _key_in_files(code: str) -> bool:
    return bool(re.search(r"(?i)(api.*key|key)", code)) and bool(
        re.search(r"(?i)(key.*in.*committed.*file|key.*in.*shell.*history|key.*in.*file)", code)
    ) and not bool(re.search(r"(?i)(key.*from.*env|environment.*variable.*key)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "mesh_only_new": "Using MeSH alone for new topics without free-text synonyms",
    "invalid_field_tags": "Using invalid PubMed field tags",
    "no_date_range": "Searching without an explicit date range",
    "no_raise_for_status": "Skipping raise_for_status before parsing responses",
    "no_rate_limit": "Ignoring NCBI rate limits",
    "key_in_files": "Storing API keys in committed files or shell history",
}
_ANTI_CHECKS = {
    "mesh_only_new": _mesh_only_new,
    "invalid_field_tags": _invalid_field_tags,
    "no_date_range": _no_date_range,
    "no_raise_for_status": _no_raise_for_status,
    "no_rate_limit": _no_rate_limit,
    "key_in_files": _key_in_files,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_QUERY: ("query construction", "query", "boolean", "field tag"),
        AREA_MESH: ("mesh", "subheading", "majr", "controlled vocabulary"),
        AREA_FILTERS: ("filters", "publication type", "date filter", "availability"),
        AREA_EUTILS: ("e-utilities", "eutilities", "esearch", "esummary", "efetch", "elink"),
        AREA_LOG: ("output discipline", "search log", "search string"),
        AREA_CHECKLIST: ("review checklist", "checklist", "rate limit", "raise_for_status"),
    }
    for area in (AREA_QUERY, AREA_MESH, AREA_FILTERS, AREA_EUTILS, AREA_LOG, AREA_CHECKLIST):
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
class ScientificDbPubmedDatabaseReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_scientific_db_pubmed_database_code(code: str) -> ScientificDbPubmedDatabaseReview:
    area = classify_pattern_area(code)
    return ScientificDbPubmedDatabaseReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: ScientificDbPubmedDatabaseReview) -> str:
    lines = ["# Scientific DB PubMed Database Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
