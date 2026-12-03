"""Scientific DB OpenAlex patterns core (S545).

Deterministic, stdlib-only model of ECC's `scientific-db-openalex-database`
skill: OpenAlex REST API workflows for cross-disciplinary literature
search, DOI/PMID lookup, open-access links, citation counts, and
reproducible search logs. The adoptable deterministic core is the
**classification, idiom selection, anti-pattern detection, and
review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> openalex area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (rank by cited_by without checking, quote inverted
  index raw, missing DOI = missing work, hardcode API key);
* ``ScientificDbOpenalexDatabaseReview`` /
  ``review_scientific_db_openalex_database_code(code)`` -> a
  deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_ACCESS", "AREA_SEARCH", "AREA_LOOKUP", "AREA_ABSTRACT", "AREA_LOG", "AREA_CHECKLIST",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "ScientificDbOpenalexDatabaseReview", "review_scientific_db_openalex_database_code", "format_review",
]

AREA_ACCESS = "access"
AREA_SEARCH = "searching_works"
AREA_LOOKUP = "looking_up_work"
AREA_ABSTRACT = "abstracts"
AREA_LOG = "output_discipline"
AREA_CHECKLIST = "review_checklist"

PATTERN_AREAS: Dict[str, str] = {
    AREA_ACCESS: "Access: base URL, free key in env, bearer header, no key in URLs or logs",
    AREA_SEARCH: "Searching works: search= terms, filter= pairs, sort, per_page, select fields",
    AREA_LOOKUP: "Looking up a work: by DOI, OpenAlex ID, or PMID; URL-encode the DOI",
    AREA_ABSTRACT: "Abstracts: rebuild abstract_inverted_index into text before reading",
    AREA_LOG: "Output discipline: record URL, date, count, and exported IDs per search pass",
    AREA_CHECKLIST: "Review checklist: filters comma-separated, explicit range, log detail, env key, 404 handling",
}

IDIOMS: Dict[str, str] = {
    AREA_ACCESS: "Read the API key from the environment; never hardcode it",
    AREA_SEARCH: "Search with search= terms and comma-separated filter= pairs",
    AREA_LOOKUP: "Look up works by DOI, OpenAlex ID, or PMID with URL-encoded DOIs",
    AREA_ABSTRACT: "Rebuild abstract_inverted_index into text before reading or quoting",
    AREA_LOG: "Record the URL, date, count, and exported IDs for each search pass",
    AREA_CHECKLIST: "Verify filters, range, log detail, env key, and 404 handling",
}


def _rank_cited_no_check(code: str) -> bool:
    return bool(re.search(r"(?i)(sort|cited_by)", code)) and bool(
        re.search(r"(?i)(sort.*cited_by.*without.*checking|rank.*by.*cited_by.*no.*check|cited_by.*desc.*without.*title)", code)
    ) and not bool(re.search(r"(?i)(check.*titles|read.*top.*results|sort.*by.*relevance)", code))


def _quote_inverted_raw(code: str) -> bool:
    return bool(re.search(r"(?i)(inverted|abstract)", code)) and bool(
        re.search(r"(?i)(quote.*inverted.*raw|inverted.*index.*raw|quote.*inverted.*without.*rebuild)", code)
    ) and not bool(re.search(r"(?i)(rebuild.*abstract|rebuild.*inverted)", code))


def _missing_doi_missing_work(code: str) -> bool:
    return bool(re.search(r"(?i)(doi|work)", code)) and bool(
        re.search(r"(?i)(missing.*doi.*means.*missing.*work|no.*doi.*no.*work|doi.*missing.*=.*missing.*work)", code)
    ) and not bool(re.search(r"(?i)(many.*works.*no.*doi|doi.*not.*required|books.*no.*doi)", code))


def _hardcode_api_key(code: str) -> bool:
    return bool(re.search(r"(?i)(api.*key|key)", code)) and bool(
        re.search(r"(?i)(hardcode.*api.*key|hard.?code.*key|inline.*api.*key.*script)", code)
    ) and not bool(re.search(r"(?i)(env.*api.*key|api.*key.*from.*env|environment.*key)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "rank_cited_no_check": "Ranking a broad search by cited_by_count without checking titles",
    "quote_inverted_raw": "Quoting abstract_inverted_index raw instead of rebuilding the text",
    "missing_doi_missing_work": "Treating a missing DOI as a missing work",
    "hardcode_api_key": "Hard-coding an API key in scripts or notebooks",
}
_ANTI_CHECKS = {
    "rank_cited_no_check": _rank_cited_no_check,
    "quote_inverted_raw": _quote_inverted_raw,
    "missing_doi_missing_work": _missing_doi_missing_work,
    "hardcode_api_key": _hardcode_api_key,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_ACCESS: ("access", "base url", "api key", "bearer", "authorization"),
        AREA_SEARCH: ("searching works", "search", "filter", "sort", "per_page"),
        AREA_LOOKUP: ("looking up", "lookup", "doi", "openalex id", "pmid"),
        AREA_ABSTRACT: ("abstracts", "abstract", "inverted index"),
        AREA_LOG: ("output discipline", "search log", "log", "results count"),
        AREA_CHECKLIST: ("review checklist", "checklist", "404", "filters comma"),
    }
    for area in (AREA_ACCESS, AREA_SEARCH, AREA_LOOKUP, AREA_ABSTRACT, AREA_LOG, AREA_CHECKLIST):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_ACCESS


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_ACCESS])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


@dataclass(frozen=True)
class ScientificDbOpenalexDatabaseReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_scientific_db_openalex_database_code(code: str) -> ScientificDbOpenalexDatabaseReview:
    area = classify_pattern_area(code)
    return ScientificDbOpenalexDatabaseReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: ScientificDbOpenalexDatabaseReview) -> str:
    lines = ["# Scientific DB OpenAlex Database Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
