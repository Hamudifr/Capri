"""Mem0 patterns core (S775).

Deterministic, stdlib-only model of mem0ai/mem0 — the memory layer for
personalized AI: ADD-only extraction, entity linking, multi-signal
retrieval and temporal reasoning. The adoptable deterministic core is
the **classification, idiom selection, anti-pattern detection,
review, and executable distillation** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(text)`` -> documented
  anti-patterns (extraction_overwriting, entity_unlinked,
  retrieval_single_signal, temporal_ignored, level_unscoped,
  deletion_unaudited);
* ``memory_operation_decision(goal)`` -> the operation (add / search /
  get / update / delete);
* ``extraction_strategy_decision(content)`` -> the extraction strategy
  (additive / update / delete);
* ``entity_linking_decision(content)`` -> the entity-linking decision;
* ``retrieval_signal_decision(query)`` -> the retrieval signals
  (semantic / bm25 / entity);
* ``temporal_ranking_decision(query)`` -> the temporal-ranking
  decision;
* ``memory_level_decision(scope)`` -> the memory level (user / session
  / agent);
* ``Mem0Review`` / ``review_mem0_code(text)`` -> a deterministic
  review; ``format_review(review)`` renders it.

Grounded in the preserved source (``skills/mem0/``): base.py,
main.py, storage.py, entity_extraction.py, README. Deterministic,
offline, stdlib-only.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

__all__ = [
    "AREA_OPERATIONS", "AREA_EXTRACTION", "AREA_ENTITIES", "AREA_RETRIEVAL",
    "AREA_TEMPORALITY", "AREA_LEVELS",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "MEMORY_OPERATIONS", "RETRIEVAL_SIGNALS", "MEMORY_LEVELS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "memory_operation_decision", "extraction_strategy_decision",
    "entity_linking_decision", "retrieval_signal_decision",
    "temporal_ranking_decision", "memory_level_decision",
    "update_strategy_decision", "search_filter_decision",
    "memory_pruning_decision",
    "vector_store_decision", "history_decision", "entity_extraction_decision",
    "entity_type_decision", "batch_extraction_decision",
    "generic_entity_decision", "add_scope_decision",
    "memory_get_decision", "memory_type_decision", "history_record_decision",
    "Mem0Review", "review_mem0_code", "format_review",
    "entity_source_decision",
    "entity_span_decision",
    "entity_batch_decision",
    "search_param_decision",
    "entity_collection_decision",
    "memory_async_decision",
]

AREA_OPERATIONS = "operations"
AREA_EXTRACTION = "extraction"
AREA_ENTITIES = "entities"
AREA_RETRIEVAL = "retrieval"
AREA_TEMPORALITY = "temporality"
AREA_LEVELS = "levels"

PATTERN_AREAS: Dict[str, str] = {
    AREA_OPERATIONS: 'Operations: add, search, get, update, delete over the memory store',
    AREA_EXTRACTION: 'Extraction: single-pass ADD-only extraction that accumulates memories without overwriting',
    AREA_ENTITIES: 'Entities: entity extraction and linking across memories for retrieval boosting',
    AREA_RETRIEVAL: 'Retrieval: semantic + BM25 keyword + entity matching scored in parallel and fused',
    AREA_TEMPORALITY: 'Temporality: time-aware retrieval ranking the right dated instance for a query',
    AREA_LEVELS: 'Levels: multi-level memory scoped to user, session, or agent state',
}

IDIOMS: Dict[str, str] = {
    AREA_OPERATIONS: "Use add to store, search to retrieve, get to fetch by id, update to revise, and delete to remove — each with explicit scope.",
    AREA_EXTRACTION: "Use single-pass ADD-only extraction so memories accumulate and nothing is silently overwritten.",
    AREA_ENTITIES: "Extract and link entities across memories to boost retrieval for entity-aware queries.",
    AREA_RETRIEVAL: "Score semantic, BM25 keyword, and entity signals in parallel and fuse them.",
    AREA_TEMPORALITY: "Rank the right dated instance for queries about current state, past events, and upcoming plans.",
    AREA_LEVELS: "Scope memory to user, session, or agent level so context stays bounded and personalized.",
}

_ANTI_DEFS: Dict[str, Dict[str, str]] = {
    "extraction_overwriting": {
        "description": "An extraction that overwrites prior memories instead of accumulating them",
        "affirm": r"extraction that overwrites|overwrite prior memories|update-delete extraction|extraction overwrites",
        "guard": r"add-only extraction|additive extraction|memories accumulate|single-pass add",
    },
    "entity_unlinked": {
        "description": "Extracted entities not linked across memories, losing the retrieval boost",
        "affirm": r"entities not linked|entity extraction without linking|unlinked entities|no entity linking",
        "guard": r"entities linked|entity linking|linked across memories",
    },
    "retrieval_single_signal": {
        "description": "A retrieval scored on a single signal, missing the fused multi-signal combination",
        "affirm": r"retrieval on a single signal|only semantic retrieval|only bm25|single-signal retrieval",
        "guard": r"multi-signal retrieval|fused retrieval|semantic and bm25|parallel signals",
    },
    "temporal_ignored": {
        "description": "A time-aware query ranked without temporal reasoning, picking the wrong dated instance",
        "affirm": r"time-aware query without temporal|temporal query with no ranking|ignore the dated instance|no temporal reasoning",
        "guard": r"temporal reasoning|time-aware ranking|dated instance ranked",
    },
    "level_unscoped": {
        "description": "Memory stored without a user/session/agent scope, leaking context across levels",
        "affirm": r"memory stored without a scope|memory with no level|unscoped memory|no user/session/agent scope",
        "guard": r"scoped to user|scoped to session|scoped to agent|memory level set",
    },
    "deletion_unaudited": {
        "description": "A memory deleted without an audit trail, so the removal cannot be traced or reversed",
        "affirm": r"memory deleted without audit|deletion with no audit|unaudited deletion|delete with no record",
        "guard": r"audited deletion|deletion audit trail|delete recorded|history preserved",
    },
}

ANTI_PATTERNS: Dict[str, str] = {k: v["description"] for k, v in _ANTI_DEFS.items()}

# Concern-keyword sets for classify_pattern_area, most-specific first.
_AREA_KEYWORDS: List[Tuple[str, Tuple[str, ...]]] = [
    (AREA_TEMPORALITY, ("temporal", "time-aware", "dated instance", "past events", "upcoming plans", "current state", "time ranking")),
    (AREA_ENTITIES, ("entity", "entities", "entity linking", "entity extraction", "linked across")),
    (AREA_EXTRACTION, ("extraction", "extract", "add-only", "additive", "single-pass", "overwrite", "accumulate")),
    (AREA_LEVELS, ("level", "levels", "user level", "session level", "agent level", "scope", "multi-level", "personalized")),
    (AREA_RETRIEVAL, ("retrieval", "search", "retrieve", "bm25", "semantic", "multi-signal", "fused", "ranking")),
    (AREA_OPERATIONS, ("operation", "add", "search", "get", "update", "delete", "memory operation")),
]

MEMORY_OPERATIONS = ("add", "search", "get", "update", "delete")
RETRIEVAL_SIGNALS = ("semantic", "bm25", "entity")
MEMORY_LEVELS = ("user", "session", "agent")


def _check_anti(defs: Dict[str, str], text: str) -> bool:
    """Return True if an anti-pattern fires: affirm matches and guard does not."""
    if not re.search(defs["affirm"], text, re.IGNORECASE):
        return False
    return not re.search(defs["guard"], text, re.IGNORECASE)


def classify_pattern_area(concern: str) -> str:
    """Classify a concern into a Mem0 pattern area.

    Matches the concern against the per-area keyword sets, most-specific
    first. Defaults to ``operations`` — the foundational area — when no
    keyword matches.
    """
    s = concern.strip().lower()
    for area, keywords in _AREA_KEYWORDS:
        if any(kw in s for kw in keywords):
            return area
    return AREA_OPERATIONS


def select_idiom(area: str) -> str:
    """Return the recommended technique for a pattern area."""
    return IDIOMS.get(area, IDIOMS[AREA_OPERATIONS])


def detect_anti_pattern(text: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, defs in _ANTI_DEFS.items():
        if _check_anti(defs, text):
            hits.append(name)
    return sorted(hits)


# --- executable distillations --------------------------------------------

def memory_operation_decision(goal: str) -> str:
    """Decide the Mem0 memory operation for a goal.

    Mirrors Mem0's operations: ``add`` (store/extract), ``search``
    (retrieve), ``get`` (fetch by id), ``update`` (revise), and
    ``delete`` (remove).

    Args:
        goal: a description of the goal.

    Returns:
        One of ``add``, ``search``, ``get``, ``update``, ``delete``.
    """
    g = str(goal or "").strip().lower()
    if any(k in g for k in ("delete", "remove", "forget")):
        return {"memory_operation": "delete", "reason": "Decide the Mem0 memory operation for a goal."}
    if any(k in g for k in ("update", "revise", "edit", "modify")):
        return {"memory_operation": "update", "reason": "Decide the Mem0 memory operation for a goal."}
    if any(k in g for k in ("get", "fetch", "by id", "lookup id")):
        return {"memory_operation": "get", "reason": "Decide the Mem0 memory operation for a goal."}
    if any(k in g for k in ("search", "retrieve", "query", "look up", "find")):
        return {"memory_operation": "search", "reason": "Decide the Mem0 memory operation for a goal."}
    if any(k in g for k in ("add", "store", "save", "remember", "insert")):
        return {"memory_operation": "add", "reason": "Decide the Mem0 memory operation for a goal."}
    return {"memory_operation": "add", "reason": "Decide the Mem0 memory operation for a goal."}


def extraction_strategy_decision(content: str) -> str:
    """Decide the Mem0 extraction strategy for content.

    Mirrors Mem0's ADD-only extraction: a single-pass additive
    strategy where memories accumulate and nothing is overwritten. An
    update/delete strategy is the anti-pattern.

    Args:
        content: the content to extract from.

    Returns:
        ``"additive"`` (the ADD-only default) or ``"overwrite"`` when
        the content implies replacing prior memories.
    """
    c = str(content or "").strip().lower()
    if any(k in c for k in ("overwrite", "replace", "update the memory", "delete the old", "set instead of add")):
        return {"extraction_strategy": "overwrite", "reason": "Decide the Mem0 extraction strategy for content."}
    return {"extraction_strategy": "additive", "reason": "Decide the Mem0 extraction strategy for content."}


def entity_linking_decision(content: str) -> Dict[str, object]:
    """Decide the entity-linking action for content.

    Mirrors Mem0's entity linking: entities are extracted, embedded,
    and linked across memories for retrieval boosting. Content with
    identifiable entities warrants linking.

    Args:
        content: the content text.

    Returns:
        A dict: ``{"should_link", "reason"}``.
    """
    c = str(content or "").strip().lower()
    if not c:
        return {"should_link": False, "reason": "empty content; nothing to link"}
    entity_markers = ("person", "user", "customer", "product", "organization", "company",
                      "place", "concept", "named", "entity")
    if any(k in c for k in entity_markers):
        return {"should_link": True, "reason": "identifiable entities; extract and link them across memories"}
    return {"should_link": True, "reason": "content; extract entities and link them for retrieval boosting"}


def retrieval_signal_decision(query: str) -> List[str]:
    """Decide the Mem0 retrieval signals for a query.

    Mirrors Mem0's multi-signal retrieval: **semantic** (vector),
    **bm25** (keyword), and **entity** matching are scored in parallel
    and fused.

    Args:
        query: the retrieval query.

    Returns:
        A list of the applicable signals (subset of the three).
    """
    q = str(query or "").strip().lower()
    signals: List[str] = ["semantic", "bm25"]
    if any(k in q for k in ("who", "entity", "person", "organization", "product", "which user", "which agent")):
        signals.append("entity")
    return {"retrieval_signal": signals, "reason": "Decide the Mem0 retrieval signals for a query."}


def temporal_ranking_decision(query: str) -> Dict[str, object]:
    """Decide the temporal-ranking action for a query.

    Mirrors Mem0's temporal reasoning: time-aware retrieval ranks the
    right dated instance for queries about current state, past events,
    and upcoming plans.

    Args:
        query: the query text.

    Returns:
        A dict: ``{"time_aware", "reason"}``.
    """
    q = str(query or "").strip().lower()
    temporal_markers = ("when", "what was", "what did", "last ", "previously", "history",
                        "past", "upcoming", "future", "as of", "yesterday", "tomorrow", "in 20")
    if any(k in q for k in temporal_markers):
        return {"time_aware": True,
                "reason": "time-aware query; rank the right dated instance (current, past, or upcoming)"}
    return {"time_aware": False, "reason": "current-state query; no temporal ranking needed"}


def memory_level_decision(scope: str) -> str:
    """Decide the Mem0 memory level for a scope.

    Mirrors Mem0's multi-level memory: **user**, **session**, or
    **agent** scope. An unscoped memory is flagged.

    Args:
        scope: a description of the intended scope.

    Returns:
        One of ``user``, ``session``, ``agent``, or ``unscoped``.
    """
    s = str(scope or "").strip().lower()
    if not s or s in ("global", "shared", "all", "none"):
        return {"memory_level": "unscoped", "reason": "Decide the Mem0 memory level for a scope."}
    if any(k in s for k in ("session", "conversation", "chat", "turn")):
        return {"memory_level": "session", "reason": "Decide the Mem0 memory level for a scope."}
    if any(k in s for k in ("agent", "bot", "assistant", "runtime")):
        return {"memory_level": "agent", "reason": "Decide the Mem0 memory level for a scope."}
    if any(k in s for k in ("user", "customer", "person", "profile")):
        return {"memory_level": "user", "reason": "Decide the Mem0 memory level for a scope."}
    return {"memory_level": "user", "reason": "Decide the Mem0 memory level for a scope."}


def update_strategy_decision(strategy: str) -> Dict[str, object]:
    """Decide the update strategy for a changed fact.

    Mirrors Mem0's operations on an existing memory: update it in place,
    delete it, or add a new one rather than overwriting blindly.

    Args:
        strategy: the update strategy description.

    Returns:
        A dict: ``{"strategy", "reason"}``.
    """
    s = str(strategy or "").strip().lower()
    if "delete" in s or "remove" in s or "forget" in s:
        return {"strategy": "delete",
                "reason": "delete the stale memory; ADD-only means nothing is overwritten"}
    if "update" in s or "modify" in s or "amend" in s:
        return {"strategy": "update",
                "reason": "update the existing memory in place; the fact changed"}
    if "add" in s or "append" in s or "new" in s:
        return {"strategy": "add",
                "reason": "add a new memory; the fact is new, not a change"}
    return {"strategy": "add", "reason": "default to add; ADD-only keeps memories accumulating"}


def search_filter_decision(filters: int) -> Dict[str, object]:
    """Decide the search-filter decision.

    Mirrors Mem0's search: filters narrow the search to a memory level
    or entity set before retrieval.

    Args:
        filters: the number of active search filters.

    Returns:
        A dict: ``{"filtered", "reason"}``.
    """
    if filters <= 0:
        return {"filtered": False,
                "reason": "no search filters; the search spans all memories at the level"}
    return {"filtered": True,
            "reason": f"{filters} search filter(s); narrow the search to the matching memories"}


def memory_pruning_decision(pruning: bool) -> Dict[str, object]:
    """Decide the memory-pruning decision.

    Mirrors Mem0's deletion auditing: pruning must be audited so
    deleted memories are traceable, never silent.

    Args:
        pruning: whether pruning is enabled.

    Returns:
        A dict: ``{"audited", "reason"}``.
    """
    if pruning:
        return {"audited": True,
                "reason": "pruning enabled; every deletion is audited and traceable"}
    return {"audited": False,
            "reason": "no pruning; memories accumulate without deletion"}


def vector_store_decision(vectorized: bool) -> Dict[str, object]:
    """Decide the Mem0 vector-store decision.

    Mirrors Mem0's storage: memories are embedded and stored in a
    vector store for semantic retrieval alongside the graph store.

    Args:
        vectorized: whether memories are embedded into a vector store.

    Returns:
        A dict: ``{"vectorized", "reason"}``.
    """
    if vectorized:
        return {"vectorized": True,
                "reason": "memories embedded into a vector store for semantic retrieval"}
    return {"vectorized": False,
            "reason": "memories not embedded; there is no vector store for semantic retrieval"}


def history_decision(tracked: bool) -> Dict[str, object]:
    """Decide the Mem0 history decision.

    Mirrors Mem0's storage: the history table records each memory
    change (old_memory, new_memory) so updates are auditable.

    Args:
        tracked: whether memory history is tracked.

    Returns:
        A dict: ``{"tracked", "reason"}``.
    """
    if tracked:
        return {"tracked": True,
                "reason": "memory history tracked; each change records old and new values"}
    return {"tracked": False,
            "reason": "memory history not tracked; updates are not auditable"}


def entity_extraction_decision(extracted: bool) -> Dict[str, object]:
    """Decide the Mem0 entity-extraction decision.

    Mirrors Mem0's entity extraction: entities are extracted from
    memories and linked so retrieval can traverse the entity graph.

    Args:
        extracted: whether entities are extracted from memories.

    Returns:
        A dict: ``{"extracted", "reason"}``.
    """
    if extracted:
        return {"extracted": True,
                "reason": "entities extracted and linked; retrieval can traverse the entity graph"}
    return {"extracted": False,
            "reason": "entities not extracted; retrieval cannot traverse an entity graph"}


def entity_type_decision(entity_type: str) -> Dict[str, object]:
    """Decide the Mem0 entity-type decision.

    Mirrors Mem0's entity extraction: each extracted entity carries a
    type (a spaCy label) classifying what kind of entity it is.

    Args:
        entity_type: the entity type description.

    Returns:
        A dict: ``{"typed", "reason"}``.
    """
    t = str(entity_type or "").strip()
    if not t:
        return {"typed": False, "entity_type": None,
                "reason": "no entity type; the entity is unclassified"}
    return {"typed": True, "entity_type": t,
            "reason": f"entity typed {t!r}; the entity is classified"}


def batch_extraction_decision(batched: bool) -> Dict[str, object]:
    """Decide the Mem0 batch-extraction decision.

    Mirrors Mem0's entity extraction: extraction can be batched via
    ``nlp.pipe`` for throughput over many documents.

    Args:
        batched: whether extraction is batched.

    Returns:
        A dict: ``{"batched", "reason"}``.
    """
    if batched:
        return {"batched": True,
                "reason": "extraction batched via nlp.pipe; throughput over many documents"}
    return {"batched": False,
            "reason": "extraction runs one document at a time; throughput is lower"}


def generic_entity_decision(generic: bool) -> Dict[str, object]:
    """Decide the Mem0 generic-entity decision.

    Mirrors Mem0's entity extraction: generic terms are filtered out
    so only useful named entities are kept in the entity graph.

    Args:
        generic: whether the entity is a generic term.

    Returns:
        A dict: ``{"generic", "reason"}``.
    """
    if generic:
        return {"generic": True,
                "reason": "entity is a generic term; it is filtered out of the entity graph"}
    return {"generic": False,
            "reason": "entity is a useful named entity; it is kept in the entity graph"}


def add_scope_decision(scope: str) -> str:
    """Decide the Mem0 add-scope decision.

    Mirrors Mem0's ``add``: a memory is added within a scope, such as
    ``user`` or ``session``, so retrieval is scoped correctly.

    Args:
        scope: the add scope description.

    Returns:
        One of ``user``, ``session``, or ``global``.
    """
    s = str(scope or "").strip().lower()
    if "session" in s:
        return {"add_scope": "session", "reason": "Decide the Mem0 add-scope decision."}
    if "user" in s:
        return {"add_scope": "user", "reason": "Decide the Mem0 add-scope decision."}
    return {"add_scope": "global", "reason": "Decide the Mem0 add-scope decision."}


def memory_get_decision(retrieved: bool) -> Dict[str, object]:
    """Decide the Mem0 memory-get decision.

    Mirrors Mem0's MemoryBase: a memory can be retrieved by ID, or all
    memories retrieved via get_all.

    Args:
        retrieved: whether a memory is retrieved by ID.

    Returns:
        A dict: ``{"retrieved", "reason"}``.
    """
    if retrieved:
        return {"retrieved": True,
                "reason": "memory retrieved by ID; the specific memory is loaded"}
    return {"retrieved": False,
            "reason": "memory not retrieved by ID; get_all is used instead"}


def memory_type_decision(memory_type: str) -> str:
    """Decide the Mem0 memory-type decision.

    Mirrors Mem0's MemoryType: a memory has a type enum that classifies
    its content (for example user, session, or entity memory).

    Args:
        memory_type: the memory type description.

    Returns:
        The lowercased memory type, or ``general`` if unspecified.
    """
    t = str(memory_type or "").strip().lower()
    return {"memory_type": t if t else "general", "reason": "Decide the Mem0 memory-type decision."}


def history_record_decision(recorded: bool) -> Dict[str, object]:
    """Decide the Mem0 history-record decision.

    Mirrors Mem0's storage: memory history and messages are recorded in
    SQLite tables so changes are tracked over time.

    Args:
        recorded: whether history is recorded.

    Returns:
        A dict: ``{"recorded", "reason"}``.
    """
    if recorded:
        return {"recorded": True,
                "reason": "history recorded; memory and message changes are tracked"}
    return {"recorded": False,
            "reason": "history not recorded; memory changes are not tracked"}


def entity_source_decision(source: str) -> Dict[str, object]:
    """Decide the entity_source_decision decision.

Mirrors Mem0's entity extraction: candidates come from NER, technical
identifiers, proper names, quoted spans and topic phrases.

    Args:
        source: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    choices = {
        "ner": "_add_ner_candidates extracts named entities",
        "identifier": "_add_technical_identifier_candidates extracts technical identifiers",
        "proper_name": "_add_proper_name_candidates extracts proper names",
        "quoted": "_add_quoted_candidates extracts quoted spans",
        "topic": "_add_topic_phrase_candidates extracts topic phrases",
    }
    key = source.strip().lower()
    return {"source": key,
            "reason": choices.get(key, "unrecognised entity source; no candidate extractor matched")}



def entity_span_decision(overlapping: bool) -> Dict[str, object]:
    """Decide the entity_span_decision decision.

Mirrors Mem0's entity extraction: overlapping candidate spans are
resolved by ``_resolve_candidates``.

    Args:
        overlapping: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if overlapping:
        return {"overlapping": True,
                "reason": "overlapping entity spans resolved by _resolve_candidates"}
    return {"overlapping": False,
            "reason": "entity spans do not overlap; resolution is a pass-through"}



def entity_batch_decision(batched: bool) -> Dict[str, object]:
    """Decide the entity_batch_decision decision.

Mirrors Mem0's batch extraction: many texts are processed in fixed
size batches.

    Args:
        batched: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if batched:
        return {"batched": True,
                "reason": "extract_entities_batch processes many texts in fixed-size batches"}
    return {"batched": False,
            "reason": "entities extracted one document at a time"}


def search_param_decision(bounded: bool) -> Dict[str, object]:
    """Decide the search_param_decision decision.

Mirrors Mem0's search validation: threshold and top_k bound the
retrieval.

    Args:
        bounded: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if bounded:
        return {"bounded": True,
                "reason": "_validate_search_params bounds retrieval by threshold and top_k"}
    return {"bounded": False,
            "reason": "search params not validated; retrieval unbounded"}



def entity_collection_decision(derived: bool) -> Dict[str, object]:
    """Decide the entity_collection_decision decision.

Mirrors Mem0's main: an entity collection name is derived from the
provider and collection.

    Args:
        derived: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if derived:
        return {"derived": True,
                "reason": "_entity_collection_name derives the collection from provider and name"}
    return {"derived": False,
            "reason": "entity collection not derived; default collection used"}



def memory_async_decision(async_mode: bool) -> Dict[str, object]:
    """Decide the memory_async_decision decision.

Mirrors Mem0's main: the Memory class is sync, AsyncMemory is async.

    Args:
        async_mode: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if async_mode:
        return {"async_mode": True,
                "reason": "AsyncMemory provides the async memory interface"}
    return {"async_mode": False,
            "reason": "Memory provides the sync memory interface"}


# --- review -------------------------------------------------------------

@dataclass(frozen=True)
class Mem0Review:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_mem0_code(text: str) -> Mem0Review:
    """Review a Mem0 concern or snippet deterministically."""
    area = classify_pattern_area(text)
    anti = tuple(detect_anti_pattern(text))
    return Mem0Review(area=area, anti_patterns=anti, idiom=select_idiom(area))


def format_review(review: Mem0Review) -> str:
    """Render a Mem0Review as a short deterministic report."""
    lines = [f"Mem0 review — area: {review.area}"]
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
