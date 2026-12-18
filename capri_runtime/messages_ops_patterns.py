"""Messages Ops patterns core (S530).

Deterministic, stdlib-only model of ECC's `messages-ops` skill:
finding and retrieving live messages in messaging platforms for daily
maintenance, with source evidence in every response. The adoptable
deterministic core is the **classification, idiom selection,
anti-pattern detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> messages area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (guessed content, no source, stale capture,
  auto-reply, snippet-only, missing dedup, missing resolution,
  no update);
* ``MessagesOpsReview`` / ``review_messages_ops_code(code)`` -> a
  deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_SEARCH", "AREA_EVIDENCE", "AREA_RETRIEVE", "AREA_RESOLVE", "AREA_FRESH", "AREA_ATTRIBUTION",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "MessagesOpsReview", "review_messages_ops_code", "format_review",
"messages_ops_patterns_live_search_decision", "messages_ops_patterns_source_evidence_decision", "messages_ops_patterns_retrieve_decision", "messages_ops_patterns_resolve_decision", "messages_ops_patterns_fresh_retrieval_decision", "messages_ops_patterns_attribution_decision", "messages_ops_patterns_anti_guessed_content_decision", "messages_ops_patterns_anti_no_source_decision", "messages_ops_patterns_anti_stale_capture_decision", "messages_ops_patterns_anti_auto_reply_decision", "messages_ops_patterns_anti_snippet_only_decision", "messages_ops_patterns_anti_missing_dedup_decision", "messages_ops_patterns_anti_missing_resolution_decision", "messages_ops_patterns_anti_no_update_decision", ]

AREA_SEARCH = "live_search"
AREA_EVIDENCE = "source_evidence"
AREA_RETRIEVE = "retrieve"
AREA_RESOLVE = "resolve"
AREA_FRESH = "fresh_retrieval"
AREA_ATTRIBUTION = "attribution"

PATTERN_AREAS: Dict[str, str] = {
    AREA_SEARCH: "Live search: search the live platform, never cached or stale copies",
    AREA_EVIDENCE: "Source evidence: include source, sender, timestamp, or a snippet in every response",
    AREA_RETRIEVE: "Retrieve: fetch the specific message content requested, not just metadata",
    AREA_RESOLVE: "Resolve: check the thread for a resolution before reporting unresolved",
    AREA_FRESH: "Fresh retrieval: re-retrieve before reporting; never present a stale capture",
    AREA_ATTRIBUTION: "Attribution: attribute actions with the account used and the trigger",
}

IDIOMS: Dict[str, str] = {
    AREA_SEARCH: "Search the live platform; never cached copies",
    AREA_EVIDENCE: "Include source, sender, timestamp, or snippet evidence",
    AREA_RETRIEVE: "Retrieve the specific requested content",
    AREA_RESOLVE: "Check the thread for resolution before reporting unresolved",
    AREA_FRESH: "Re-retrieve before reporting; never present stale captures",
    AREA_ATTRIBUTION: "Attribute actions with account and trigger",
}


def _guessed_content(code: str) -> bool:
    return bool(re.search(r"(?i)(message|retriev)", code)) and bool(
        re.search(r"(?i)(guess.*content|invent.*message|assume.*message)", code)
    ) and not bool(re.search(r"(?i)(retriev.*first|fetch.*message|read.*message)", code))


def _no_source(code: str) -> bool:
    return bool(re.search(r"(?i)(message|report)", code)) and bool(
        re.search(r"(?i)(no.*source|source.*omitted|no.*evidence)", code)
    ) and not bool(re.search(r"(?i)(source.*cited|source.*listed|evidence.*included)", code))


def _stale_capture(code: str) -> bool:
    return bool(re.search(r"(?i)(message|capture)", code)) and bool(
        re.search(r"(?i)(stale.*capture|cached.*copy|old.*capture)", code)
    ) and not bool(re.search(r"(?i)(live.*retriev|re.?retriev)", code))


def _auto_reply(code: str) -> bool:
    return bool(re.search(r"(?i)(message|thread)", code)) and bool(
        re.search(r"(?i)(auto.?reply|auto.?respond|reply.*without.*read)", code)
    ) and not bool(re.search(r"(?i)(read.*first|retriev.*before)", code))


def _snippet_only(code: str) -> bool:
    return bool(re.search(r"(?i)(retriev|message)", code)) and bool(
        re.search(r"(?i)(snippet.*only|metadata.*only|no.*content.*retriev)", code)
    ) and not bool(re.search(r"(?i)(full.*content|message.*content)", code))


def _missing_dedup(code: str) -> bool:
    return bool(re.search(r"(?i)(duplicate|thread)", code)) and bool(
        re.search(r"(?i)(missing.*dedup|no.*dedup|ignore.*duplicate)", code)
    ) and not bool(re.search(r"(?i)(dedup.*check|dedup.*apply)", code))


def _missing_resolution(code: str) -> bool:
    return bool(re.search(r"(?i)(resolve|unresolved)", code)) and bool(
        re.search(r"(?i)(missing.*resolution|no.*resolution.*check)", code)
    ) and not bool(re.search(r"(?i)(check.*resolution|resolution.*checked)", code))


def _no_update(code: str) -> bool:
    return bool(re.search(r"(?i)(message|thread)", code)) and bool(
        re.search(r"(?i)(no.*update|skip.*update|stale.*no.*update)", code)
    ) and not bool(re.search(r"(?i)(re.?retriev|fresh.*update)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "guessed_content": "Guessing or inventing message content",
    "no_source": "A response with no source evidence",
    "stale_capture": "Presenting stale or cached captures as live",
    "auto_reply": "Auto-replying without reading the message",
    "snippet_only": "Retrieving only a snippet or metadata instead of content",
    "missing_dedup": "Missing deduplication across threads",
    "missing_resolution": "Missing resolution check before reporting unresolved",
    "no_update": "Reporting without a fresh retrieval update",
}
_ANTI_CHECKS = {
    "guessed_content": _guessed_content,
    "no_source": _no_source,
    "stale_capture": _stale_capture,
    "auto_reply": _auto_reply,
    "snippet_only": _snippet_only,
    "missing_dedup": _missing_dedup,
    "missing_resolution": _missing_resolution,
    "no_update": _no_update,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_SEARCH: ("live search", "search the live", "never cached"),
        AREA_EVIDENCE: ("source evidence", "evidence", "snippet"),
        AREA_RETRIEVE: ("retrieve", "fetch", "specific message"),
        AREA_RESOLVE: ("resolve", "resolution", "unresolved"),
        AREA_FRESH: ("fresh retrieval", "re-retrieve", "stale"),
        AREA_ATTRIBUTION: ("attribution", "account used", "trigger"),
    }
    for area in (AREA_SEARCH, AREA_EVIDENCE, AREA_RETRIEVE, AREA_RESOLVE, AREA_FRESH, AREA_ATTRIBUTION):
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


def messages_ops_patterns_live_search_decision(ok: bool) -> dict:
    """Decide the live_search decision.

    Grounded in the messages_ops_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"live_search": bool, "reason": str}``.
    """
    if ok:
        return {"live_search": True, "reason": "Search the live platform; never cached copies"}
    return {"live_search": False, "reason": "the live_search idiom is not satisfied"}
def messages_ops_patterns_source_evidence_decision(ok: bool) -> dict:
    """Decide the source_evidence decision.

    Grounded in the messages_ops_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"source_evidence": bool, "reason": str}``.
    """
    if ok:
        return {"source_evidence": True, "reason": "Include source, sender, timestamp, or snippet evidence"}
    return {"source_evidence": False, "reason": "the source_evidence idiom is not satisfied"}
def messages_ops_patterns_retrieve_decision(ok: bool) -> dict:
    """Decide the retrieve decision.

    Grounded in the messages_ops_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"retrieve": bool, "reason": str}``.
    """
    if ok:
        return {"retrieve": True, "reason": "Retrieve the specific requested content"}
    return {"retrieve": False, "reason": "the retrieve idiom is not satisfied"}
def messages_ops_patterns_resolve_decision(ok: bool) -> dict:
    """Decide the resolve decision.

    Grounded in the messages_ops_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"resolve": bool, "reason": str}``.
    """
    if ok:
        return {"resolve": True, "reason": "Check the thread for resolution before reporting unresolved"}
    return {"resolve": False, "reason": "the resolve idiom is not satisfied"}
def messages_ops_patterns_fresh_retrieval_decision(ok: bool) -> dict:
    """Decide the fresh_retrieval decision.

    Grounded in the messages_ops_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"fresh_retrieval": bool, "reason": str}``.
    """
    if ok:
        return {"fresh_retrieval": True, "reason": "Re-retrieve before reporting; never present stale captures"}
    return {"fresh_retrieval": False, "reason": "the fresh_retrieval idiom is not satisfied"}
def messages_ops_patterns_attribution_decision(ok: bool) -> dict:
    """Decide the attribution decision.

    Grounded in the messages_ops_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"attribution": bool, "reason": str}``.
    """
    if ok:
        return {"attribution": True, "reason": "Attribute actions with account and trigger"}
    return {"attribution": False, "reason": "the attribution idiom is not satisfied"}
def messages_ops_patterns_anti_guessed_content_decision(clean: bool) -> dict:
    """Decide the messages_ops_patterns anti-guessed_content decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Guessing or inventing message content"}
    return {"clean": False, "reason": "anti-pattern present: Guessing or inventing message content"}
def messages_ops_patterns_anti_no_source_decision(clean: bool) -> dict:
    """Decide the messages_ops_patterns anti-no_source decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: A response with no source evidence"}
    return {"clean": False, "reason": "anti-pattern present: A response with no source evidence"}
def messages_ops_patterns_anti_stale_capture_decision(clean: bool) -> dict:
    """Decide the messages_ops_patterns anti-stale_capture decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Presenting stale or cached captures as live"}
    return {"clean": False, "reason": "anti-pattern present: Presenting stale or cached captures as live"}
def messages_ops_patterns_anti_auto_reply_decision(clean: bool) -> dict:
    """Decide the messages_ops_patterns anti-auto_reply decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Auto-replying without reading the message"}
    return {"clean": False, "reason": "anti-pattern present: Auto-replying without reading the message"}
def messages_ops_patterns_anti_snippet_only_decision(clean: bool) -> dict:
    """Decide the messages_ops_patterns anti-snippet_only decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Retrieving only a snippet or metadata instead of content"}
    return {"clean": False, "reason": "anti-pattern present: Retrieving only a snippet or metadata instead of content"}
def messages_ops_patterns_anti_missing_dedup_decision(clean: bool) -> dict:
    """Decide the messages_ops_patterns anti-missing_dedup decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Missing deduplication across threads"}
    return {"clean": False, "reason": "anti-pattern present: Missing deduplication across threads"}
def messages_ops_patterns_anti_missing_resolution_decision(clean: bool) -> dict:
    """Decide the messages_ops_patterns anti-missing_resolution decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Missing resolution check before reporting unresolved"}
    return {"clean": False, "reason": "anti-pattern present: Missing resolution check before reporting unresolved"}
def messages_ops_patterns_anti_no_update_decision(clean: bool) -> dict:
    """Decide the messages_ops_patterns anti-no_update decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Reporting without a fresh retrieval update"}
    return {"clean": False, "reason": "anti-pattern present: Reporting without a fresh retrieval update"}


@dataclass(frozen=True)
class MessagesOpsReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_messages_ops_code(code: str) -> MessagesOpsReview:
    area = classify_pattern_area(code)
    return MessagesOpsReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: MessagesOpsReview) -> str:
    lines = ["# Messages Ops Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
