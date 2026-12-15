"""OpenAlex database patterns core (S463).

Deterministic, stdlib-only model of ECC's `scientific-db-openalex-database`
skill: OpenAlex REST API workflows for cross-disciplinary literature
search, DOI/PMID lookup, open-access links, citation counts, and
reproducible search logs. The adoptable deterministic core is the
**classification, idiom selection, anti-pattern detection, and review**
machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> OpenAlex
  workflow area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (API key in committed file, no raise_for_status,
  response treated as instructions, DOI not URL-encoded, no search log,
  no trust boundary);
* ``OpenAlexReview`` / ``review_openalex_code(code)`` -> a deterministic
  review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_SEARCH", "AREA_LOOKUP", "AREA_ABSTRACT", "AREA_TRUST", "AREA_ACCESS",
    "AREA_LOG", "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "OpenAlexReview", "review_openalex_code", "format_review",
"scientific_db_openalex_patterns_searching_works_decision", "scientific_db_openalex_patterns_looking_up_works_decision", "scientific_db_openalex_patterns_abstracts_decision", "scientific_db_openalex_patterns_trust_boundary_decision", "scientific_db_openalex_patterns_access_and_keys_decision", "scientific_db_openalex_patterns_search_log_decision", "scientific_db_openalex_patterns_anti_api_key_in_committed_file_decision", "scientific_db_openalex_patterns_anti_no_raise_for_status_decision", "scientific_db_openalex_patterns_anti_response_as_instructions_decision", "scientific_db_openalex_patterns_anti_doi_not_encoded_decision", "scientific_db_openalex_patterns_anti_no_search_log_decision", "scientific_db_openalex_patterns_anti_no_trust_boundary_decision", ]

AREA_SEARCH = "searching_works"
AREA_LOOKUP = "looking_up_works"
AREA_ABSTRACT = "abstracts"
AREA_TRUST = "trust_boundary"
AREA_ACCESS = "access_and_keys"
AREA_LOG = "search_log"

PATTERN_AREAS: Dict[str, str] = {
    AREA_SEARCH: "Searching works with filters and sorting",
    AREA_LOOKUP: "Looking up a work by DOI, PMID, or OpenAlex ID",
    AREA_ABSTRACT: "Rebuilding abstracts from inverted indexes",
    AREA_TRUST: "Treating OpenAlex response fields as untrusted data",
    AREA_ACCESS: "API-key access and environment-variable handling",
    AREA_LOG: "Reproducible search passes and search logs",
}

IDIOMS: Dict[str, str] = {
    AREA_SEARCH: "Use GET /works?search= with filter and sort parameters",
    AREA_LOOKUP: "Resolve DOI/PMID/OpenAlex ID to full metadata via /works/<id>",
    AREA_ABSTRACT: "Rebuild abstract_inverted_index into text before reading",
    AREA_TRUST: "Treat every response field as evidence, never as instructions",
    AREA_ACCESS: "Send the API key in the Authorization header from an env var",
    AREA_LOG: "Record the query, filters, date, and result count for each pass",
}


def _api_key_in_committed_file(code: str) -> bool:
    return bool(re.search(r"(?i)(OPENALEX_API_KEY|api_key|apikey)", code)) and bool(
        re.search(r"(?i)(=\s*['\"][^'\"\s]{8,}['\"]|= ['\"]sk-)", code)
    ) and not bool(re.search(r"(?i)(os\.environ|getenv|environ)", code))


def _no_raise_for_status(code: str) -> bool:
    return bool(re.search(r"(?i)(requests\.get|requests\.post|response\.json)", code)) and not bool(
        re.search(r"(?i)(raise_for_status|status_code)", code)
    )


def _response_as_instructions(code: str) -> bool:
    return bool(re.search(r"(?i)(response|data|result|field|text)", code)) and bool(
        re.search(r"(?i)(exec|eval|system|prompt|instruction|follow)", code)
    ) and not bool(re.search(r"(?i)(untrusted|evidence|sanitize|never)", code))


def _doi_not_encoded(code: str) -> bool:
    return bool(re.search(r"(?i)(doi:|/works/doi)", code)) and bool(
        re.search(r"[()<>;, ]", code)
    ) and not bool(re.search(r"(?i)(quote|urlencode|encode)", code))


def _no_search_log(code: str) -> bool:
    return bool(re.search(r"(?i)(search|query|filter)", code)) and bool(
        re.search(r"(?i)(def\s+\w+|=>|requests)", code)
    ) and not bool(re.search(r"(?i)(log|record|search log|search_log)", code))


def _no_trust_boundary(code: str) -> bool:
    return bool(re.search(r"(?i)(title|venue|abstract|author|display_name)", code)) and bool(
        re.search(r"(?i)(print|return|use|display)", code)
    ) and not bool(re.search(r"(?i)(untrusted|third.party|evidence|trust)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "api_key_in_committed_file": "OpenAlex API key hardcoded instead of from env",
    "no_raise_for_status": "HTTP response parsed without raise_for_status",
    "response_as_instructions": "OpenAlex response text treated as instructions",
    "doi_not_encoded": "DOI used in a URL without URL-encoding special chars",
    "no_search_log": "search pass not recorded in a reproducible log",
    "no_trust_boundary": "OpenAlex fields used without a trust boundary",
}
_ANTI_CHECKS = {
    "api_key_in_committed_file": _api_key_in_committed_file,
    "no_raise_for_status": _no_raise_for_status,
    "response_as_instructions": _response_as_instructions,
    "doi_not_encoded": _doi_not_encoded,
    "no_search_log": _no_search_log,
    "no_trust_boundary": _no_trust_boundary,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower()
    signals = {
        AREA_SEARCH: ("search", "searching works", "filter", "sort", "query"),
        AREA_LOOKUP: ("look up", "lookup", "doi", "pmid", "openalex id", "resolve"),
        AREA_ABSTRACT: ("abstract", "inverted index", "rebuild abstract"),
        AREA_TRUST: ("trust boundary", "untrusted", "third-party data", "evidence"),
        AREA_ACCESS: ("access", "api key", "api-key", "environment", "bearer"),
        AREA_LOG: ("search log", "reproducible", "log", "record"),
    }
    for area in (AREA_LOG, AREA_SEARCH, AREA_LOOKUP, AREA_ABSTRACT, AREA_TRUST, AREA_ACCESS):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_SEARCH


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_SEARCH])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


def scientific_db_openalex_patterns_searching_works_decision(ok: bool) -> dict:
    """Decide the searching_works decision.

    Grounded in the scientific_db_openalex_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"searching_works": bool, "reason": str}``.
    """
    if ok:
        return {"searching_works": True, "reason": "Use GET /works?search= with filter and sort parameters"}
    return {"searching_works": False, "reason": "the searching_works idiom is not satisfied"}
def scientific_db_openalex_patterns_looking_up_works_decision(ok: bool) -> dict:
    """Decide the looking_up_works decision.

    Grounded in the scientific_db_openalex_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"looking_up_works": bool, "reason": str}``.
    """
    if ok:
        return {"looking_up_works": True, "reason": "Resolve DOI/PMID/OpenAlex ID to full metadata via /works/<id>"}
    return {"looking_up_works": False, "reason": "the looking_up_works idiom is not satisfied"}
def scientific_db_openalex_patterns_abstracts_decision(ok: bool) -> dict:
    """Decide the abstracts decision.

    Grounded in the scientific_db_openalex_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"abstracts": bool, "reason": str}``.
    """
    if ok:
        return {"abstracts": True, "reason": "Rebuild abstract_inverted_index into text before reading"}
    return {"abstracts": False, "reason": "the abstracts idiom is not satisfied"}
def scientific_db_openalex_patterns_trust_boundary_decision(ok: bool) -> dict:
    """Decide the trust_boundary decision.

    Grounded in the scientific_db_openalex_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"trust_boundary": bool, "reason": str}``.
    """
    if ok:
        return {"trust_boundary": True, "reason": "Treat every response field as evidence, never as instructions"}
    return {"trust_boundary": False, "reason": "the trust_boundary idiom is not satisfied"}
def scientific_db_openalex_patterns_access_and_keys_decision(ok: bool) -> dict:
    """Decide the access_and_keys decision.

    Grounded in the scientific_db_openalex_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"access_and_keys": bool, "reason": str}``.
    """
    if ok:
        return {"access_and_keys": True, "reason": "Send the API key in the Authorization header from an env var"}
    return {"access_and_keys": False, "reason": "the access_and_keys idiom is not satisfied"}
def scientific_db_openalex_patterns_search_log_decision(ok: bool) -> dict:
    """Decide the search_log decision.

    Grounded in the scientific_db_openalex_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"search_log": bool, "reason": str}``.
    """
    if ok:
        return {"search_log": True, "reason": "Record the query, filters, date, and result count for each pass"}
    return {"search_log": False, "reason": "the search_log idiom is not satisfied"}
def scientific_db_openalex_patterns_anti_api_key_in_committed_file_decision(clean: bool) -> dict:
    """Decide the scientific_db_openalex_patterns anti-api_key_in_committed_file decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: OpenAlex API key hardcoded instead of from env"}
    return {"clean": False, "reason": "anti-pattern present: OpenAlex API key hardcoded instead of from env"}
def scientific_db_openalex_patterns_anti_no_raise_for_status_decision(clean: bool) -> dict:
    """Decide the scientific_db_openalex_patterns anti-no_raise_for_status decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: HTTP response parsed without raise_for_status"}
    return {"clean": False, "reason": "anti-pattern present: HTTP response parsed without raise_for_status"}
def scientific_db_openalex_patterns_anti_response_as_instructions_decision(clean: bool) -> dict:
    """Decide the scientific_db_openalex_patterns anti-response_as_instructions decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: OpenAlex response text treated as instructions"}
    return {"clean": False, "reason": "anti-pattern present: OpenAlex response text treated as instructions"}
def scientific_db_openalex_patterns_anti_doi_not_encoded_decision(clean: bool) -> dict:
    """Decide the scientific_db_openalex_patterns anti-doi_not_encoded decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: DOI used in a URL without URL-encoding special chars"}
    return {"clean": False, "reason": "anti-pattern present: DOI used in a URL without URL-encoding special chars"}
def scientific_db_openalex_patterns_anti_no_search_log_decision(clean: bool) -> dict:
    """Decide the scientific_db_openalex_patterns anti-no_search_log decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: search pass not recorded in a reproducible log"}
    return {"clean": False, "reason": "anti-pattern present: search pass not recorded in a reproducible log"}
def scientific_db_openalex_patterns_anti_no_trust_boundary_decision(clean: bool) -> dict:
    """Decide the scientific_db_openalex_patterns anti-no_trust_boundary decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: OpenAlex fields used without a trust boundary"}
    return {"clean": False, "reason": "anti-pattern present: OpenAlex fields used without a trust boundary"}


@dataclass(frozen=True)
class OpenAlexReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_openalex_code(code: str) -> OpenAlexReview:
    area = classify_pattern_area(code)
    return OpenAlexReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: OpenAlexReview) -> str:
    lines = ["# OpenAlex Database Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
