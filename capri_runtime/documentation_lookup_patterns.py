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
"documentation_lookup_patterns_resolve_library_id_decision", "documentation_lookup_patterns_select_best_match_decision", "documentation_lookup_patterns_fetch_docs_decision", "documentation_lookup_patterns_use_documentation_decision", "documentation_lookup_patterns_query_limits_decision", "documentation_lookup_patterns_secret_redaction_decision", "documentation_lookup_patterns_anti_training_data_reliance_decision", "documentation_lookup_patterns_anti_no_library_id_decision", "documentation_lookup_patterns_anti_no_library_selection_decision", "documentation_lookup_patterns_anti_over_querying_decision", "documentation_lookup_patterns_anti_secrets_in_query_decision", "documentation_lookup_patterns_anti_stale_docs_decision", ]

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


def documentation_lookup_patterns_resolve_library_id_decision(ok: bool) -> dict:
    """Decide the resolve_library_id decision.

    Grounded in the documentation_lookup_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"resolve_library_id": bool, "reason": str}``.
    """
    if ok:
        return {"resolve_library_id": True, "reason": "Always call resolve-library-id first to obtain a valid library ID"}
    return {"resolve_library_id": False, "reason": "the resolve_library_id idiom is not satisfied"}
def documentation_lookup_patterns_select_best_match_decision(ok: bool) -> dict:
    """Decide the select_best_match decision.

    Grounded in the documentation_lookup_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"select_best_match": bool, "reason": str}``.
    """
    if ok:
        return {"select_best_match": True, "reason": "Prefer exact name match, high benchmark, official source, version-specific ID"}
    return {"select_best_match": False, "reason": "the select_best_match idiom is not satisfied"}
def documentation_lookup_patterns_fetch_docs_decision(ok: bool) -> dict:
    """Decide the fetch_docs decision.

    Grounded in the documentation_lookup_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"fetch_docs": bool, "reason": str}``.
    """
    if ok:
        return {"fetch_docs": True, "reason": "Call query-docs with the selected library ID and a specific question"}
    return {"fetch_docs": False, "reason": "the fetch_docs idiom is not satisfied"}
def documentation_lookup_patterns_use_documentation_decision(ok: bool) -> dict:
    """Decide the use_documentation decision.

    Grounded in the documentation_lookup_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"use_documentation": bool, "reason": str}``.
    """
    if ok:
        return {"use_documentation": True, "reason": "Answer from fetched docs; cite library and version when it matters"}
    return {"use_documentation": False, "reason": "the use_documentation idiom is not satisfied"}
def documentation_lookup_patterns_query_limits_decision(ok: bool) -> dict:
    """Decide the query_limits decision.

    Grounded in the documentation_lookup_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"query_limits": bool, "reason": str}``.
    """
    if ok:
        return {"query_limits": True, "reason": "Do not call query-docs more than 3 times per question"}
    return {"query_limits": False, "reason": "the query_limits idiom is not satisfied"}
def documentation_lookup_patterns_secret_redaction_decision(ok: bool) -> dict:
    """Decide the secret_redaction decision.

    Grounded in the documentation_lookup_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"secret_redaction": bool, "reason": str}``.
    """
    if ok:
        return {"secret_redaction": True, "reason": "Redact API keys, passwords, tokens from any query sent to Context7"}
    return {"secret_redaction": False, "reason": "the secret_redaction idiom is not satisfied"}
def documentation_lookup_patterns_anti_training_data_reliance_decision(clean: bool) -> dict:
    """Decide the documentation_lookup_patterns anti-training_data_reliance decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Answering library/API questions from training data, not live docs"}
    return {"clean": False, "reason": "anti-pattern present: Answering library/API questions from training data, not live docs"}
def documentation_lookup_patterns_anti_no_library_id_decision(clean: bool) -> dict:
    """Decide the documentation_lookup_patterns anti-no_library_id decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Calling query-docs without a resolved library ID"}
    return {"clean": False, "reason": "anti-pattern present: Calling query-docs without a resolved library ID"}
def documentation_lookup_patterns_anti_no_library_selection_decision(clean: bool) -> dict:
    """Decide the documentation_lookup_patterns anti-no_library_selection decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Fetching without selecting the best library match"}
    return {"clean": False, "reason": "anti-pattern present: Fetching without selecting the best library match"}
def documentation_lookup_patterns_anti_over_querying_decision(clean: bool) -> dict:
    """Decide the documentation_lookup_patterns anti-over_querying decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Calling resolve/query-docs beyond the per-question limit"}
    return {"clean": False, "reason": "anti-pattern present: Calling resolve/query-docs beyond the per-question limit"}
def documentation_lookup_patterns_anti_secrets_in_query_decision(clean: bool) -> dict:
    """Decide the documentation_lookup_patterns anti-secrets_in_query decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Sending secrets to Context7 without redaction"}
    return {"clean": False, "reason": "anti-pattern present: Sending secrets to Context7 without redaction"}
def documentation_lookup_patterns_anti_stale_docs_decision(clean: bool) -> dict:
    """Decide the documentation_lookup_patterns anti-stale_docs decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Using stale or outdated documentation"}
    return {"clean": False, "reason": "anti-pattern present: Using stale or outdated documentation"}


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
