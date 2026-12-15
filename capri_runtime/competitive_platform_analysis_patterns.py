"""Competitive Platform Analysis patterns core (S574).

Deterministic, stdlib-only model of ECC's
`competitive-platform-analysis` skill: the first step of the
competitive pipeline — identifying, categorising, and score-filtering
a competitor set before benchmarking begins. Decides who counts as a
competitor, which tier they belong to, and which sources to mine.
The adoptable deterministic core is the **classification, idiom
selection, anti-pattern detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> competitive area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (no positioning brief, exhaustive census, niche
  buckets instead of axes, single-source profiling, tier weights
  ignored);
* ``CompetitivePlatformAnalysisReview`` /
  ``review_competitive_platform_analysis_code(code)`` -> a
  deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_BRIEF", "AREA_SELECT", "AREA_TAXONOMY", "AREA_SOURCES", "AREA_TIERS", "AREA_PRUNE",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "CompetitivePlatformAnalysisReview", "review_competitive_platform_analysis_code", "format_review",
"competitive_platform_analysis_patterns_positioning_brief_decision", "competitive_platform_analysis_patterns_set_selection_decision", "competitive_platform_analysis_patterns_player_taxonomy_decision", "competitive_platform_analysis_patterns_source_mining_decision", "competitive_platform_analysis_patterns_tier_assignment_decision", "competitive_platform_analysis_patterns_pruning_filter_decision", "competitive_platform_analysis_patterns_anti_no_positioning_brief_decision", "competitive_platform_analysis_patterns_anti_exhaustive_census_decision", "competitive_platform_analysis_patterns_anti_niche_buckets_decision", "competitive_platform_analysis_patterns_anti_single_source_profiling_decision", "competitive_platform_analysis_patterns_anti_tier_weights_ignored_decision", "competitive_platform_analysis_patterns_anti_no_pruning_decision", ]

AREA_BRIEF = "positioning_brief"
AREA_SELECT = "set_selection"
AREA_TAXONOMY = "player_taxonomy"
AREA_SOURCES = "source_mining"
AREA_TIERS = "tier_assignment"
AREA_PRUNE = "pruning_filter"

PATTERN_AREAS: Dict[str, str] = {
    AREA_BRIEF: "Positioning brief: identity, offer, target clients, differentiator, strategic tension",
    AREA_SELECT: "Set selection: size/model, niche, geography, pricing, portfolio style selection criteria",
    AREA_TAXONOMY: "Player taxonomy: positioning stance, specialization, and other generic axes",
    AREA_SOURCES: "Source mining: decide which sources to mine for each competitor",
    AREA_TIERS: "Tier assignment: Direct, Adjacent, Aspirational classification",
    AREA_PRUNE: "Pruning filter: score-filter to a defensible, decision-relevant set",
}

IDIOMS: Dict[str, str] = {
    AREA_BRIEF: "Establish the client positioning brief before scoping any competitor",
    AREA_SELECT: "Select candidates on size, niche, geography, and pricing axes",
    AREA_TAXONOMY: "Sort players along generic axes before pruning",
    AREA_SOURCES: "Mine sources matched to each competitor's public surface",
    AREA_TIERS: "Assign tiers by contested position, not by size alone",
    AREA_PRUNE: "Prune to a decision-relevant set, not an exhaustive census",
}


def _no_positioning_brief(code: str) -> bool:
    return bool(re.search(r"(?i)(brief|positioning|competitor)", code)) and bool(
        re.search(r"(?i)(no.*positioning.*brief|brief.*skipped|scope.*without.*brief)", code)
    ) and not bool(re.search(r"(?i)(brief.*established|positioning.*brief.*confirmed)", code))


def _exhaustive_census(code: str) -> bool:
    return bool(re.search(r"(?i)(competitor|set|census)", code)) and bool(
        re.search(r"(?i)(exhaustive.*census|all.*competitors.*included|census.*instead.*decision.*set)", code)
    ) and not bool(re.search(r"(?i)(defensible.*set|pruned.*set|decision.*relevant)", code))


def _niche_buckets(code: str) -> bool:
    return bool(re.search(r"(?i)(taxonomy|axes|bucket)", code)) and bool(
        re.search(r"(?i)(niche.*buckets.*instead.*axes|niche.*buckets.*only|taxonomy.*niche.*buckets)", code)
    ) and not bool(re.search(r"(?i)(generic.*axes|axes.*applied)", code))


def _single_source_profiling(code: str) -> bool:
    return bool(re.search(r"(?i)(source|profil|mine)", code)) and bool(
        re.search(r"(?i)(single.*source.*profiling|one.*source.*only.*profile|source.*not.*mined)", code)
    ) and not bool(re.search(r"(?i)(sources.*mined|multiple.*sources)", code))


def _tier_weights_ignored(code: str) -> bool:
    return bool(re.search(r"(?i)(tier|weight|scoping)", code)) and bool(
        re.search(r"(?i)(tier.*weights.*ignored|tiers.*without.*scoping.*consequence|tier.*scoping.*ignored)", code)
    ) and not bool(re.search(r"(?i)(tier.*weighted|scoping.*consequence.*applied)", code))


def _no_pruning(code: str) -> bool:
    return bool(re.search(r"(?i)(prune|pruning|filter|score)", code)) and bool(
        re.search(r"(?i)(no.*pruning|filter.*skipped|set.*unfiltered)", code)
    ) and not bool(re.search(r"(?i)(pruned.*to.*set|score.*filter.*applied)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "no_positioning_brief": "Scoping the competitor set without the client positioning brief",
    "exhaustive_census": "Building an exhaustive census instead of a decision-relevant set",
    "niche_buckets": "Sorting competitors into niche buckets instead of generic axes",
    "single_source_profiling": "Profiling competitors from a single source without mining",
    "tier_weights_ignored": "Assigning tiers without the brief's scoping consequence",
    "no_pruning": "Skipping the score-filter pruning step",
}
_ANTI_CHECKS = {
    "no_positioning_brief": _no_positioning_brief,
    "exhaustive_census": _exhaustive_census,
    "niche_buckets": _niche_buckets,
    "single_source_profiling": _single_source_profiling,
    "tier_weights_ignored": _tier_weights_ignored,
    "no_pruning": _no_pruning,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_BRIEF: ("brief", "positioning", "differentiator", "strategic tension"),
        AREA_SELECT: ("select", "selection", "criteria", "candidates"),
        AREA_TAXONOMY: ("taxonomy", "axes", "stance", "specialization"),
        AREA_SOURCES: ("source", "mine", "mining", "profiling"),
        AREA_TIERS: ("tier", "tiers", "direct", "adjacent", "aspirational"),
        AREA_PRUNE: ("prune", "filter", "score", "defensible"),
    }
    for area in (AREA_BRIEF, AREA_SELECT, AREA_TAXONOMY, AREA_SOURCES, AREA_TIERS, AREA_PRUNE):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_BRIEF


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_BRIEF])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


def competitive_platform_analysis_patterns_positioning_brief_decision(ok: bool) -> dict:
    """Decide the positioning_brief decision.

    Grounded in the competitive_platform_analysis_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"positioning_brief": bool, "reason": str}``.
    """
    if ok:
        return {"positioning_brief": True, "reason": "Establish the client positioning brief before scoping any competitor"}
    return {"positioning_brief": False, "reason": "the positioning_brief idiom is not satisfied"}
def competitive_platform_analysis_patterns_set_selection_decision(ok: bool) -> dict:
    """Decide the set_selection decision.

    Grounded in the competitive_platform_analysis_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"set_selection": bool, "reason": str}``.
    """
    if ok:
        return {"set_selection": True, "reason": "Select candidates on size, niche, geography, and pricing axes"}
    return {"set_selection": False, "reason": "the set_selection idiom is not satisfied"}
def competitive_platform_analysis_patterns_player_taxonomy_decision(ok: bool) -> dict:
    """Decide the player_taxonomy decision.

    Grounded in the competitive_platform_analysis_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"player_taxonomy": bool, "reason": str}``.
    """
    if ok:
        return {"player_taxonomy": True, "reason": "Sort players along generic axes before pruning"}
    return {"player_taxonomy": False, "reason": "the player_taxonomy idiom is not satisfied"}
def competitive_platform_analysis_patterns_source_mining_decision(ok: bool) -> dict:
    """Decide the source_mining decision.

    Grounded in the competitive_platform_analysis_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"source_mining": bool, "reason": str}``.
    """
    if ok:
        return {"source_mining": True, "reason": "Mine sources matched to each competitor's public surface"}
    return {"source_mining": False, "reason": "the source_mining idiom is not satisfied"}
def competitive_platform_analysis_patterns_tier_assignment_decision(ok: bool) -> dict:
    """Decide the tier_assignment decision.

    Grounded in the competitive_platform_analysis_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"tier_assignment": bool, "reason": str}``.
    """
    if ok:
        return {"tier_assignment": True, "reason": "Assign tiers by contested position, not by size alone"}
    return {"tier_assignment": False, "reason": "the tier_assignment idiom is not satisfied"}
def competitive_platform_analysis_patterns_pruning_filter_decision(ok: bool) -> dict:
    """Decide the pruning_filter decision.

    Grounded in the competitive_platform_analysis_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"pruning_filter": bool, "reason": str}``.
    """
    if ok:
        return {"pruning_filter": True, "reason": "Prune to a decision-relevant set, not an exhaustive census"}
    return {"pruning_filter": False, "reason": "the pruning_filter idiom is not satisfied"}
def competitive_platform_analysis_patterns_anti_no_positioning_brief_decision(clean: bool) -> dict:
    """Decide the competitive_platform_analysis_patterns anti-no_positioning_brief decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Scoping the competitor set without the client positioning brief"}
    return {"clean": False, "reason": "anti-pattern present: Scoping the competitor set without the client positioning brief"}
def competitive_platform_analysis_patterns_anti_exhaustive_census_decision(clean: bool) -> dict:
    """Decide the competitive_platform_analysis_patterns anti-exhaustive_census decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Building an exhaustive census instead of a decision-relevant set"}
    return {"clean": False, "reason": "anti-pattern present: Building an exhaustive census instead of a decision-relevant set"}
def competitive_platform_analysis_patterns_anti_niche_buckets_decision(clean: bool) -> dict:
    """Decide the competitive_platform_analysis_patterns anti-niche_buckets decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Sorting competitors into niche buckets instead of generic axes"}
    return {"clean": False, "reason": "anti-pattern present: Sorting competitors into niche buckets instead of generic axes"}
def competitive_platform_analysis_patterns_anti_single_source_profiling_decision(clean: bool) -> dict:
    """Decide the competitive_platform_analysis_patterns anti-single_source_profiling decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Profiling competitors from a single source without mining"}
    return {"clean": False, "reason": "anti-pattern present: Profiling competitors from a single source without mining"}
def competitive_platform_analysis_patterns_anti_tier_weights_ignored_decision(clean: bool) -> dict:
    """Decide the competitive_platform_analysis_patterns anti-tier_weights_ignored decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Assigning tiers without the brief's scoping consequence"}
    return {"clean": False, "reason": "anti-pattern present: Assigning tiers without the brief's scoping consequence"}
def competitive_platform_analysis_patterns_anti_no_pruning_decision(clean: bool) -> dict:
    """Decide the competitive_platform_analysis_patterns anti-no_pruning decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Skipping the score-filter pruning step"}
    return {"clean": False, "reason": "anti-pattern present: Skipping the score-filter pruning step"}


@dataclass(frozen=True)
class CompetitivePlatformAnalysisReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_competitive_platform_analysis_code(code: str) -> CompetitivePlatformAnalysisReview:
    area = classify_pattern_area(code)
    return CompetitivePlatformAnalysisReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: CompetitivePlatformAnalysisReview) -> str:
    lines = ["# Competitive Platform Analysis Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
