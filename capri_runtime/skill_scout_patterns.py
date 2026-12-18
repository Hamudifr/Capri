"""Skill Scout patterns core (S534).

Deterministic, stdlib-only model of ECC's `skill-scout` skill:
searching before creating a new skill — finding existing skills,
memory entries, and AGENTS/CLAUDE guidance that already cover the
requested capability, then ranking candidates in a table. The
adoptable deterministic core is the **classification, idiom
selection, anti-pattern detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> scout area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (create first, skip local sources, no ranking,
  vague match, ignore overlap, no coverage check, over-create,
  no justification);
* ``SkillScoutReview`` / ``review_skill_scout_code(code)`` -> a
  deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_SEARCH", "AREA_SOURCES", "AREA_RANK", "AREA_MATCH", "AREA_OVERLAP", "AREA_DECIDE",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "SkillScoutReview", "review_skill_scout_code", "format_review",
"skill_scout_patterns_search_first_decision", "skill_scout_patterns_sources_decision", "skill_scout_patterns_ranking_decision", "skill_scout_patterns_matching_decision", "skill_scout_patterns_overlap_decision", "skill_scout_patterns_decision_decision", "skill_scout_patterns_anti_create_first_decision", "skill_scout_patterns_anti_skip_local_sources_decision", "skill_scout_patterns_anti_no_ranking_decision", "skill_scout_patterns_anti_vague_match_decision", "skill_scout_patterns_anti_ignore_overlap_decision", "skill_scout_patterns_anti_no_coverage_check_decision", "skill_scout_patterns_anti_over_create_decision", "skill_scout_patterns_anti_no_justification_decision", ]

AREA_SEARCH = "search_first"
AREA_SOURCES = "sources"
AREA_RANK = "ranking"
AREA_MATCH = "matching"
AREA_OVERLAP = "overlap"
AREA_DECIDE = "decision"

PATTERN_AREAS: Dict[str, str] = {
    AREA_SEARCH: "Search first: search before creating; never create before searching",
    AREA_SOURCES: "Sources: skills directory, MEMORY.md, CLAUDE.md, AGENTS.md, project docs",
    AREA_RANK: "Ranking: candidate table with coverage, fit, and overlap per candidate",
    AREA_MATCH: "Matching: the search targets the capability requested, not a vague term",
    AREA_OVERLAP: "Overlap: identify exactly what the request adds beyond existing coverage",
    AREA_DECIDE: "Decision: reuse, extend, or create — with the justification stated",
}

IDIOMS: Dict[str, str] = {
    AREA_SEARCH: "Search before creating; never create before searching",
    AREA_SOURCES: "Search skills, memory, and project guidance before anything else",
    AREA_RANK: "Rank candidates in a table with coverage, fit, and overlap",
    AREA_MATCH: "Search the capability requested, not a vague term",
    AREA_OVERLAP: "Identify exactly what the request adds beyond existing coverage",
    AREA_DECIDE: "Decide reuse, extend, or create — and state the justification",
}


def _create_first(code: str) -> bool:
    return bool(re.search(r"(?i)(skill|create)", code)) and bool(
        re.search(r"(?i)(create.*first|skip.*search.*create|no.*search.*before.*create)", code)
    ) and not bool(re.search(r"(?i)(search.*first.*then.*create|searched.*before.*creating|search.*performed.*first)", code))


def _skip_local_sources(code: str) -> bool:
    return bool(re.search(r"(?i)(skill|memory)", code)) and bool(
        re.search(r"(?i)(skip.*local.*source|no.*skills.*dir|ignore.*memory.md)", code)
    ) and not bool(re.search(r"(?i)(skills.*directory|memory.md|project.*docs)", code))


def _no_ranking(code: str) -> bool:
    return bool(re.search(r"(?i)(candidate|search)", code)) and bool(
        re.search(r"(?i)(no.*ranking|ranking.*omitted|unranked.*list)", code)
    ) and not bool(re.search(r"(?i)(rank.*table|ranking.*table)", code))


def _vague_match(code: str) -> bool:
    return bool(re.search(r"(?i)(search|match)", code)) and bool(
        re.search(r"(?i)(vague.*match|vague.*term|match.*by.*vague)", code)
    ) and not bool(re.search(r"(?i)(target.*capability|specific.*term)", code))


def _ignore_overlap(code: str) -> bool:
    return bool(re.search(r"(?i)(overlap|coverage)", code)) and bool(
        re.search(r"(?i)(ignore.*overlap|no.*overlap.*check|overlap.*omitted)", code)
    ) and not bool(re.search(r"(?i)(overlap.*identified|overlap.*checked)", code))


def _no_coverage_check(code: str) -> bool:
    return bool(re.search(r"(?i)(coverage|request)", code)) and bool(
        re.search(r"(?i)(no.*coverage.*check|coverage.*omitted|skip.*coverage)", code)
    ) and not bool(re.search(r"(?i)(coverage.*checked|coverage.*assessed)", code))


def _over_create(code: str) -> bool:
    return bool(re.search(r"(?i)(skill|create)", code)) and bool(
        re.search(r"(?i)(over.?create|create.*instead.*of.*extend|new.*skill.*regardless)", code)
    ) and not bool(re.search(r"(?i)(reuse.*or.*extend|extend.*existing)", code))


def _no_justification(code: str) -> bool:
    return bool(re.search(r"(?i)(decision|reuse|create)", code)) and bool(
        re.search(r"(?i)(no.*justification|justification.*omitted|decision.*unstated)", code)
    ) and not bool(re.search(r"(?i)(justification.*stated|stated.*justification)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "create_first": "Creating a skill before searching for existing coverage",
    "skip_local_sources": "Skipping the skills directory, MEMORY.md, or project guidance",
    "no_ranking": "A candidate list with no ranking table",
    "vague_match": "Searching by a vague term instead of the requested capability",
    "ignore_overlap": "Ignoring overlap between candidates and the request",
    "no_coverage_check": "Skipping the coverage check against existing content",
    "over_create": "Creating a new skill instead of extending an existing one",
    "no_justification": "A reuse/create decision without stated justification",
}
_ANTI_CHECKS = {
    "create_first": _create_first,
    "skip_local_sources": _skip_local_sources,
    "no_ranking": _no_ranking,
    "vague_match": _vague_match,
    "ignore_overlap": _ignore_overlap,
    "no_coverage_check": _no_coverage_check,
    "over_create": _over_create,
    "no_justification": _no_justification,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_SEARCH: ("search first", "search before creating", "never create before"),
        AREA_SOURCES: ("sources", "skills directory", "memory.md", "project docs"),
        AREA_RANK: ("ranking", "candidate table", "rank", "table"),
        AREA_MATCH: ("matching", "match", "capability requested"),
        AREA_OVERLAP: ("overlap", "adds beyond", "existing coverage"),
        AREA_DECIDE: ("decision", "reuse", "extend", "create", "justification"),
    }
    for area in (AREA_SEARCH, AREA_SOURCES, AREA_RANK, AREA_MATCH, AREA_OVERLAP, AREA_DECIDE):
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


def skill_scout_patterns_search_first_decision(ok: bool) -> dict:
    """Decide the search_first decision.

    Grounded in the skill_scout_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"search_first": bool, "reason": str}``.
    """
    if ok:
        return {"search_first": True, "reason": "Search before creating; never create before searching"}
    return {"search_first": False, "reason": "the search_first idiom is not satisfied"}
def skill_scout_patterns_sources_decision(ok: bool) -> dict:
    """Decide the sources decision.

    Grounded in the skill_scout_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"sources": bool, "reason": str}``.
    """
    if ok:
        return {"sources": True, "reason": "Search skills, memory, and project guidance before anything else"}
    return {"sources": False, "reason": "the sources idiom is not satisfied"}
def skill_scout_patterns_ranking_decision(ok: bool) -> dict:
    """Decide the ranking decision.

    Grounded in the skill_scout_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"ranking": bool, "reason": str}``.
    """
    if ok:
        return {"ranking": True, "reason": "Rank candidates in a table with coverage, fit, and overlap"}
    return {"ranking": False, "reason": "the ranking idiom is not satisfied"}
def skill_scout_patterns_matching_decision(ok: bool) -> dict:
    """Decide the matching decision.

    Grounded in the skill_scout_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"matching": bool, "reason": str}``.
    """
    if ok:
        return {"matching": True, "reason": "Search the capability requested, not a vague term"}
    return {"matching": False, "reason": "the matching idiom is not satisfied"}
def skill_scout_patterns_overlap_decision(ok: bool) -> dict:
    """Decide the overlap decision.

    Grounded in the skill_scout_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"overlap": bool, "reason": str}``.
    """
    if ok:
        return {"overlap": True, "reason": "Identify exactly what the request adds beyond existing coverage"}
    return {"overlap": False, "reason": "the overlap idiom is not satisfied"}
def skill_scout_patterns_decision_decision(ok: bool) -> dict:
    """Decide the decision decision.

    Grounded in the skill_scout_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"decision": bool, "reason": str}``.
    """
    if ok:
        return {"decision": True, "reason": "Decide reuse, extend, or create \u2014 and state the justification"}
    return {"decision": False, "reason": "the decision idiom is not satisfied"}
def skill_scout_patterns_anti_create_first_decision(clean: bool) -> dict:
    """Decide the skill_scout_patterns anti-create_first decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Creating a skill before searching for existing coverage"}
    return {"clean": False, "reason": "anti-pattern present: Creating a skill before searching for existing coverage"}
def skill_scout_patterns_anti_skip_local_sources_decision(clean: bool) -> dict:
    """Decide the skill_scout_patterns anti-skip_local_sources decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Skipping the skills directory, MEMORY.md, or project guidance"}
    return {"clean": False, "reason": "anti-pattern present: Skipping the skills directory, MEMORY.md, or project guidance"}
def skill_scout_patterns_anti_no_ranking_decision(clean: bool) -> dict:
    """Decide the skill_scout_patterns anti-no_ranking decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: A candidate list with no ranking table"}
    return {"clean": False, "reason": "anti-pattern present: A candidate list with no ranking table"}
def skill_scout_patterns_anti_vague_match_decision(clean: bool) -> dict:
    """Decide the skill_scout_patterns anti-vague_match decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Searching by a vague term instead of the requested capability"}
    return {"clean": False, "reason": "anti-pattern present: Searching by a vague term instead of the requested capability"}
def skill_scout_patterns_anti_ignore_overlap_decision(clean: bool) -> dict:
    """Decide the skill_scout_patterns anti-ignore_overlap decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Ignoring overlap between candidates and the request"}
    return {"clean": False, "reason": "anti-pattern present: Ignoring overlap between candidates and the request"}
def skill_scout_patterns_anti_no_coverage_check_decision(clean: bool) -> dict:
    """Decide the skill_scout_patterns anti-no_coverage_check decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Skipping the coverage check against existing content"}
    return {"clean": False, "reason": "anti-pattern present: Skipping the coverage check against existing content"}
def skill_scout_patterns_anti_over_create_decision(clean: bool) -> dict:
    """Decide the skill_scout_patterns anti-over_create decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Creating a new skill instead of extending an existing one"}
    return {"clean": False, "reason": "anti-pattern present: Creating a new skill instead of extending an existing one"}
def skill_scout_patterns_anti_no_justification_decision(clean: bool) -> dict:
    """Decide the skill_scout_patterns anti-no_justification decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: A reuse/create decision without stated justification"}
    return {"clean": False, "reason": "anti-pattern present: A reuse/create decision without stated justification"}


@dataclass(frozen=True)
class SkillScoutReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_skill_scout_code(code: str) -> SkillScoutReview:
    area = classify_pattern_area(code)
    return SkillScoutReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: SkillScoutReview) -> str:
    lines = ["# Skill Scout Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
