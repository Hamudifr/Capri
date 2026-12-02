"""Documentation Lookup patterns core (S487).

Deterministic, stdlib-only model of ECC's `documentation-lookup` skill:
fetching up-to-date library and framework docs via the Context7 MCP
(`resolve-library-id` and `query-docs`) instead of training data. The
adoptable deterministic core is the **classification, idiom selection,
anti-pattern detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> lookup area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (training-data reliance, query-docs without library id,
  no library selection, over-querying, secrets in query, stale docs);
* ``DocumentationLookupReview`` / ``review_documentation_lookup_code(code)``
  -> a deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_RESOLVE", "AREA_SELECT", "AREA_FETCH", "AREA_USE", "AREA_LIMIT",
    "AREA_SECURITY", "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "DocumentationLookupReview", "review_documentation_lookup_code",
    "format_review",
]

AREA_RESOLVE = "resolve_library_id"
AREA_SELECT = "select_best_match"
AREA_FETCH = "fetch_docs"
AREA_USE = "use_documentation"
AREA_LIMIT = "query_limits"
AREA_SECURITY = "secret_redaction"

PATTERN_AREAS: Dict[str, str] = {
    AREA_RESOLVE: "resolve-library-id to get a Context7-compatible library ID",
    AREA_SELECT: "Select best match by name, benchmark, reputation, version",
    AREA_FETCH: "query-docs to fetch documentation and snippets",
    AREA_USE: "Answer using fetched current information with citations",
    AREA_LIMIT: "Cap resolve/query-docs calls (max 3 per question)",
    AREA_SECURITY: "Redact secrets from queries before sending to Context7",
}

IDIOMS: Dict[str, str] = {
    AREA_RESOLVE: "Always call resolve-library-id first to obtain a valid library ID",
    AREA_SELECT: "Prefer exact name match, high benchmark, official source, version-specific ID",
    AREA_FETCH: "Call query-docs with the selected library ID and a specific question",
    AREA_USE: "Answer from fetched docs; cite library and version when it matters",
    AREA_LIMIT: "Do not call query-docs more than 3 times per question",
    AREA_SECURITY: "Redact API keys, passwords, tokens from any query sent to Context7",
}


def _training_data_reliance(code: str) -> bool:
    return bool(re.search(r"(?i)(librar|framework|api|docs)", code)) and bool(
        re.search(r"(?i)(training.?data|memory|from.?memory|guess)", code)
    ) and not bool(re.search(r"(?i)(context7|resolve.?library|query.?docs|fetch)", code))


def _no_library_id(code: str) -> bool:
    return bool(re.search(r"(?i)(query.?docs|fetch.?docs)", code)) and bool(
        re.search(r"(?i)(question|query)", code)
    ) and not bool(re.search(r"(?i)(library.?id|resolve.?library)", code))


def _no_library_selection(code: str) -> bool:
    return bool(re.search(r"(?i)(query.?docs|resolve.?library)", code)) and bool(
        re.search(r"(?i)(library|librar)", code)
    ) and not bool(re.search(r"(?i)(select|pick|benchmark|reputation|match)", code))


def _over_querying(code: str) -> bool:
    return bool(re.search(r"(?i)(query.?docs|resolve.?library|fetch)", code)) and bool(
        re.search(r"(?i)(loop|while|for|repeat|many)", code)
    ) and not bool(re.search(r"(?i)(max.?3|3.?times|limit|cap)", code))


def _secrets_in_query(code: str) -> bool:
    return bool(re.search(r"(?i)(query|resolve.?library|query.?docs|fetch)", code)) and bool(
        re.search(r"(?i)(api.?key|password|token|secret)", code)
    ) and not bool(re.search(r"(?i)(redact|sanitize|scrub)", code))


def _stale_docs(code: str) -> bool:
    return bool(re.search(r"(?i)(librar|framework|api|docs)", code)) and bool(
        re.search(r"(?i)(stale|old.?version|outdated|memory)", code)
    ) and not bool(re.search(r"(?i)(up.?to.?date|current|context7|live)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "training_data_reliance": "Answering library/API questions from training data, not live docs",
    "no_library_id": "Calling query-docs without a resolved library ID",
    "no_library_selection": "Fetching without selecting the best library match",
    "over_querying": "Calling resolve/query-docs beyond the per-question limit",
    "secrets_in_query": "Sending secrets to Context7 without redaction",
    "stale_docs": "Using stale or outdated documentation",
}
_ANTI_CHECKS = {
    "training_data_reliance": _training_data_reliance,
    "no_library_id": _no_library_id,
    "no_library_selection": _no_library_selection,
    "over_querying": _over_querying,
    "secrets_in_query": _secrets_in_query,
    "stale_docs": _stale_docs,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_RESOLVE: ("resolve library id", "resolve-library-id", "library id"),
        AREA_SELECT: ("select best match", "library selection", "benchmark score"),
        AREA_FETCH: ("fetch docs", "query-docs", "fetch documentation"),
        AREA_USE: ("use documentation", "answer using", "cite library"),
        AREA_LIMIT: ("query limit", "limit", "max 3", "call limit"),
        AREA_SECURITY: ("secret", "redact", "api key", "token"),
    }
    for area in (AREA_RESOLVE, AREA_SELECT, AREA_FETCH, AREA_USE, AREA_LIMIT, AREA_SECURITY):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_RESOLVE


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_RESOLVE])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


@dataclass(frozen=True)
class DocumentationLookupReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_documentation_lookup_code(code: str) -> DocumentationLookupReview:
    area = classify_pattern_area(code)
    return DocumentationLookupReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: DocumentationLookupReview) -> str:
    lines = ["# Documentation Lookup Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
