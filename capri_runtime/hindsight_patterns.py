"""Hindsight patterns core (S772).

Deterministic, stdlib-only model of vectorize-io/hindsight — agent
memory that learns: separating world facts, experiences, observations
and mental models, with temporal/semantic/keyword/graph retrieval.
The adoptable deterministic core is the **classification, idiom
selection, anti-pattern detection, review, and executable
distillation** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(text)`` -> documented
  anti-patterns (memory_untyped, retain_unextracted, recall_single_strategy,
  reflect_missing, bank_unscoped, consolidation_silent);
* ``memory_type_decision(content)`` -> the memory type (world_fact /
  experience / observation / mental_model);
* ``operation_decision(goal)`` -> the operation (retain / recall /
  reflect);
* ``bank_decision(scope)`` -> the bank scoping decision;
* ``retrieval_strategy_decision(query)`` -> the retrieval strategies
  (semantic / keyword / graph / temporal);
* ``recall_fusion_decision(strategies)`` -> the reciprocal rank fusion
  merge decision;
* ``consolidation_decision(memories)`` -> the observation/mental-model
  consolidation decision;
* ``HindsightReview`` / ``review_hindsight_code(text)`` -> a
  deterministic review; ``format_review(review)`` renders it.

Grounded in the preserved source (``skills/hindsight/``): embedded.py,
api_namespaces.py, client_wrapper.py, README. Deterministic, offline,
stdlib-only.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

__all__ = [
    "AREA_MEMORY_TYPES", "AREA_OPERATIONS", "AREA_BANKS", "AREA_RETRIEVAL",
    "AREA_CONSOLIDATION", "AREA_INTEGRATION",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "MEMORY_TYPES", "OPERATIONS", "RETRIEVAL_STRATEGIES",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "memory_type_decision", "operation_decision", "bank_decision",
    "retrieval_strategy_decision", "recall_fusion_decision",
    "consolidation_decision", "mental_model_decision",
    "reflection_depth_decision", "token_budget_decision",
    "bank_mission_decision", "directive_decision", "entity_link_decision",
    "bank_lifecycle_decision", "async_ops_decision", "namespace_decision",
    "bank_create_decision", "embedded_daemon_decision", "memory_strategy_decision",
    "HindsightReview", "review_hindsight_code", "format_review",
    "api_namespace_decision",
    "mental_model_update_decision",
    "client_bootstrap_decision",
    "bank_disposition_decision",
    "mental_model_refresh_decision",
    "memory_list_decision",
]

AREA_MEMORY_TYPES = "memory_types"
AREA_OPERATIONS = "operations"
AREA_BANKS = "banks"
AREA_RETRIEVAL = "retrieval"
AREA_CONSOLIDATION = "consolidation"
AREA_INTEGRATION = "integration"

PATTERN_AREAS: Dict[str, str] = {
    AREA_MEMORY_TYPES: 'Memory types: classify content as world facts, experiences, observations, or mental models',
    AREA_OPERATIONS: 'Operations: retain (store/extract), recall (retrieve), reflect (synthesize)',
    AREA_BANKS: 'Banks: scoped memory containers with a mission and disposition',
    AREA_RETRIEVAL: 'Retrieval: semantic/keyword/graph/temporal strategies merged by rank fusion',
    AREA_CONSOLIDATION: 'Consolidation: forming evidence-backed observations and mental models from memories',
    AREA_INTEGRATION: 'Integration: wiring retain/recall/reflect into an agent loop via SDK/MCP',
}

IDIOMS: Dict[str, str] = {
    AREA_MEMORY_TYPES: "Classify every memory into world fact, experience, observation, or mental model so retrieval and consolidation stay honest.",
    AREA_OPERATIONS: "Use retain to store extracted facts, recall to retrieve, and reflect when deep synthesis is needed instead of a lookup.",
    AREA_BANKS: "Scope memories into banks with a mission and disposition so context stays bounded and purposeful.",
    AREA_RETRIEVAL: "Run semantic, keyword, graph and temporal retrieval in parallel and merge by reciprocal rank fusion.",
    AREA_CONSOLIDATION: "Consolidate many memories into evidence-backed observations and mental models without silently discarding history.",
    AREA_INTEGRATION: "Wire retain/recall/reflect into the agent loop and expose them as MCP tools for explicit control.",
}

_ANTI_DEFS: Dict[str, Dict[str, str]] = {
    "memory_untyped": {
        "description": "A memory stored without a type, so it cannot be retrieved or consolidated correctly",
        "affirm": r"memory stored without a type|untyped memory|memory with no memory type",
        "guard": r"memory typed as|world fact|experience|observation|mental model",
    },
    "retain_unextracted": {
        "description": "A retain call that stores raw content without extracting entities, time series and relationships",
        "affirm": r"retain that stores raw content|retain without extraction|retain with no extraction",
        "guard": r"retain with extraction|retain extracts|entities and relationships extracted",
    },
    "recall_single_strategy": {
        "description": "A recall that uses only one retrieval strategy, so relevant memories are missed",
        "affirm": r"recall with a single strategy|recall using only one strategy|single-strategy recall",
        "guard": r"recall with multiple strategies|parallel retrieval|rank fusion",
    },
    "reflect_missing": {
        "description": "A deep question answered by recall lookup instead of reflect synthesis",
        "affirm": r"deep question answered by recall|reflect needed but recall used|synthesis needed but only recall",
        "guard": r"reflect used|reflect synthesis|reflect operation",
    },
    "bank_unscoped": {
        "description": "Memories stored in a shared unscoped bank, so context leaks across agents or projects",
        "affirm": r"memories in a shared unscoped bank|unscoped bank|bank with no scope|bank with no mission",
        "guard": r"\bscoped bank\b|bank with a mission|per-agent bank|per-repo bank",
    },
    "consolidation_silent": {
        "description": "Consolidation that discards historical memories without preserving the evidence trail",
        "affirm": r"consolidation that discards history|silent consolidation|observations formed by discarding",
        "guard": r"evidence-backed consolidation|consolidation preserves history|consolidation with provenance",
    },
}

ANTI_PATTERNS: Dict[str, str] = {k: v["description"] for k, v in _ANTI_DEFS.items()}

# Concern-keyword sets for classify_pattern_area, most-specific first.
_AREA_KEYWORDS: List[Tuple[str, Tuple[str, ...]]] = [
    (AREA_CONSOLIDATION, ("consolidat", "observation", "mental model", "synthesize", "synthesis", "evidence-backed")),
    (AREA_RETRIEVAL, ("retrieval", "recall", "semantic", "keyword", "bm25", "graph retrieval", "temporal", "rank fusion", "cross-encoder")),
    (AREA_OPERATIONS, ("retain", "recall", "reflect", "store", "retrieve", "the three operations")),
    (AREA_BANKS, ("bank", "banks", "mission", "disposition", "scope", "scoped")),
    (AREA_INTEGRATION, ("integration", "mcp", "sdk", "agent loop", "wrap_anthropic", "litellm")),
    (AREA_MEMORY_TYPES, ("memory type", "world fact", "experience", "observation", "mental model", "memory types")),
]

MEMORY_TYPES = ("world_fact", "experience", "observation", "mental_model")
OPERATIONS = ("retain", "recall", "reflect")
RETRIEVAL_STRATEGIES = ("semantic", "keyword", "graph", "temporal")


def _check_anti(defs: Dict[str, str], text: str) -> bool:
    """Return True if an anti-pattern fires: affirm matches and guard does not."""
    if not re.search(defs["affirm"], text, re.IGNORECASE):
        return False
    return not re.search(defs["guard"], text, re.IGNORECASE)


def classify_pattern_area(concern: str) -> str:
    """Classify a concern into a Hindsight pattern area.

    Matches the concern against the per-area keyword sets, most-specific
    first. Defaults to ``memory_types`` — the foundational area — when no
    keyword matches.
    """
    s = concern.strip().lower()
    for area, keywords in _AREA_KEYWORDS:
        if any(kw in s for kw in keywords):
            return area
    return AREA_MEMORY_TYPES


def select_idiom(area: str) -> str:
    """Return the recommended technique for a pattern area."""
    return IDIOMS.get(area, IDIOMS[AREA_MEMORY_TYPES])


def detect_anti_pattern(text: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, defs in _ANTI_DEFS.items():
        if _check_anti(defs, text):
            hits.append(name)
    return sorted(hits)


# --- executable distillations --------------------------------------------

def memory_type_decision(content: str) -> Dict[str, object]:
    """Decide the Hindsight memory type for content.

    Mirrors Hindsight's memory types: **world facts** (facts about the
    world), **experiences** (the agent's own experiences),
    **observations** (consolidated, evidence-backed beliefs), and
    **mental models** (learned understanding synthesized from
    observations and facts).

    Args:
        content: the memory content text.

    Returns:
        A dict: ``{"memory_type", "reason"}``.
    """
    c = str(content or "").strip().lower()
    if not c:
        return {"memory_type": "world_fact", "reason": "empty content; default to a world fact"}
    if "mental model" in c or ("synthes" in c and "understanding" in c):
        return {"memory_type": "mental_model",
                "reason": "learned understanding synthesized from observations and facts"}
    if any(k in c for k in ("observe", "consolidated", "evidence-backed", "belief formed from")):
        return {"memory_type": "observation",
                "reason": "consolidated, evidence-backed belief formed from many memories"}
    if any(k in c for k in ("i ", "my ", "i touched", "i did", "i tried", "experience", "the agent's own")):
        return {"memory_type": "experience",
                "reason": "the agent's own experience"}
    return {"memory_type": "world_fact", "reason": "a fact about the world"}


def operation_decision(goal: str) -> str:
    """Decide the Hindsight operation for a goal.

    Mirrors Hindsight's three operations: ``retain`` (store/extract
    information), ``recall`` (retrieve memories for a lookup), and
    ``reflect`` (deep synthesis that forms new connections).

    Args:
        goal: a description of the goal.

    Returns:
        One of ``retain``, ``recall``, ``reflect``.
    """
    g = str(goal or "").strip().lower()
    if any(k in g for k in ("store", "retain", "save", "push", "add memory", "record")):
        return {"operation": "retain", "reason": "Decide the Hindsight operation for a goal."}
    if any(k in g for k in ("reflect", "synthesize", "deep", "analyze", "think", "understand", "form connections")):
        return {"operation": "reflect", "reason": "Decide the Hindsight operation for a goal."}
    return {"operation": "recall", "reason": "Decide the Hindsight operation for a goal."}


def bank_decision(scope: str) -> Dict[str, object]:
    """Decide the Hindsight bank scoping.

    Mirrors Hindsight's banks: scoped containers with a mission and
    disposition. A per-agent or per-project scope yields a dedicated
    bank; a shared/global scope is flagged.

    Args:
        scope: a description of the intended scope.

    Returns:
        A dict: ``{"scoped", "bank", "reason"}``.
    """
    s = str(scope or "").strip().lower()
    scoped_markers = ("per-agent", "per agent", "per-repo", "per repo", "user-", "project-", "tenant")
    shared_markers = ("shared", "global", "all", "common")
    if any(k in s for k in scoped_markers):
        return {"scoped": True, "bank": s,
                "reason": "per-agent/per-project scope; a dedicated bank with a mission"}
    if not s or all(k in shared_markers for k in s.split()) or s in shared_markers:
        return {"scoped": False, "bank": "shared",
                "reason": "shared/global scope; memories would leak across agents or projects"}
    return {"scoped": True, "bank": s or "default",
            "reason": "explicit scope; a dedicated bank bounded by its mission"}


def retrieval_strategy_decision(query: str) -> List[str]:
    """Decide which Hindsight retrieval strategies apply to a query.

    Mirrors Hindsight's four parallel recall strategies: **semantic**
    (vector similarity), **keyword** (BM25 exact matching), **graph**
    (entity/temporal/causal links), and **temporal** (time-range
    filtering).

    Args:
        query: the recall query.

    Returns:
        A list of the applicable strategy names (subset of the four).
    """
    q = str(query or "").strip().lower()
    strategies: List[str] = ["semantic", "keyword"]
    if any(k in q for k in ("when", "time", "date", "june", "july", "yesterday", "last ", "history", "temporal")):
        strategies.append("temporal")
    if any(k in q for k in ("relation", "relationship", "cause", "causal", "entity", "connect", "graph", "link", "why")):
        strategies.append("graph")
    return {"retrieval_strategy": strategies, "reason": "Decide which Hindsight retrieval strategies apply to a query."}


def recall_fusion_decision(strategies: List[str]) -> Dict[str, object]:
    """Decide the recall merge for a set of retrieval strategies.

    Mirrors Hindsight's recall merge: individual strategy results are
    merged by reciprocal rank fusion and a cross-encoder reranker, then
    trimmed to the token budget.

    Args:
        strategies: the retrieval strategies that produced results.

    Returns:
        A dict: ``{"fused", "method", "reason"}``.
    """
    strats = [s for s in (strategies or []) if s]
    if len(strats) <= 1:
        return {"fused": False, "method": "direct",
                "reason": "only one strategy; results returned directly without rank fusion"}
    return {"fused": True, "method": "reciprocal_rank_fusion",
            "reason": f"{len(strats)} strategies merged by reciprocal rank fusion and cross-encoder reranking"}


def consolidation_decision(memories: int, preserve_history: bool = True) -> Dict[str, object]:
    """Decide the consolidation action for a set of memories.

    Mirrors Hindsight's consolidation: many memories are consolidated
    into evidence-backed observations and mental models. History must be
    preserved (not silently discarded) so the evidence trail survives.

    Args:
        memories: the number of memories to consolidate.
        preserve_history: whether to preserve the underlying history.

    Returns:
        A dict: ``{"should_consolidate", "preserve", "reason"}``.
    """
    if memories < 2:
        return {"should_consolidate": False, "preserve": preserve_history,
                "reason": "fewer than two memories; consolidation would be premature"}
    if not preserve_history:
        return {"should_consolidate": True, "preserve": False,
                "reason": "consolidation would discard history; preserve the evidence trail first"}
    return {"should_consolidate": True, "preserve": True,
            "reason": f"{memories} memories; consolidate into evidence-backed observations, preserving history"}


def mental_model_decision(should_model: bool) -> Dict[str, object]:
    """Decide the mental-model formation decision.

    Mirrors Hindsight's mental models: a synthesized, higher-order
    understanding formed from many observations and experiences.

    Args:
        should_model: whether to form a mental model.

    Returns:
        A dict: ``{"form", "reason"}``.
    """
    if should_model:
        return {"form": True,
                "reason": "form a mental model; a synthesized understanding of the evidence"}
    return {"form": False,
            "reason": "no mental model; keep the evidence as observations and experiences"}


def reflection_depth_decision(depth: str) -> str:
    """Decide the reflection depth.

    Mirrors Hindsight's reflect operation: the depth of reflection over
    retrieved memories — ``surface``, ``deep``, or ``full``.

    Args:
        depth: the reflection depth description.

    Returns:
        One of ``surface``, ``deep``, ``full``.
    """
    d = str(depth or "").strip().lower()
    if "full" in d or "thorough" in d:
        return {"reflection_depth": "full", "reason": "Decide the reflection depth."}
    if "deep" in d or "thorough" in d:
        return {"reflection_depth": "deep", "reason": "Decide the reflection depth."}
    return {"reflection_depth": "surface", "reason": "Decide the reflection depth."}


def token_budget_decision(budget: int, default: int = 4000) -> Dict[str, object]:
    """Decide the recall token-budget trim.

    Mirrors Hindsight's recall token-budget trim: recall results are
    trimmed to a token budget so the context stays bounded.

    Args:
        budget: the configured token budget.
        default: the default budget when none is given.

    Returns:
        A dict: ``{"bounded", "budget", "reason"}``.
    """
    b = budget if budget and budget > 0 else default
    if b <= 0:
        return {"bounded": False, "budget": b,
                "reason": "no token budget; recall is unbounded"}
    return {"bounded": True, "budget": b,
            "reason": f"recall trimmed to a {b}-token budget so the context stays bounded"}


def bank_mission_decision(has_mission: bool) -> Dict[str, object]:
    """Decide the Hindsight bank-mission decision.

    Mirrors Hindsight's banks: each memory bank carries a mission or
    scope directive that shapes what is retained and recalled.

    Args:
        has_mission: whether the bank has a mission directive.

    Returns:
        A dict: ``{"mission", "reason"}``.
    """
    if has_mission:
        return {"mission": True,
                "reason": "bank has a mission directive shaping what is retained and recalled"}
    return {"mission": False,
            "reason": "bank has no mission directive; retention and recall are unscoped"}


def directive_decision(has_directive: bool) -> Dict[str, object]:
    """Decide the Hindsight directive decision.

    Mirrors Hindsight's directives API: directives steer memory
    operations (what to retain, recall, and reflect) for a bank.

    Args:
        has_directive: whether a directive is set.

    Returns:
        A dict: ``{"directed", "reason"}``.
    """
    if has_directive:
        return {"directed": True,
                "reason": "directive set; memory operations are steered for the bank"}
    return {"directed": False,
            "reason": "no directive; memory operations run without steering"}


def entity_link_decision(linked: bool) -> Dict[str, object]:
    """Decide the Hindsight entity-link decision.

    Mirrors Hindsight's entity linking: memories are linked to their
    entities so recall can traverse the entity graph.

    Args:
        linked: whether memories are entity-linked.

    Returns:
        A dict: ``{"linked", "reason"}``.
    """
    if linked:
        return {"linked": True,
                "reason": "memories entity-linked; recall can traverse the entity graph"}
    return {"linked": False,
            "reason": "memories not entity-linked; recall cannot traverse the entity graph"}


def bank_lifecycle_decision(managed: bool) -> Dict[str, object]:
    """Decide the Hindsight bank-lifecycle decision.

    Mirrors Hindsight's BanksAPI: banks are created, deleted, and
    managed as named memory scopes.

    Args:
        managed: whether banks are managed through their lifecycle.

    Returns:
        A dict: ``{"managed", "reason"}``.
    """
    if managed:
        return {"managed": True,
                "reason": "banks managed through create/delete lifecycle; memory scopes are explicit"}
    return {"managed": False,
            "reason": "banks not managed through a lifecycle; memory scopes are implicit"}


def async_ops_decision(async_ops: bool) -> Dict[str, object]:
    """Decide the Hindsight async-ops decision.

    Mirrors Hindsight's client: every operation has an async variant
    (aretain, arecall, areflect) for concurrent memory use.

    Args:
        async_ops: whether async operation variants are used.

    Returns:
        A dict: ``{"async", "reason"}``.
    """
    if async_ops:
        return {"async": True,
                "reason": "async operation variants used; memory ops run concurrently"}
    return {"async": False,
            "reason": "sync operation variants used; memory ops run one at a time"}


def namespace_decision(namespaced: bool) -> Dict[str, object]:
    """Decide the Hindsight namespace decision.

    Mirrors Hindsight's client wrapper: operations are organized into
    namespaces (banks, mental_models, directives) for clear access.

    Args:
        namespaced: whether operations are organized into namespaces.

    Returns:
        A dict: ``{"namespaced", "reason"}``.
    """
    if namespaced:
        return {"namespaced": True,
                "reason": "operations organized into namespaces; access is clear and grouped"}
    return {"namespaced": False,
            "reason": "operations not namespaced; access is flat and ungrouped"}


def bank_create_decision(created: bool) -> Dict[str, object]:
    """Decide the Hindsight bank-create decision.

    Mirrors Hindsight's BanksAPI: a bank is created to hold a unit of
    memory before memories are written into it.

    Args:
        created: whether a bank is created.

    Returns:
        A dict: ``{"created", "reason"}``.
    """
    if created:
        return {"created": True,
                "reason": "bank created; it holds a unit of memory for writes"}
    return {"created": False,
            "reason": "no bank created; there is no unit to hold memories"}


def embedded_daemon_decision(embedded: bool) -> Dict[str, object]:
    """Decide the Hindsight embedded-daemon decision.

    Mirrors Hindsight's HindsightEmbedded: the embedded client starts
    a daemon automatically on first use and manages its lifecycle.

    Args:
        embedded: whether the embedded client (auto-started daemon) is used.

    Returns:
        A dict: ``{"embedded", "reason"}``.
    """
    if embedded:
        return {"embedded": True,
                "reason": "embedded client used; the daemon auto-starts on first use"}
    return {"embedded": False,
            "reason": "embedded client not used; the daemon is not auto-started"}


def memory_strategy_decision(retain: bool) -> Dict[str, object]:
    """Decide the Hindsight memory-strategy decision.

    Mirrors Hindsight's model: memories are retained into a bank and
    recalled on demand, so retain and recall are the two halves of the
    strategy.

    Args:
        retain: whether the retain half of the strategy is used.

    Returns:
        A dict: ``{"retain", "reason"}``.
    """
    if retain:
        return {"retain": True,
                "reason": "retain half used; memories are written into the bank"}
    return {"retain": False,
            "reason": "retain half not used; no memories are written into the bank"}


def api_namespace_decision(namespace: str) -> Dict[str, object]:
    """Decide the api_namespace_decision decision.

Mirrors Hindsight's client wrapper: the client is organized into
namespaced APIs (banks, mental models, directives, memories).

    Args:
        namespace: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    choices = {
        "bank": "BanksAPI manages memory banks",
        "mental_model": "MentalModelsAPI manages mental models",
        "directive": "DirectivesAPI manages directives",
        "memory": "MemoriesAPI manages memories",
    }
    key = namespace.strip().lower()
    return {"namespace": key,
            "reason": choices.get(key, "unrecognised namespace; routed to the generic client path")}



def mental_model_update_decision(updating: bool) -> Dict[str, object]:
    """Decide the mental_model_update_decision decision.

Mirrors Hindsight's MentalModelsAPI: mental models can be updated in
place.

    Args:
        updating: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if updating:
        return {"updating": True,
                "reason": "MentalModelsAPI updates an existing mental model in place"}
    return {"updating": False,
            "reason": "mental model is read, not updated in place"}



def client_bootstrap_decision(remote: bool) -> Dict[str, object]:
    """Decide the client_bootstrap_decision decision.

Mirrors Hindsight's HindsightClient: it can connect to the remote API
or use the embedded daemon.

    Args:
        remote: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if remote:
        return {"remote": True,
                "reason": "HindsightClient connects to the remote API"}
    return {"remote": False,
            "reason": "HindsightClient uses the embedded daemon"}


def bank_disposition_decision(disposed: bool) -> Dict[str, object]:
    """Decide the bank_disposition_decision decision.

Mirrors Hindsight's BanksAPI: a bank's disposition (traits that shape
retrieval) can be set.

    Args:
        disposed: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if disposed:
        return {"disposed": True,
                "reason": "BanksAPI.set_disposition sets the bank disposition"}
    return {"disposed": False,
            "reason": "bank disposition not set; retrieval uses defaults"}



def mental_model_refresh_decision(refreshed: bool) -> Dict[str, object]:
    """Decide the mental_model_refresh_decision decision.

Mirrors Hindsight's MentalModelsAPI: a mental model can be refreshed.

    Args:
        refreshed: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if refreshed:
        return {"refreshed": True,
                "reason": "MentalModelsAPI.refresh refreshes a mental model"}
    return {"refreshed": False,
            "reason": "mental model not refreshed; stale content may persist"}



def memory_list_decision(listed: bool) -> Dict[str, object]:
    """Decide the memory_list_decision decision.

Mirrors Hindsight's MemoriesAPI: memories are listed within a bank.

    Args:
        listed: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if listed:
        return {"listed": True,
                "reason": "MemoriesAPI.list lists memories within a bank"}
    return {"listed": False,
            "reason": "memories not listed; retrieval by id only"}


# --- review -------------------------------------------------------------

@dataclass(frozen=True)
class HindsightReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_hindsight_code(text: str) -> HindsightReview:
    """Review a Hindsight concern or snippet deterministically."""
    area = classify_pattern_area(text)
    anti = tuple(detect_anti_pattern(text))
    return HindsightReview(area=area, anti_patterns=anti, idiom=select_idiom(area))


def format_review(review: HindsightReview) -> str:
    """Render a HindsightReview as a short deterministic report."""
    lines = [f"Hindsight review — area: {review.area}"]
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
