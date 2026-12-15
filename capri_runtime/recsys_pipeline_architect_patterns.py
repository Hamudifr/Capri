"""Deterministic pattern rules for the recsys-pipeline-architect skill (S631).

Adopts the recsys-pipeline-architect ECC skill: the six-stage
Source → Hydrator → Filter → Scorer → Selector → SideEffect framework
for composable recommendation, ranking, and feed pipelines.
"""

import re
from dataclasses import dataclass
from typing import Dict, Tuple

__all__ = [
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "AREA_STAGES", "AREA_CLARIFY", "AREA_SOURCES", "AREA_FILTERS",
    "AREA_SCORERS", "AREA_SIDE_EFFECTS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "RecsysPipelineArchitectReview", "review_recsys_pipeline_architect_code",
    "format_review",
"recsys_pipeline_architect_patterns_stage_framework_decision", "recsys_pipeline_architect_patterns_use_case_clarification_decision", "recsys_pipeline_architect_patterns_candidate_sources_decision", "recsys_pipeline_architect_patterns_filter_design_decision", "recsys_pipeline_architect_patterns_scorer_chain_decision", "recsys_pipeline_architect_patterns_side_effects_async_decision", "recsys_pipeline_architect_patterns_anti_score_before_filter_decision", "recsys_pipeline_architect_patterns_anti_sync_side_effects_decision", "recsys_pipeline_architect_patterns_anti_single_relevance_score_decision", "recsys_pipeline_architect_patterns_anti_joint_scoring_default_decision", "recsys_pipeline_architect_patterns_anti_pseudocode_scaffold_decision", "recsys_pipeline_architect_patterns_anti_silent_tradeoffs_decision", ]

AREA_STAGES = "stage_framework"
AREA_CLARIFY = "use_case_clarification"
AREA_SOURCES = "candidate_sources"
AREA_FILTERS = "filter_design"
AREA_SCORERS = "scorer_chain"
AREA_SIDE_EFFECTS = "side_effects_async"

PATTERN_AREAS: Dict[str, str] = {
    AREA_STAGES: "Stage framework: Source → Hydrator → Filter → Scorer → Selector → SideEffect in this order",
    AREA_CLARIFY: "Use-case clarification: items ranked, input context, and runtime in one round",
    AREA_SOURCES: "Candidate sources: in-network and out-of-network origins identified",
    AREA_FILTERS: "Filter design: cheap and universal filters before expensive user-specific ones",
    AREA_SCORERS: "Scorer chain: primary ML score, combiner weights, diversity, and business rules",
    AREA_SIDE_EFFECTS: "Side effects: cache, log, emit, and update fire-and-forget after selection",
}

IDIOMS: Dict[str, str] = {
    AREA_STAGES: "Follow the six-stage order — sources, hydration, filtering, scoring, selection, side effects",
    AREA_CLARIFY: "Clarify items, context, and runtime in one round before designing",
    AREA_SOURCES: "Identify in-network and out-of-network candidate sources",
    AREA_FILTERS: "Order filters cheap before expensive and universal before user-specific",
    AREA_SCORERS: "Compose a scorer chain: ML score, weighted combiner, diversity, business rules",
    AREA_SIDE_EFFECTS: "Run side effects fire-and-forget so they never block the response",
}


def _score_before_filter(code: str) -> bool:
    return bool(re.search(r"(?i)(score|filter)", code)) and bool(
        re.search(r"(?i)(score.*before.*filter|scoring.*before.*filtering|filter.*skipped.*before.*scoring)", code)
    ) and not bool(re.search(r"(?i)(filter.*before.*scoring|filter.*first)", code))


def _sync_side_effects(code: str) -> bool:
    return bool(re.search(r"(?i)(side.?effect|cache|impression)", code)) and bool(
        re.search(r"(?i)(synchronous.*side.?effect|side.?effect.*blocks.*response|cache.*write.*blocks)", code)
    ) and not bool(re.search(r"(?i)(side.?effect.*async|fire.and.forget)", code))


def _single_relevance_score(code: str) -> bool:
    return bool(re.search(r"(?i)(score|multi.?action)", code)) and bool(
        re.search(r"(?i)(single.*relevance.*score.*when.*multiple.*objectives|single.*score.*without.*combiner)", code)
    ) and not bool(re.search(r"(?i)(multi.?action|combiner)", code))


def _joint_scoring_default(code: str) -> bool:
    return bool(re.search(r"(?i)(joint|scoring)", code)) and bool(
        re.search(r"(?i)(joint.*scoring.*as.*default|joint.*scoring.*used.*by.*default|isolation.*skipped)", code)
    ) and not bool(re.search(r"(?i)(isolation.*default|isolated.*scoring)", code))


def _pseudocode_scaffold(code: str) -> bool:
    return bool(re.search(r"(?i)(scaffold|code|pseudocode)", code)) and bool(
        re.search(r"(?i)(pseudocode.*as.*scaffold|scaffold.*not.*runnable|illustration.*instead.*of.*runnable)", code)
    ) and not bool(re.search(r"(?i)(scaffold.*runs|runnable.*scaffold)", code))


def _silent_tradeoffs(code: str) -> bool:
    return bool(re.search(r"(?i)(trade.?off|multi.?action|online.?offline)", code)) and bool(
        re.search(r"(?i)(trade.?off.*default.*silent|trade.?off.*not.*surfaced|default.*without.*tradeoff)", code)
    ) and not bool(re.search(r"(?i)(trade.?off.*surfaced|trade.?off.*explained)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "score_before_filter": "Scoring runs before filtering, wasting compute on dropped candidates",
    "sync_side_effects": "Side effects run synchronously and block the response",
    "single_relevance_score": "A single relevance score is used when the product needs multi-objective tuning",
    "joint_scoring_default": "Joint scoring is used by default instead of isolated scoring",
    "pseudocode_scaffold": "A pseudocode illustration is passed as the scaffold instead of runnable code",
    "silent_tradeoffs": "Key trade-offs are defaulted silently instead of surfaced",
}

_ANTI_CHECKS = {
    "score_before_filter": _score_before_filter,
    "sync_side_effects": _sync_side_effects,
    "single_relevance_score": _single_relevance_score,
    "joint_scoring_default": _joint_scoring_default,
    "pseudocode_scaffold": _pseudocode_scaffold,
    "silent_tradeoffs": _silent_tradeoffs,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_STAGES: ("stage", "six-stage", "framework", "pipeline order"),
        AREA_CLARIFY: ("clarify", "use case", "context", "runtime"),
        AREA_SOURCES: ("source", "candidate", "in-network", "out-of-network"),
        AREA_FILTERS: ("filter", "dedup", "block", "eligibility"),
        AREA_SCORERS: ("scorer", "scoring", "combiner", "diversity"),
        AREA_SIDE_EFFECTS: ("side.?effect", "cache", "impression", "emit"),
    }
    for area in (AREA_STAGES, AREA_CLARIFY, AREA_SOURCES, AREA_FILTERS,
                 AREA_SCORERS, AREA_SIDE_EFFECTS):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_STAGES


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_STAGES])


def detect_anti_pattern(code: str) -> Tuple[str, ...]:
    return tuple(
        name for name, check in _ANTI_CHECKS.items() if check(code)
    )


def recsys_pipeline_architect_patterns_stage_framework_decision(ok: bool) -> dict:
    """Decide the stage_framework decision.

    Grounded in the recsys_pipeline_architect_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"stage_framework": bool, "reason": str}``.
    """
    if ok:
        return {"stage_framework": True, "reason": "Follow the six-stage order \u2014 sources, hydration, filtering, scoring, selection, side effects"}
    return {"stage_framework": False, "reason": "the stage_framework idiom is not satisfied"}
def recsys_pipeline_architect_patterns_use_case_clarification_decision(ok: bool) -> dict:
    """Decide the use_case_clarification decision.

    Grounded in the recsys_pipeline_architect_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"use_case_clarification": bool, "reason": str}``.
    """
    if ok:
        return {"use_case_clarification": True, "reason": "Clarify items, context, and runtime in one round before designing"}
    return {"use_case_clarification": False, "reason": "the use_case_clarification idiom is not satisfied"}
def recsys_pipeline_architect_patterns_candidate_sources_decision(ok: bool) -> dict:
    """Decide the candidate_sources decision.

    Grounded in the recsys_pipeline_architect_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"candidate_sources": bool, "reason": str}``.
    """
    if ok:
        return {"candidate_sources": True, "reason": "Identify in-network and out-of-network candidate sources"}
    return {"candidate_sources": False, "reason": "the candidate_sources idiom is not satisfied"}
def recsys_pipeline_architect_patterns_filter_design_decision(ok: bool) -> dict:
    """Decide the filter_design decision.

    Grounded in the recsys_pipeline_architect_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"filter_design": bool, "reason": str}``.
    """
    if ok:
        return {"filter_design": True, "reason": "Order filters cheap before expensive and universal before user-specific"}
    return {"filter_design": False, "reason": "the filter_design idiom is not satisfied"}
def recsys_pipeline_architect_patterns_scorer_chain_decision(ok: bool) -> dict:
    """Decide the scorer_chain decision.

    Grounded in the recsys_pipeline_architect_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"scorer_chain": bool, "reason": str}``.
    """
    if ok:
        return {"scorer_chain": True, "reason": "Compose a scorer chain: ML score, weighted combiner, diversity, business rules"}
    return {"scorer_chain": False, "reason": "the scorer_chain idiom is not satisfied"}
def recsys_pipeline_architect_patterns_side_effects_async_decision(ok: bool) -> dict:
    """Decide the side_effects_async decision.

    Grounded in the recsys_pipeline_architect_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"side_effects_async": bool, "reason": str}``.
    """
    if ok:
        return {"side_effects_async": True, "reason": "Run side effects fire-and-forget so they never block the response"}
    return {"side_effects_async": False, "reason": "the side_effects_async idiom is not satisfied"}
def recsys_pipeline_architect_patterns_anti_score_before_filter_decision(clean: bool) -> dict:
    """Decide the recsys_pipeline_architect_patterns anti-score_before_filter decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Scoring runs before filtering, wasting compute on dropped candidates"}
    return {"clean": False, "reason": "anti-pattern present: Scoring runs before filtering, wasting compute on dropped candidates"}
def recsys_pipeline_architect_patterns_anti_sync_side_effects_decision(clean: bool) -> dict:
    """Decide the recsys_pipeline_architect_patterns anti-sync_side_effects decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Side effects run synchronously and block the response"}
    return {"clean": False, "reason": "anti-pattern present: Side effects run synchronously and block the response"}
def recsys_pipeline_architect_patterns_anti_single_relevance_score_decision(clean: bool) -> dict:
    """Decide the recsys_pipeline_architect_patterns anti-single_relevance_score decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: A single relevance score is used when the product needs multi-objective tuning"}
    return {"clean": False, "reason": "anti-pattern present: A single relevance score is used when the product needs multi-objective tuning"}
def recsys_pipeline_architect_patterns_anti_joint_scoring_default_decision(clean: bool) -> dict:
    """Decide the recsys_pipeline_architect_patterns anti-joint_scoring_default decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Joint scoring is used by default instead of isolated scoring"}
    return {"clean": False, "reason": "anti-pattern present: Joint scoring is used by default instead of isolated scoring"}
def recsys_pipeline_architect_patterns_anti_pseudocode_scaffold_decision(clean: bool) -> dict:
    """Decide the recsys_pipeline_architect_patterns anti-pseudocode_scaffold decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: A pseudocode illustration is passed as the scaffold instead of runnable code"}
    return {"clean": False, "reason": "anti-pattern present: A pseudocode illustration is passed as the scaffold instead of runnable code"}
def recsys_pipeline_architect_patterns_anti_silent_tradeoffs_decision(clean: bool) -> dict:
    """Decide the recsys_pipeline_architect_patterns anti-silent_tradeoffs decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Key trade-offs are defaulted silently instead of surfaced"}
    return {"clean": False, "reason": "anti-pattern present: Key trade-offs are defaulted silently instead of surfaced"}


@dataclass(frozen=True)
class RecsysPipelineArchitectReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_recsys_pipeline_architect_code(code: str) -> RecsysPipelineArchitectReview:
    area = classify_pattern_area(code)
    return RecsysPipelineArchitectReview(
        area=area,
        anti_patterns=detect_anti_pattern(code),
        idiom=select_idiom(area),
    )


def format_review(review: RecsysPipelineArchitectReview) -> str:
    lines = [
        "# Recsys Pipeline Architect Review",
        "",
        f"- area: {review.area}",
        f"- idiom: {review.idiom}",
        f"- anti-patterns: {', '.join(review.anti_patterns) if review.anti_patterns else 'none'}",
    ]
    return "\n".join(lines)
