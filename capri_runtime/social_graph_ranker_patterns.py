"""Deterministic pattern rules for the social-graph-ranker skill (S637).

Adopts the social-graph-ranker ECC skill: Facebook-format social graph
scoring — field definition, seed-node crawl with guardrails, and the
score-carrying-edge algorithm with normalized, recomputable scores.
"""

import re
from dataclasses import dataclass
from typing import Dict, Tuple

__all__ = [
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "AREA_FIELDS", "AREA_SEED", "AREA_CRAWL", "AREA_WEIGHTS",
    "AREA_SCORE", "AREA_GUARDRAILS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "SocialGraphRankerReview", "review_social_graph_ranker_code",
    "format_review",
"social_graph_ranker_patterns_field_definition_decision", "social_graph_ranker_patterns_seed_node_selection_decision", "social_graph_ranker_patterns_crawling_walk_decision", "social_graph_ranker_patterns_weight_math_decision", "social_graph_ranker_patterns_score_computation_decision", "social_graph_ranker_patterns_operational_guardrails_decision", "social_graph_ranker_patterns_anti_missing_field_types_decision", "social_graph_ranker_patterns_anti_crawl_without_seed_decision", "social_graph_ranker_patterns_anti_unbounded_crawl_decision", "social_graph_ranker_patterns_anti_unnormalized_weights_decision", "social_graph_ranker_patterns_anti_absolute_scores_decision", "social_graph_ranker_patterns_anti_unlogged_evidence_decision", ]

AREA_FIELDS = "field_definition"
AREA_SEED = "seed_node_selection"
AREA_CRAWL = "crawling_walk"
AREA_WEIGHTS = "weight_math"
AREA_SCORE = "score_computation"
AREA_GUARDRAILS = "operational_guardrails"

PATTERN_AREAS: Dict[str, str] = {
    AREA_FIELDS: "Field definition: define every node and edge field with types before seeding",
    AREA_SEED: "Seed node selection: start from a known entity to bootstrap the graph",
    AREA_CRAWL: "Crawling walk: expand frontier by following outgoing edges with a visited set",
    AREA_WEIGHTS: "Weight math: normalized, non-negative edge weights that sum to the design target",
    AREA_SCORE: "Score computation: the score-carrying-edge algorithm recomputes edge scores from neighbors",
    AREA_GUARDRAILS: "Operational guardrails: cap concurrent crawls, detect loops, and log evidence",
}

IDIOMS: Dict[str, str] = {
    AREA_FIELDS: "Define every node and edge field with types before seeding",
    AREA_SEED: "Start the crawl from a known entity as the seed node",
    AREA_CRAWL: "Expand the frontier by following outgoing edges behind a visited set",
    AREA_WEIGHTS: "Normalize edge weights so they are non-negative and sum to the design target",
    AREA_SCORE: "Recompute edge scores from neighbor scores with the score-carrying algorithm",
    AREA_GUARDRAILS: "Cap concurrent crawls, detect loops, and log evidence for every edge",
}


def _missing_field_types(code: str) -> bool:
    return bool(re.search(r"(?i)(field|schema|node|edge)", code)) and bool(
        re.search(r"(?i)(field.*type.*missing|schema.*fields.*undefined|node.*edge.*fields.*omitted)", code)
    ) and not bool(re.search(r"(?i)(fields.*typed|schema.*defined)", code))


def _crawl_without_seed(code: str) -> bool:
    return bool(re.search(r"(?i)(crawl|seed|start)", code)) and bool(
        re.search(r"(?i)(crawl.*without.*seed|crawl.*starts.*with.*no.*entity|seed.*skipped)", code)
    ) and not bool(re.search(r"(?i)(seed.*selected|crawl.*from.*seed)", code))


def _unbounded_crawl(code: str) -> bool:
    return bool(re.search(r"(?i)(crawl|concurrency|loop)", code)) and bool(
        re.search(r"(?i)(crawl.*unbounded|concurrency.*cap.*missing|loop.*detection.*skipped)", code)
    ) and not bool(re.search(r"(?i)(concurrency.*capped|loop.*detected)", code))


def _unnormalized_weights(code: str) -> bool:
    return bool(re.search(r"(?i)(weight|normalis|sum)", code)) and bool(
        re.search(r"(?i)(weight.*not.*normalised|weights.*sum.*unbounded|weight.*sum.*not.*checked)", code)
    ) and not bool(re.search(r"(?i)(weights.*normalised|sum.*checked)", code))


def _absolute_scores(code: str) -> bool:
    return bool(re.search(r"(?i)(score|edge|neighbour)", code)) and bool(
        re.search(r"(?i)(absolute.*scores.*cached|score.*not.*recomputable|edge.*score.*cached.*forever)", code)
    ) and not bool(re.search(r"(?i)(scores.*recomputed|score.*recomputable)", code))


def _unlogged_evidence(code: str) -> bool:
    return bool(re.search(r"(?i)(evidence|log|source)", code)) and bool(
        re.search(r"(?i)(evidence.*not.*logged|source.*tracking.*skipped|edge.*provenance.*lost)", code)
    ) and not bool(re.search(r"(?i)(evidence.*logged|provenance.*tracked)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "missing_field_types": "Node and edge fields are used without typed definitions",
    "crawl_without_seed": "The crawl runs without a seed entity",
    "unbounded_crawl": "The crawl is unbounded with no concurrency cap or loop detection",
    "unnormalized_weights": "Edge weights are not normalized to the design sum",
    "absolute_scores": "Absolute edge scores are cached instead of recomputed",
    "unlogged_evidence": "Edge provenance and evidence are not logged",
}

_ANTI_CHECKS = {
    "missing_field_types": _missing_field_types,
    "crawl_without_seed": _crawl_without_seed,
    "unbounded_crawl": _unbounded_crawl,
    "unnormalized_weights": _unnormalized_weights,
    "absolute_scores": _absolute_scores,
    "unlogged_evidence": _unlogged_evidence,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_FIELDS: ("field", "schema", "node", "edge"),
        AREA_SEED: ("seed", "bootstrap", "start.node"),
        AREA_CRAWL: ("crawl", "frontier", "visited"),
        AREA_WEIGHTS: ("weight", "normalis", "sum"),
        AREA_SCORE: ("score", "algorithm", "neighbour", "edge.score"),
        AREA_GUARDRAILS: ("guardrail", "cap", "loop", "log"),
    }
    for area in (AREA_FIELDS, AREA_SEED, AREA_CRAWL, AREA_WEIGHTS,
                 AREA_SCORE, AREA_GUARDRAILS):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_FIELDS


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_FIELDS])


def detect_anti_pattern(code: str) -> Tuple[str, ...]:
    return tuple(
        name for name, check in _ANTI_CHECKS.items() if check(code)
    )


def social_graph_ranker_patterns_field_definition_decision(ok: bool) -> dict:
    """Decide the field_definition decision.

    Grounded in the social_graph_ranker_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"field_definition": bool, "reason": str}``.
    """
    if ok:
        return {"field_definition": True, "reason": "Define every node and edge field with types before seeding"}
    return {"field_definition": False, "reason": "the field_definition idiom is not satisfied"}
def social_graph_ranker_patterns_seed_node_selection_decision(ok: bool) -> dict:
    """Decide the seed_node_selection decision.

    Grounded in the social_graph_ranker_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"seed_node_selection": bool, "reason": str}``.
    """
    if ok:
        return {"seed_node_selection": True, "reason": "Start the crawl from a known entity as the seed node"}
    return {"seed_node_selection": False, "reason": "the seed_node_selection idiom is not satisfied"}
def social_graph_ranker_patterns_crawling_walk_decision(ok: bool) -> dict:
    """Decide the crawling_walk decision.

    Grounded in the social_graph_ranker_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"crawling_walk": bool, "reason": str}``.
    """
    if ok:
        return {"crawling_walk": True, "reason": "Expand the frontier by following outgoing edges behind a visited set"}
    return {"crawling_walk": False, "reason": "the crawling_walk idiom is not satisfied"}
def social_graph_ranker_patterns_weight_math_decision(ok: bool) -> dict:
    """Decide the weight_math decision.

    Grounded in the social_graph_ranker_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"weight_math": bool, "reason": str}``.
    """
    if ok:
        return {"weight_math": True, "reason": "Normalize edge weights so they are non-negative and sum to the design target"}
    return {"weight_math": False, "reason": "the weight_math idiom is not satisfied"}
def social_graph_ranker_patterns_score_computation_decision(ok: bool) -> dict:
    """Decide the score_computation decision.

    Grounded in the social_graph_ranker_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"score_computation": bool, "reason": str}``.
    """
    if ok:
        return {"score_computation": True, "reason": "Recompute edge scores from neighbor scores with the score-carrying algorithm"}
    return {"score_computation": False, "reason": "the score_computation idiom is not satisfied"}
def social_graph_ranker_patterns_operational_guardrails_decision(ok: bool) -> dict:
    """Decide the operational_guardrails decision.

    Grounded in the social_graph_ranker_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"operational_guardrails": bool, "reason": str}``.
    """
    if ok:
        return {"operational_guardrails": True, "reason": "Cap concurrent crawls, detect loops, and log evidence for every edge"}
    return {"operational_guardrails": False, "reason": "the operational_guardrails idiom is not satisfied"}
def social_graph_ranker_patterns_anti_missing_field_types_decision(clean: bool) -> dict:
    """Decide the social_graph_ranker_patterns anti-missing_field_types decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Node and edge fields are used without typed definitions"}
    return {"clean": False, "reason": "anti-pattern present: Node and edge fields are used without typed definitions"}
def social_graph_ranker_patterns_anti_crawl_without_seed_decision(clean: bool) -> dict:
    """Decide the social_graph_ranker_patterns anti-crawl_without_seed decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: The crawl runs without a seed entity"}
    return {"clean": False, "reason": "anti-pattern present: The crawl runs without a seed entity"}
def social_graph_ranker_patterns_anti_unbounded_crawl_decision(clean: bool) -> dict:
    """Decide the social_graph_ranker_patterns anti-unbounded_crawl decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: The crawl is unbounded with no concurrency cap or loop detection"}
    return {"clean": False, "reason": "anti-pattern present: The crawl is unbounded with no concurrency cap or loop detection"}
def social_graph_ranker_patterns_anti_unnormalized_weights_decision(clean: bool) -> dict:
    """Decide the social_graph_ranker_patterns anti-unnormalized_weights decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Edge weights are not normalized to the design sum"}
    return {"clean": False, "reason": "anti-pattern present: Edge weights are not normalized to the design sum"}
def social_graph_ranker_patterns_anti_absolute_scores_decision(clean: bool) -> dict:
    """Decide the social_graph_ranker_patterns anti-absolute_scores decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Absolute edge scores are cached instead of recomputed"}
    return {"clean": False, "reason": "anti-pattern present: Absolute edge scores are cached instead of recomputed"}
def social_graph_ranker_patterns_anti_unlogged_evidence_decision(clean: bool) -> dict:
    """Decide the social_graph_ranker_patterns anti-unlogged_evidence decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Edge provenance and evidence are not logged"}
    return {"clean": False, "reason": "anti-pattern present: Edge provenance and evidence are not logged"}


@dataclass(frozen=True)
class SocialGraphRankerReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_social_graph_ranker_code(code: str) -> SocialGraphRankerReview:
    area = classify_pattern_area(code)
    return SocialGraphRankerReview(
        area=area,
        anti_patterns=detect_anti_pattern(code),
        idiom=select_idiom(area),
    )


def format_review(review: SocialGraphRankerReview) -> str:
    lines = [
        "# Social Graph Ranker Review",
        "",
        f"- area: {review.area}",
        f"- idiom: {review.idiom}",
        f"- anti-patterns: {', '.join(review.anti_patterns) if review.anti_patterns else 'none'}",
    ]
    return "\n".join(lines)
