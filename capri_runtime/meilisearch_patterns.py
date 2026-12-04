"""Meilisearch search patterns core (S815).

Deterministic, stdlib-only model of the Meilisearch search engine.
Meilisearch is a Rust-based search engine organized around **indexes**
that hold documents, a **search** pipeline that returns ranked results
across **search rules**, **facets** for multi-select filtering,
**synonyms** and **stop words** for query expansion, **filterable
attributes** for structured filtering, **sorting** rules for ranking, and
an **indexing pipeline** (the milli/index-scheduler crates) that processes
incoming document updates.

The adoptable deterministic core is the **classification, idiom selection,
anti-pattern detection, and review machinery**:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> the Meilisearch
  area a concern or component belongs to;
* ``IDIOMS`` / ``select_idiom(area)`` -> the recommended technique for an
  area;
* ``ANTI_PATTERNS`` / ``_ANTI_DEFS`` / ``detect_anti_pattern(text)`` ->
  detect documented Meilisearch anti-patterns;
* ``MeilisearchReview`` / ``format_review(review)`` -> render a deterministic
  review.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

__all__ = [
    "AREA_INDEX_MANAGEMENT",
    "AREA_SEARCH_RANKING",
    "AREA_FACETS",
    "AREA_SYNONYMS",
    "AREA_FILTERABLE_ATTRIBUTES",
    "AREA_SORTING",
    "AREA_INDEXING_PIPELINE",
    "PATTERN_AREAS",
    "IDIOMS",
    "ANTI_PATTERNS",
    "classify_pattern_area",
    "select_idiom",
    "select_ranking_rule",
    "select_facet_kind",
    "select_synonym_kind",
    "select_sort_kind",
    "detect_anti_pattern",
    "meilisearch_index_management_decision",
    "meilisearch_search_ranking_decision",
    "meilisearch_facets_decision",
    "meilisearch_synonyms_decision",
    "meilisearch_filterable_attributes_decision",
    "meilisearch_sorting_decision",
    "meilisearch_indexing_pipeline_decision",
    "meilisearch_anti_searchable_index_decision",
    "meilisearch_anti_ranking_misconfiguration_decision",
    "meilisearch_anti_facet_overload_decision",
    "meilisearch_anti_synonym_collision_decision",
    "meilisearch_anti_filter_without_attribute_decision",
    "meilisearch_anti_stale_index_decision",
    "meilisearch_anti_unbounded_search_decision",
    "MeilisearchReview",
    "format_review",
    "MeilisearchPlan",
    "plan_search",
    "format_plan",
]

AREA_INDEX_MANAGEMENT = "index_management"
AREA_SEARCH_RANKING = "search_ranking"
AREA_FACETS = "facets"
AREA_SYNONYMS = "synonyms"
AREA_FILTERABLE_ATTRIBUTES = "filterable_attributes"
AREA_SORTING = "sorting"
AREA_INDEXING_PIPELINE = "indexing_pipeline"

PATTERN_AREAS: Dict[str, str] = {
    AREA_INDEX_MANAGEMENT: "Create and manage Meilisearch indexes and their document settings",
    AREA_SEARCH_RANKING: "Configure ranking rules that order search results by relevance",
    AREA_FACETS: "Define facets for multi-select filtering and facet counts",
    AREA_SYNONYMS: "Add synonyms and stop words for query expansion",
    AREA_FILTERABLE_ATTRIBUTES: "Set filterable attributes for structured filtering",
    AREA_SORTING: "Configure sort rules for custom result ordering",
    AREA_INDEXING_PIPELINE: "Drive the indexing pipeline for document updates and sync",
}

IDIOMS: Dict[str, str] = {
    AREA_INDEX_MANAGEMENT: "One index per distinct document type, with settings scoped to it",
    AREA_SEARCH_RANKING: "Set ranking rules explicitly so results are predictably relevant",
    AREA_FACETS: "Define facets on the attributes users actually filter by",
    AREA_SYNONYMS: "Map synonyms bidirectionally and trim the stop-word list",
    AREA_FILTERABLE_ATTRIBUTES: "Mark only the attributes that need structured filtering",
    AREA_SORTING: "Use a sort rule that composes with the ranking rules, not against them",
    AREA_INDEXING_PIPELINE: "Batch document updates and watch the indexing task state",
}

_CLASSIFY_SIGNALS = {
    AREA_INDEX_MANAGEMENT: ("index management", "create index", "index settings", "index", "document type"),
    AREA_SEARCH_RANKING: ("ranking", "ranking rule", "relevance", "search result", "search ranking"),
    AREA_FACETS: ("facet", "facets", "facet count", "multi-select filter"),
    AREA_SYNONYMS: ("synonym", "synonyms", "stop word", "query expansion", "query expansion"),
    AREA_FILTERABLE_ATTRIBUTES: ("filterable", "filter attribute", "filtering attribute", "structured filter"),
    AREA_SORTING: ("sort", "sorting", "sort rule", "order by", "custom order"),
    AREA_INDEXING_PIPELINE: ("indexing pipeline", "index scheduler", "document update", "indexing task", "batch document"),
}

# Anti-pattern -> problem.
ANTI_PATTERNS: Dict[str, str] = {
    "searchable_index": "an index is configured without a searchable attribute",
    "ranking_misconfiguration": "ranking rules are misconfigured so results are not relevant",
    "facet_overload": "too many facets are defined, so facet counts are noisy",
    "synonym_collision": "a synonym mapping collides, merging distinct terms",
    "filter_without_attribute": "a filter is applied to an attribute not marked filterable",
    "stale_index": "the index lags behind the source documents",
    "unbounded_search": "search is executed without a limit, returning too many results",
}


def classify_pattern_area(concern: str) -> str:
    """Classify a Meilisearch concern into a Meilisearch pattern area."""
    c = concern.strip().lower()
    for area in (AREA_INDEX_MANAGEMENT, AREA_SEARCH_RANKING, AREA_FACETS, AREA_SYNONYMS,
                 AREA_FILTERABLE_ATTRIBUTES, AREA_SORTING, AREA_INDEXING_PIPELINE):
        if any(sig in c for sig in _CLASSIFY_SIGNALS[area]):
            return area
    return AREA_INDEX_MANAGEMENT


def select_idiom(area: str) -> str:
    """Return the recommended technique for a Meilisearch area."""
    return IDIOMS.get(area, IDIOMS[AREA_INDEX_MANAGEMENT])


def select_ranking_rule(rule: str) -> str:
    """Select a ranking rule (words/typo/attr/proximity/sort)."""
    r = rule.strip().lower()
    if "typo" in r:
        return "typo"
    if "attribute" in r or "attr" in r or "priority" in r:
        return "attribute"
    if "proximity" in r or "proxim" in r:
        return "proximity"
    if "sort" in r or "order" in r:
        return "sort"
    return "words"


def select_facet_kind(kind: str) -> str:
    """Select a facet kind (numeric/enum/date/boolean)."""
    k = kind.strip().lower()
    if "numeric" in k or "number" in k or "range" in k:
        return "numeric"
    if "date" in k or "time" in k:
        return "date"
    if "bool" in k:
        return "boolean"
    return "enum"


def select_synonym_kind(kind: str) -> str:
    """Select a synonym kind (bidirectional/one-way/stop-word)."""
    k = kind.strip().lower()
    if "one" in k or "one-way" in k or "asymmetric" in k:
        return "one_way"
    if "stop" in k:
        return "stop_word"
    return "bidirectional"


def select_sort_kind(kind: str) -> str:
    """Select a sort kind (asc/desc/hybrid)."""
    k = kind.strip().lower()
    if "desc" in k or "descending" in k:
        return "desc"
    if "hybrid" in k or "mix" in k:
        return "hybrid"
    return "asc"


_ANTI_DEFS: Dict[str, Dict[str, Tuple[str, ...]]] = {
    "searchable_index": {
        "affirm": ("index without a searchable attribute", "searchable attribute missing", "no searchable attribute", "index not searchable"),
        "guard": ("searchable attribute set", "index searchable", "attribute marked searchable", "searchable configured"),
    },
    "ranking_misconfiguration": {
        "affirm": ("ranking rules misconfigured", "ranking not relevant", "ranking rules ignored", "ranking broken"),
        "guard": ("ranking configured", "ranking rules set", "ranking relevant", "ranking applied"),
    },
    "facet_overload": {
        "affirm": ("too many facets", "facet overload", "noisy facet counts", "facets overload"),
        "guard": ("facets trimmed", "facet list bounded", "facets curated", "facets limited"),
    },
    "synonym_collision": {
        "affirm": ("synonym mapping collides", "synonym collision", "synonym merges distinct", "synonyms conflict"),
        "guard": ("synonyms disjoint", "synonym map clean", "synonyms validated", "synonym set disjoint"),
    },
    "filter_without_attribute": {
        "affirm": ("filter on non-filterable", "filter attribute not marked", "filter without filterable", "filter attribute unmarked"),
        "guard": ("filterable attribute set", "attribute marked filterable", "filter on filterable", "attribute configured"),
    },
    "stale_index": {
        "affirm": ("index lags behind documents", "stale index", "index out of date", "index behind source"),
        "guard": ("index synced", "index up to date", "index current", "index refreshed"),
    },
    "unbounded_search": {
        "affirm": ("search without a limit", "unbounded search", "no search limit", "search returns too many"),
        "guard": ("search limited", "limit set", "search bounded", "page size set"),
    },
}


def detect_anti_pattern(text: str) -> List[str]:
    """Return the anti-patterns affirmed by text (empty when none or guarded)."""
    t = text.lower()
    found: List[str] = []
    for name, defs in _ANTI_DEFS.items():
        fires = defs["affirm"]
        guards = defs["guard"]
        if any((f.lower() in t for f in fires)) and (not any((g.lower() in t for g in guards))):
            found.append(name)
    return found


def meilisearch_index_management_decision(ok: bool) -> dict:
    """Decide the index_management decision.

    Grounded in the Meilisearch idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"index_management": bool, "reason": str}``.
    """
    if ok:
        return {"index_management": True, "reason": "One index per distinct document type, with settings scoped to it"}
    return {"index_management": False, "reason": "the index_management idiom is not satisfied"}


def meilisearch_search_ranking_decision(ok: bool) -> dict:
    """Decide the search_ranking decision.

    Grounded in the Meilisearch idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"search_ranking": bool, "reason": str}``.
    """
    if ok:
        return {"search_ranking": True, "reason": "Set ranking rules explicitly so results are predictably relevant"}
    return {"search_ranking": False, "reason": "the search_ranking idiom is not satisfied"}


def meilisearch_facets_decision(ok: bool) -> dict:
    """Decide the facets decision.

    Grounded in the Meilisearch idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"facets": bool, "reason": str}``.
    """
    if ok:
        return {"facets": True, "reason": "Define facets on the attributes users actually filter by"}
    return {"facets": False, "reason": "the facets idiom is not satisfied"}


def meilisearch_synonyms_decision(ok: bool) -> dict:
    """Decide the synonyms decision.

    Grounded in the Meilisearch idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"synonyms": bool, "reason": str}``.
    """
    if ok:
        return {"synonyms": True, "reason": "Map synonyms bidirectionally and trim the stop-word list"}
    return {"synonyms": False, "reason": "the synonyms idiom is not satisfied"}


def meilisearch_filterable_attributes_decision(ok: bool) -> dict:
    """Decide the filterable_attributes decision.

    Grounded in the Meilisearch idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"filterable_attributes": bool, "reason": str}``.
    """
    if ok:
        return {"filterable_attributes": True, "reason": "Mark only the attributes that need structured filtering"}
    return {"filterable_attributes": False, "reason": "the filterable_attributes idiom is not satisfied"}


def meilisearch_sorting_decision(ok: bool) -> dict:
    """Decide the sorting decision.

    Grounded in the Meilisearch idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"sorting": bool, "reason": str}``.
    """
    if ok:
        return {"sorting": True, "reason": "Use a sort rule that composes with the ranking rules, not against them"}
    return {"sorting": False, "reason": "the sorting idiom is not satisfied"}


def meilisearch_indexing_pipeline_decision(ok: bool) -> dict:
    """Decide the indexing_pipeline decision.

    Grounded in the Meilisearch idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"indexing_pipeline": bool, "reason": str}``.
    """
    if ok:
        return {"indexing_pipeline": True, "reason": "Batch document updates and watch the indexing task state"}
    return {"indexing_pipeline": False, "reason": "the indexing_pipeline idiom is not satisfied"}


def meilisearch_anti_searchable_index_decision(clean: bool) -> dict:
    """Decide the meilisearch anti-searchable_index decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: an index is configured without a searchable attribute"}
    return {"clean": False, "reason": "anti-pattern present: an index is configured without a searchable attribute"}


def meilisearch_anti_ranking_misconfiguration_decision(clean: bool) -> dict:
    """Decide the meilisearch anti-ranking_misconfiguration decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: ranking rules are misconfigured so results are not relevant"}
    return {"clean": False, "reason": "anti-pattern present: ranking rules are misconfigured so results are not relevant"}


def meilisearch_anti_facet_overload_decision(clean: bool) -> dict:
    """Decide the meilisearch anti-facet_overload decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: too many facets are defined, so facet counts are noisy"}
    return {"clean": False, "reason": "anti-pattern present: too many facets are defined, so facet counts are noisy"}


def meilisearch_anti_synonym_collision_decision(clean: bool) -> dict:
    """Decide the meilisearch anti-synonym_collision decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: a synonym mapping collides, merging distinct terms"}
    return {"clean": False, "reason": "anti-pattern present: a synonym mapping collides, merging distinct terms"}


def meilisearch_anti_filter_without_attribute_decision(clean: bool) -> dict:
    """Decide the meilisearch anti-filter_without_attribute decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: a filter is applied to an attribute not marked filterable"}
    return {"clean": False, "reason": "anti-pattern present: a filter is applied to an attribute not marked filterable"}


def meilisearch_anti_stale_index_decision(clean: bool) -> dict:
    """Decide the meilisearch anti-stale_index decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: the index lags behind the source documents"}
    return {"clean": False, "reason": "anti-pattern present: the index lags behind the source documents"}


def meilisearch_anti_unbounded_search_decision(clean: bool) -> dict:
    """Decide the meilisearch anti-unbounded_search decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: search is executed without a limit, returning too many results"}
    return {"clean": False, "reason": "anti-pattern present: search is executed without a limit, returning too many results"}


@dataclass(frozen=True)
class MeilisearchReview:
    """A deterministic Meilisearch review."""

    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def format_review(review: MeilisearchReview) -> str:
    """Render the Meilisearch review report."""
    lines = ["# Meilisearch Pattern Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    if review.anti_patterns:
        lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}")
    else:
        lines.append("- anti-patterns: none")
    return "\n".join(lines) + "\n"


@dataclass(frozen=True)
class MeilisearchPlan:
    """A deterministic Meilisearch plan."""

    concern: str
    area: str
    ranking_rule: str
    facet_kind: str
    synonym_kind: str
    sort_kind: str
    idiom: str
    anti_pattern: Optional[str]


def plan_search(
    concern: str,
    rule: str = "",
    facet: str = "",
    synonym: str = "",
    sort: str = "",
) -> MeilisearchPlan:
    """Compose a deterministic Meilisearch plan from the inputs."""
    area = classify_pattern_area(concern)
    rule_text = rule or concern
    facet_text = facet or concern
    synonym_text = synonym or concern
    sort_text = sort or concern
    hits = detect_anti_pattern(concern + " " + rule + " " + facet)
    return MeilisearchPlan(
        concern=concern,
        area=area,
        ranking_rule=select_ranking_rule(rule_text),
        facet_kind=select_facet_kind(facet_text),
        synonym_kind=select_synonym_kind(synonym_text),
        sort_kind=select_sort_kind(sort_text),
        idiom=select_idiom(area),
        anti_pattern=hits[0] if hits else None,
    )


def format_plan(plan: MeilisearchPlan) -> str:
    """Render the Meilisearch plan."""
    lines = ["# Meilisearch Plan", ""]
    lines.append(f"- concern: {plan.concern}")
    lines.append(f"- area: {plan.area}")
    lines.append(f"- ranking rule: {plan.ranking_rule}")
    lines.append(f"- facet kind: {plan.facet_kind}")
    lines.append(f"- synonym kind: {plan.synonym_kind}")
    lines.append(f"- sort kind: {plan.sort_kind}")
    lines.append(f"- idiom: {plan.idiom}")
    if plan.anti_pattern:
        lines.append(f"- WARNING anti-pattern: {plan.anti_pattern}")
    return "\n".join(lines) + "\n"
