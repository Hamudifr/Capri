"""Graphiti patterns core (S774).

Deterministic, stdlib-only model of getzep/graphiti — a framework for
building and querying temporal context graphs for AI agents. The
adoptable deterministic core is the **classification, idiom
selection, anti-pattern detection, review, and executable
distillation** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(text)`` -> documented
  anti-patterns (validity_missing, temporal_ignored, retrieval_single_method,
  provenance_broken, ontology_untyped, history_discarded);
* ``node_kind_decision(text)`` -> the node kind (entity / episodic /
  community / saga);
* ``edge_validity_decision(fact, valid_at, invalid_at)`` -> the
  temporal validity window;
* ``temporal_query_decision(query)`` -> temporal vs current-state
  query;
* ``retrieval_reranker_decision(methods)`` -> the reranker (rrf / mmr);
* ``provenance_decision(fact)`` -> the episode-provenance decision;
* ``ontology_decision(content)`` -> the custom-type/ontology decision;
* ``GraphitiReview`` / ``review_graphiti_code(text)`` -> a
  deterministic review; ``format_review(review)`` renders it.

Grounded in the preserved source (``skills/graphiti/``): nodes.py,
edges.py, graphiti.py, search/search.py, search/search_config.py,
README. Deterministic, offline, stdlib-only.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

__all__ = [
    "AREA_NODES", "AREA_EDGES", "AREA_EPISODES", "AREA_TEMPORALITY",
    "AREA_RETRIEVAL", "AREA_ONTOLOGY",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "NODE_KINDS", "RERANKERS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "node_kind_decision", "edge_validity_decision", "temporal_query_decision",
    "retrieval_reranker_decision", "provenance_decision", "ontology_decision",
    "episode_decision", "saga_decision", "mmr_diversity_decision",
    "community_node_decision", "episodic_edge_decision",
    "temporal_validity_decision",
    "search_limit_decision", "search_method_decision", "min_score_decision",
    "edge_kind_decision", "node_label_decision", "saga_node_decision",
    "GraphitiReview", "review_graphiti_code", "format_review",
    "search_kind_decision",
    "episode_add_decision",
    "saga_scope_decision",
    "node_family_decision",
    "edge_family_decision",
    "episode_type_decision",
]

AREA_NODES = "nodes"
AREA_EDGES = "edges"
AREA_EPISODES = "episodes"
AREA_TEMPORALITY = "temporality"
AREA_RETRIEVAL = "retrieval"
AREA_ONTOLOGY = "ontology"

PATTERN_AREAS: Dict[str, str] = {
    AREA_NODES: 'Nodes: EntityNode, EpisodicNode, CommunityNode and SagaNode in the context graph',
    AREA_EDGES: 'Edges: EntityEdge facts/relationships with temporal validity windows',
    AREA_EPISODES: 'Episodes: raw ingested data as provenance ground truth for every derived fact',
    AREA_TEMPORALITY: 'Temporality: validity windows, historical queries, and time-aware fact management',
    AREA_RETRIEVAL: 'Retrieval: hybrid semantic + keyword + graph traversal with rrf/mmr reranking',
    AREA_ONTOLOGY: 'Ontology: developer-defined custom entity and edge types via Pydantic models',
}

IDIOMS: Dict[str, str] = {
    AREA_NODES: "Model the graph with EntityNodes for entities, EpisodicNodes for ingested episodes, CommunityNodes for clusters, and SagaNodes for multi-step narratives.",
    AREA_EDGES: "Attach a temporal validity window (valid_at/invalid_at) to every edge so facts track when they were and stopped being true.",
    AREA_EPISODES: "Keep every ingested episode as provenance ground truth so derived facts trace back to source data.",
    AREA_TEMPORALITY: "Treat facts as time-bound: query current state and historical state separately using validity windows.",
    AREA_RETRIEVAL: "Run hybrid semantic + keyword + graph retrieval and rerank with rrf or mmr.",
    AREA_ONTOLOGY: "Define custom entity and edge types with Pydantic models so the graph matches your domain ontology.",
}

_ANTI_DEFS: Dict[str, Dict[str, str]] = {
    "validity_missing": {
        "description": "An edge fact with no temporal validity window, so its time-bound truth is undefined",
        "affirm": r"edge fact with no validity|fact with no valid_at|edge with no temporal window|fact without a validity window",
        "guard": r"validity window set|valid_at set|valid_at and invalid_at|temporal window",
    },
    "temporal_ignored": {
        "description": "A historical query answered against current state, ignoring the validity history",
        "affirm": r"historical query answered against current|ignore the validity history|historical query with no time",
        "guard": r"time-aware query|validity history|historical validity window",
    },
    "retrieval_single_method": {
        "description": "A retrieval using a single method, missing the hybrid semantic/keyword/graph combination",
        "affirm": r"retrieval with a single method|only semantic retrieval|only keyword retrieval|single-method retrieval",
        "guard": r"hybrid retrieval|semantic and keyword|graph traversal|multi-method retrieval",
    },
    "provenance_broken": {
        "description": "A derived fact with no episode provenance, so it cannot be traced to source data",
        "affirm": r"derived fact with no episode|fact with no provenance|provenance broken|no episode provenance",
        "guard": r"episode provenance|traces back to an episode|provenance preserved",
    },
    "ontology_untyped": {
        "description": "Graph nodes/edges with no custom type, so the domain ontology is not enforced",
        "affirm": r"node with no custom type|edge with no custom type|untyped ontology|ontology with no types",
        "guard": r"custom type defined|pydantic type|ontology typed|custom entity type",
    },
    "history_discarded": {
        "description": "A superseded fact discarded instead of kept with its validity window, losing history",
        "affirm": r"superseded fact discarded|history discarded|old fact deleted instead of invalidated|discard the old fact",
        "guard": r"validity window invalidated|history preserved|old fact invalidated",
    },
}

ANTI_PATTERNS: Dict[str, str] = {k: v["description"] for k, v in _ANTI_DEFS.items()}

# Concern-keyword sets for classify_pattern_area, most-specific first.
_AREA_KEYWORDS: List[Tuple[str, Tuple[str, ...]]] = [
    (AREA_TEMPORALITY, ("temporal", "validity", "valid_at", "invalid_at", "historical", "time-aware", "validity window", "bitemporal")),
    (AREA_RETRIEVAL, ("retrieval", "rerank", "rrf", "mmr", "hybrid", "semantic search", "keyword search", "graph traversal")),
    (AREA_ONTOLOGY, ("ontology", "custom type", "pydantic type", "entity type", "edge type", "custom entity", "custom edge")),
    (AREA_EPISODES, ("episode", "episodic", "provenance", "ground truth", "ingested data", "source data")),
    (AREA_EDGES, ("edge", "edges", "relationship", "fact", "validity window", "entityedge")),
    (AREA_NODES, ("node", "nodes", "entitynode", "episodicnode", "communitynode", "saganode", "context graph")),
]

NODE_KINDS = ("entity", "episodic", "community", "saga")
RERANKERS = ("rrf", "mmr")


def _check_anti(defs: Dict[str, str], text: str) -> bool:
    """Return True if an anti-pattern fires: affirm matches and guard does not."""
    if not re.search(defs["affirm"], text, re.IGNORECASE):
        return False
    return not re.search(defs["guard"], text, re.IGNORECASE)


def classify_pattern_area(concern: str) -> str:
    """Classify a concern into a Graphiti pattern area.

    Matches the concern against the per-area keyword sets, most-specific
    first. Defaults to ``nodes`` — the foundational area — when no
    keyword matches.
    """
    s = concern.strip().lower()
    for area, keywords in _AREA_KEYWORDS:
        if any(kw in s for kw in keywords):
            return area
    return AREA_NODES


def select_idiom(area: str) -> str:
    """Return the recommended technique for a pattern area."""
    return IDIOMS.get(area, IDIOMS[AREA_NODES])


def detect_anti_pattern(text: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, defs in _ANTI_DEFS.items():
        if _check_anti(defs, text):
            hits.append(name)
    return sorted(hits)


# --- executable distillations --------------------------------------------

def node_kind_decision(text: str) -> str:
    """Decide the Graphiti node kind for a graph element.

    Mirrors Graphiti's node types: **entity** (EntityNode — people,
    products, concepts), **episodic** (EpisodicNode — ingested raw
    data), **community** (CommunityNode — entity clusters), and
    **saga** (SagaNode — multi-step narratives).

    Args:
        text: the graph element or its description.

    Returns:
        One of ``entity``, ``episodic``, ``community``, ``saga``.
    """
    t = str(text or "").strip().lower()
    if "episode" in t or "ingested" in t or "raw data" in t or "source data" in t:
        return {"node_kind": "episodic", "reason": "Decide the Graphiti node kind for a graph element."}
    if "community" in t or "cluster" in t or "group" in t:
        return {"node_kind": "community", "reason": "Decide the Graphiti node kind for a graph element."}
    if "saga" in t or "narrative" in t or "multi-step" in t or "multi step" in t:
        return {"node_kind": "saga", "reason": "Decide the Graphiti node kind for a graph element."}
    return {"node_kind": "entity", "reason": "Decide the Graphiti node kind for a graph element."}


def edge_validity_decision(fact: str, valid_at: Optional[str] = None, invalid_at: Optional[str] = None) -> Dict[str, object]:
    """Decide the temporal validity window for an edge fact.

    Mirrors Graphiti's ``EntityEdge``: every fact carries a
    ``valid_at`` (when it became true) and an optional ``invalid_at``
    (when it stopped being true). A fact with no ``valid_at`` has an
    undefined validity window.

    Args:
        fact: the edge fact text.
        valid_at: when the fact became true.
        invalid_at: when the fact stopped being true.

    Returns:
        A dict: ``{"has_validity", "valid_at", "invalid_at", "reason"}``.
    """
    if not valid_at:
        return {"has_validity": False, "valid_at": None, "invalid_at": invalid_at,
                "reason": "fact has no valid_at; its time-bound truth is undefined"}
    return {"has_validity": True, "valid_at": valid_at, "invalid_at": invalid_at,
            "reason": "fact has a validity window (valid_at set; invalid_at marks when it stopped)"}


def temporal_query_decision(query: str) -> str:
    """Decide whether a query is temporal (historical) or current-state.

    Mirrors Graphiti's time-aware querying: a query about the past or a
    specific time is temporal (answered against the validity history);
    a query about what is true now is current-state.

    Args:
        query: the query text.

    Returns:
        ``"temporal"`` or ``"current"``.
    """
    q = str(query or "").strip().lower()
    temporal_markers = ("when", "what was", "what did", "history", "before", "used to",
                        "as of", "in 20", "last year", "previously", "was true", "prior to")
    if any(k in q for k in temporal_markers):
        return {"temporal_query": "temporal", "reason": "Decide whether a query is temporal (historical) or current-state."}
    return {"temporal_query": "current", "reason": "Decide whether a query is temporal (historical) or current-state."}


def retrieval_reranker_decision(methods: List[str]) -> Dict[str, object]:
    """Decide the reranker for hybrid Graphiti retrieval.

    Mirrors Graphiti's search config: results from multiple methods are
    reranked with **rrf** (reciprocal rank fusion, the default) or
    **mmr** (maximal marginal relevance, with a diversity lambda). A
    single method needs no reranking.

    Args:
        methods: the retrieval methods that produced results.

    Returns:
        A dict: ``{"reranker", "reason"}``.
    """
    strats = [s for s in (methods or []) if s]
    if len(strats) <= 1:
        return {"reranker": None, "reason": "single retrieval method; no reranking needed"}
    return {"reranker": "rrf", "reason": f"{len(strats)} methods; rerank with rrf (reciprocal rank fusion) by default"}


def provenance_decision(fact: str) -> Dict[str, object]:
    """Decide the episode-provenance action for a fact.

    Mirrors Graphiti's episodes: every derived fact must trace back to
    its ingested episode (ground truth). A fact with no episode
    provenance is broken.

    Args:
        fact: the derived fact or a description of how it was derived.

    Returns:
        A dict: ``{"should_trace", "reason"}``.
    """
    f = str(fact or "").strip().lower()
    if not f:
        return {"should_trace": False, "reason": "empty fact; nothing to trace"}
    if any(k in f for k in ("derived", "extracted", "inferred", "summarized", "generated", "concluded")):
        return {"should_trace": True, "reason": "derived fact; trace back to its ingested episode"}
    return {"should_trace": True, "reason": "fact; record episode provenance for verification"}


def ontology_decision(content: str) -> Dict[str, object]:
    """Decide the custom-type/ontology action for graph elements.

    Mirrors Graphiti's custom types: developer-defined entity and edge
    types via Pydantic models make the graph match the domain ontology.
    Untyped elements leave the ontology unenforced.

    Args:
        content: the graph element content or a description.

    Returns:
        A dict: ``{"should_type", "reason"}``.
    """
    c = str(content or "").strip().lower()
    if not c:
        return {"should_type": False, "reason": "empty content; nothing to type"}
    typed_markers = ("custom type", "pydantic", "entity type", "edge type", "ontology", "model")
    if any(k in c for k in typed_markers):
        return {"should_type": True, "reason": "custom type/ontology declared; enforce it via Pydantic models"}
    return {"should_type": True, "reason": "graph element; define a custom type to match the domain ontology"}


def episode_decision(has_episode: bool) -> Dict[str, object]:
    """Decide the episode-provenance decision.

    Mirrors Graphiti's episodes: each fact is grounded in an episode
    (the source interaction) that provides provenance and ground truth.

    Args:
        has_episode: whether the fact is grounded in an episode.

    Returns:
        A dict: ``{"grounded", "reason"}``.
    """
    if has_episode:
        return {"grounded": True,
                "reason": "fact grounded in an episode; provenance and ground truth preserved"}
    return {"grounded": False,
            "reason": "fact not grounded in an episode; provenance is broken"}


def saga_decision(is_saga: bool) -> Dict[str, object]:
    """Decide the saga-node decision.

    Mirrors Graphiti's SagaNode: a long-running narrative node that
    accumulates a multi-step story across episodes.

    Args:
        is_saga: whether the content is a long-running narrative.

    Returns:
        A dict: ``{"saga", "reason"}``.
    """
    if is_saga:
        return {"saga": True,
                "reason": "long-running narrative; model it as a SagaNode accumulating the story"}
    return {"saga": False,
            "reason": "not a long-running narrative; use an entity or episodic node"}


def mmr_diversity_decision(diversity: float, default: float = 0.5) -> Dict[str, object]:
    """Decide the MMR diversity parameter.

    Mirrors Graphiti's MMR reranker: the diversity weight controls the
    balance between relevance and diversity in the retrieved set.

    Args:
        diversity: the configured diversity weight (0..1).
        default: the default diversity weight.

    Returns:
        A dict: ``{"mmr", "diversity", "reason"}``.
    """
    d = diversity if 0 <= diversity <= 1 else default
    if d <= 0:
        return {"mmr": True, "diversity": d,
                "reason": "MMR with zero diversity; pure relevance ranking"}
    if d >= 1:
        return {"mmr": True, "diversity": d,
                "reason": "MMR with full diversity; pure diversity ranking"}
    return {"mmr": True, "diversity": d,
            "reason": f"MMR balancing relevance and diversity at weight {d}"}


def community_node_decision(has_communities: bool) -> Dict[str, object]:
    """Decide the Graphiti community-node decision.

    Mirrors Graphiti's CommunityNode: clusters of related entities and
    episodes are summarized into community nodes for high-level
    retrieval.

    Args:
        has_communities: whether community nodes are built.

    Returns:
        A dict: ``{"communities", "reason"}``.
    """
    if has_communities:
        return {"communities": True,
                "reason": "community nodes built; related entities and episodes are clustered"}
    return {"communities": False,
            "reason": "no community nodes; the graph lacks high-level clustering"}


def episodic_edge_decision(has_episodic: bool) -> Dict[str, object]:
    """Decide the Graphiti episodic-edge decision.

    Mirrors Graphiti's episodic edges: edges link facts to their source
    episodes and chain episodes in time (HAS_EPISODE, NEXT_EPISODE).

    Args:
        has_episodic: whether episodic edges are present.

    Returns:
        A dict: ``{"episodic", "reason"}``.
    """
    if has_episodic:
        return {"episodic": True,
                "reason": "episodic edges present; facts link to their source episodes in time"}
    return {"episodic": False,
            "reason": "no episodic edges; facts are not linked to their source episodes"}


def temporal_validity_decision(temporal: bool) -> Dict[str, object]:
    """Decide the Graphiti temporal-validity decision.

    Mirrors Graphiti's temporal edges: facts carry valid_at/invalid_at
    so the graph is temporally valid and stale facts can be retired.

    Args:
        temporal: whether facts carry temporal validity.

    Returns:
        A dict: ``{"temporal", "reason"}``.
    """
    if temporal:
        return {"temporal": True,
                "reason": "facts carry valid_at/invalid_at; the graph is temporally valid"}
    return {"temporal": False,
            "reason": "facts lack temporal validity; stale facts cannot be retired"}


def search_limit_decision(limit: int, default: int = 10) -> Dict[str, object]:
    """Decide the Graphiti search-limit decision.

    Mirrors Graphiti's search config: the search limit bounds how many
    results are returned (DEFAULT_SEARCH_LIMIT).

    Args:
        limit: the configured search limit.
        default: the default search limit.

    Returns:
        A dict: ``{"bounded", "limit", "reason"}``.
    """
    l = limit if limit and limit > 0 else default
    if l <= 0:
        return {"bounded": False, "limit": l,
                "reason": "no search limit; the search returns unbounded results"}
    return {"bounded": True, "limit": l,
            "reason": f"search limited to {l} results; the result set is bounded"}


def search_method_decision(method: str) -> str:
    """Decide the Graphiti search-method.

    Mirrors Graphiti's EdgeSearchMethod: edges are searched by
    cosine_similarity or breadth_first_search (bfs).

    Args:
        method: the search method description.

    Returns:
        One of ``cosine_similarity``, ``bfs``, or ``default``.
    """
    m = str(method or "").strip().lower()
    if "bfs" in m or "breadth" in m:
        return {"search_method": "bfs", "reason": "Decide the Graphiti search-method."}
    if "cosine" in m or "similarity" in m:
        return {"search_method": "cosine_similarity", "reason": "Decide the Graphiti search-method."}
    return {"search_method": "default", "reason": "Decide the Graphiti search-method."}


def min_score_decision(min_score: float, default: float = 0.0) -> Dict[str, object]:
    """Decide the Graphiti min-score decision.

    Mirrors Graphiti's search config: DEFAULT_MIN_SCORE filters out
    results below a minimum relevance score.

    Args:
        min_score: the configured minimum score.
        default: the default minimum score.

    Returns:
        A dict: ``{"filtered", "min_score", "reason"}``.
    """
    s = min_score if min_score and min_score > 0 else default
    if s <= 0:
        return {"filtered": False, "min_score": s,
                "reason": "no minimum score; all results pass the relevance filter"}
    return {"filtered": True, "min_score": s,
            "reason": f"results below {s} filtered out; only relevant results pass"}


def edge_kind_decision(kind: str) -> str:
    """Decide the Graphiti edge kind.

    Mirrors Graphiti's edges: edges are community, episodic,
    has-episode, or next-episode, linking nodes across the knowledge
    graph.

    Args:
        kind: the edge kind description.

    Returns:
        One of ``community``, ``episodic``, ``has_episode``, ``next_episode``, or ``other``.
    """
    k = str(kind or "").strip().lower()
    if "community" in k:
        return {"edge_kind": "community", "reason": "Decide the Graphiti edge kind."}
    if "episodic" in k and "next" not in k:
        return {"edge_kind": "episodic", "reason": "Decide the Graphiti edge kind."}
    if "has_episode" in k or "has episode" in k:
        return {"edge_kind": "has_episode", "reason": "Decide the Graphiti edge kind."}
    if "next" in k:
        return {"edge_kind": "next_episode", "reason": "Decide the Graphiti edge kind."}
    return {"edge_kind": "other", "reason": "Decide the Graphiti edge kind."}


def node_label_decision(labels: str) -> Dict[str, object]:
    """Decide the Graphiti node-label decision.

    Mirrors Graphiti's nodes: node labels are validated so a node's
    label set is well-formed before it is stored.

    Args:
        labels: the node label description.

    Returns:
        A dict: ``{"valid", "reason"}``.
    """
    l = str(labels or "").strip().lower()
    if not l:
        return {"valid": False,
                "reason": "no labels; the node label set is empty and invalid"}
    return {"valid": True,
            "reason": f"labels {l!r}; the node label set is well-formed"}


def saga_node_decision(saga: bool) -> Dict[str, object]:
    """Decide the Graphiti saga-node decision.

    Mirrors Graphiti's saga nodes: a saga node represents a long-running
    narrative or event sequence in the knowledge graph.

    Args:
        saga: whether the node is a saga node.

    Returns:
        A dict: ``{"saga_node", "reason"}``.
    """
    if saga:
        return {"saga_node": True,
                "reason": "saga node; it represents a long-running narrative or event sequence"}
    return {"saga_node": False,
            "reason": "not a saga node; it is a community or episodic node"}


def search_kind_decision(method: str) -> Dict[str, object]:
    """Decide the search_kind_decision decision.

Mirrors Graphiti's search config: edge, node, episode and community
searches each select a method enum.

    Args:
        method: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    choices = {
        "edge": "EdgeSearchMethod selects the edge search strategy",
        "node": "NodeSearchMethod selects the node search strategy",
        "episode": "EpisodeSearchMethod selects the episode search strategy",
        "community": "CommunitySearchMethod selects the community search strategy",
    }
    key = method.strip().lower()
    return {"method": key,
            "reason": choices.get(key, "unrecognised search method; no enum matched")}



def episode_add_decision(bulk: bool) -> Dict[str, object]:
    """Decide the episode_add_decision decision.

Mirrors Graphiti's episode ingestion: single add_episode, bulk
add_bulk_episodes, or add_triplets for explicit facts.

    Args:
        bulk: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if bulk:
        return {"bulk": True,
                "reason": "add_bulk_episodes ingests many episodes at once"}
    return {"bulk": False,
            "reason": "add_episode ingests a single episode; add_triplets adds explicit facts"}



def saga_scope_decision(scoped: bool) -> Dict[str, object]:
    """Decide the saga_scope_decision decision.

Mirrors Graphiti's saga validation: the saga scope is validated before
episodes are added.

    Args:
        scoped: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if scoped:
        return {"scoped": True,
                "reason": "saga scope validated before episodes are added"}
    return {"scoped": False,
            "reason": "saga scope not validated; episodes may be added outside it"}


def node_family_decision(family: str) -> Dict[str, object]:
    """Decide the node_family_decision decision.

Mirrors Graphiti's nodes: episodic, entity, community and saga node
families.

    Args:
        family: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    choices = {
        "episodic": "EpisodicNode records an episode",
        "entity": "EntityNode records an entity",
        "community": "CommunityNode records a community",
        "saga": "SagaNode records a saga",
    }
    key = family.strip().lower()
    return {"family": key,
            "reason": choices.get(key, "unrecognised node family; no node type matched")}



def edge_family_decision(family: str) -> Dict[str, object]:
    """Decide the edge_family_decision decision.

Mirrors Graphiti's edges: episodic, entity, community, has-episode and
next-episode edge families.

    Args:
        family: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    choices = {
        "episodic": "EpisodicEdge links episodes",
        "entity": "EntityEdge links entities",
        "community": "CommunityEdge links communities",
        "has_episode": "HasEpisodeEdge links an entity to its episodes",
        "next_episode": "NextEpisodeEdge links sequential episodes",
    }
    key = family.strip().lower()
    return {"family": key,
            "reason": choices.get(key, "unrecognised edge family; no edge type matched")}



def episode_type_decision(typed: bool) -> Dict[str, object]:
    """Decide the episode_type_decision decision.

Mirrors Graphiti's EpisodeType: episodes are typed by their kind.

    Args:
        typed: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if typed:
        return {"typed": True,
                "reason": "EpisodeType types the episode by its kind"}
    return {"typed": False,
            "reason": "episode not typed; default episode type"}


# --- review -------------------------------------------------------------

@dataclass(frozen=True)
class GraphitiReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_graphiti_code(text: str) -> GraphitiReview:
    """Review a Graphiti concern or snippet deterministically."""
    area = classify_pattern_area(text)
    anti = tuple(detect_anti_pattern(text))
    return GraphitiReview(area=area, anti_patterns=anti, idiom=select_idiom(area))


def format_review(review: GraphitiReview) -> str:
    """Render a GraphitiReview as a short deterministic report."""
    lines = [f"Graphiti review — area: {review.area}"]
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
