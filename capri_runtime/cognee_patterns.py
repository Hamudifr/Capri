"""Cognee patterns core (S773).

Deterministic, stdlib-only model of topoteretes/cognee — the
open-source AI memory platform that turns documents, code and
conversations into a self-hosted knowledge graph. The adoptable
deterministic core is the **classification, idiom selection,
anti-pattern detection, review, and executable distillation**
machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(text)`` -> documented
  anti-patterns (ingestion_skipped, extraction_missing, retrieval_single_context,
  distillation_uncurated, provenance_lost, storage_unbounded);
* ``memory_operation_decision(goal)`` -> the operation (remember /
  cognify / recall / distill);
* ``ingestion_path_decision(source)`` -> the ingestion path (text /
  code / session);
* ``retrieval_context_decision(query)`` -> the retrieval context
  (graph / vector / code);
* ``extraction_target_decision(content)`` -> the extraction target
  (entities / relationships / chunks);
* ``distillation_decision(session)`` -> the session-distillation
  decision;
* ``provenance_decision(fact)`` -> the provenance-tracking decision;
* ``CogneeReview`` / ``review_cognee_code(text)`` -> a deterministic
  review; ``format_review(review)`` renders it.

Grounded in the preserved source (``skills/cognee/``): README, tasks,
memory/entries.py, low_level.py. Deterministic, offline, stdlib-only.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

__all__ = [
    "AREA_OPERATIONS", "AREA_INGESTION", "AREA_RETRIEVAL", "AREA_EXTRACTION",
    "AREA_DISTILLATION", "AREA_STORAGE",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "MEMORY_OPERATIONS", "INGESTION_PATHS", "RETRIEVAL_CONTEXTS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "memory_operation_decision", "ingestion_path_decision",
    "retrieval_context_decision", "extraction_target_decision",
    "distillation_decision", "provenance_decision",
    "cognify_target_decision", "symbol_graph_decision",
    "vector_index_decision",
    "distillation_scope_decision", "chunk_decision", "graph_context_decision",
    "graph_schema_decision", "graph_spec_decision", "ingest_decision",
    "query_mode_decision",
    "entry_type_decision", "remember_decision", "session_pin_decision",
    "CogneeReview", "review_cognee_code", "format_review",
    "lazy_export_decision",
    "pipeline_stage_decision",
    "improve_stage_decision",
    "memory_entry_kind_decision",
    "scope_normalization_decision",
    "feedback_entry_decision",
]

AREA_OPERATIONS = "operations"
AREA_INGESTION = "ingestion"
AREA_RETRIEVAL = "retrieval"
AREA_EXTRACTION = "extraction"
AREA_DISTILLATION = "distillation"
AREA_STORAGE = "storage"

PATTERN_AREAS: Dict[str, str] = {
    AREA_OPERATIONS: 'Operations: remember (store), cognify (ingest to graph), recall (retrieve), distill (session lessons)',
    AREA_INGESTION: 'Ingestion: text, code and session ingestion paths into the knowledge graph',
    AREA_RETRIEVAL: 'Retrieval: graph, vector, and code context selection at query time',
    AREA_EXTRACTION: 'Extraction: entities, relationships and chunks extracted from ingested content',
    AREA_DISTILLATION: 'Distillation: curating accepted session lessons into permanent memory',
    AREA_STORAGE: 'Storage: persistent memory storage and provenance for derived facts',
}

IDIOMS: Dict[str, str] = {
    AREA_OPERATIONS: "Use remember to store, cognify to build the graph, recall to retrieve context, and distill to curate session lessons.",
    AREA_INGESTION: "Route each source to its ingestion path — text to entities/relationships/chunks, code to a symbol graph.",
    AREA_RETRIEVAL: "Select graph, vector, or code context at query time and inspect the retrieved evidence before answering.",
    AREA_EXTRACTION: "Extract entities, relationships and searchable chunks so the graph is queryable and grounded.",
    AREA_DISTILLATION: "Distill only accepted session lessons into permanent memory, never raw noise.",
    AREA_STORAGE: "Store derived facts with provenance so every fact traces back to its source.",
}

_ANTI_DEFS: Dict[str, Dict[str, str]] = {
    "ingestion_skipped": {
        "description": "Content stored without ingestion, so it never becomes queryable graph memory",
        "affirm": r"content stored without ingestion|skip ingestion|store without cognifying|store without ingestion",
        "guard": r"cognified|ingested into the graph|ingestion completed",
    },
    "extraction_missing": {
        "description": "Ingested content with no entity/relationship/chunk extraction, leaving an empty graph",
        "affirm": r"ingested content with no extraction|no entity extraction|no relationship extraction|no chunking",
        "guard": r"entities and relationships extracted|extracted entities|chunks extracted",
    },
    "retrieval_single_context": {
        "description": "A query answered from a single retrieval context, missing relevant graph or code context",
        "affirm": r"query answered from a single context|retrieval with one context|only vector retrieval",
        "guard": r"graph and vector context|hybrid retrieval|graph/vector/code context",
    },
    "distillation_uncurated": {
        "description": "Session distillation that keeps raw noise instead of curating accepted lessons",
        "affirm": r"distillation that keeps raw noise|uncurated distillation|distill everything from the session",
        "guard": r"curated distillation|distill accepted lessons|distillation curates",
    },
    "provenance_lost": {
        "description": "A derived fact stored without provenance, so it cannot be traced to its source",
        "affirm": r"derived fact with no provenance|fact stored without provenance|provenance dropped",
        "guard": r"provenance tracked|provenance preserved|traces back to source",
    },
    "storage_unbounded": {
        "description": "Memory storage with no bound or cleanup, so stale facts accumulate unbounded",
        "affirm": r"memory storage with no bound|storage with no cleanup|unbounded memory storage|no cleanup of memory",
        "guard": r"bounded storage|cleanup pipeline|storage cleanup|retention policy",
    },
}

ANTI_PATTERNS: Dict[str, str] = {k: v["description"] for k, v in _ANTI_DEFS.items()}

# Concern-keyword sets for classify_pattern_area, most-specific first.
_AREA_KEYWORDS: List[Tuple[str, Tuple[str, ...]]] = [
    (AREA_DISTILLATION, ("distill", "distillation", "session lesson", "curate", "session distillation")),
    (AREA_EXTRACTION, ("extract", "extraction", "entity", "relationship", "chunk", "chunking", "entities")),
    (AREA_INGESTION, ("ingest", "ingestion", "cognify", "cognified", "ingestion path", "remember")),
    (AREA_RETRIEVAL, ("retrieval", "recall", "retrieve", "graph context", "vector context", "code context", "search")),
    (AREA_STORAGE, ("storage", "store", "persist", "provenance", "retention", "cleanup", "memory storage")),
    (AREA_OPERATIONS, ("operation", "remember", "cognify", "recall", "distill", "memory operation")),
]

MEMORY_OPERATIONS = ("remember", "cognify", "recall", "distill")
INGESTION_PATHS = ("text", "code", "session")
RETRIEVAL_CONTEXTS = ("graph", "vector", "code")


def _check_anti(defs: Dict[str, str], text: str) -> bool:
    """Return True if an anti-pattern fires: affirm matches and guard does not."""
    if not re.search(defs["affirm"], text, re.IGNORECASE):
        return False
    return not re.search(defs["guard"], text, re.IGNORECASE)


def classify_pattern_area(concern: str) -> str:
    """Classify a concern into a Cognee pattern area.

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
    """Decide the Cognee memory operation for a goal.

    Mirrors Cognee's main operations: ``remember`` (store content or
    code), ``cognify`` (ingest into the knowledge graph), ``recall``
    (retrieve context), and ``distill`` (curate session lessons into
    permanent memory).

    Args:
        goal: a description of the goal.

    Returns:
        One of ``remember``, ``cognify``, ``recall``, ``distill``.
    """
    g = str(goal or "").strip().lower()
    if any(k in g for k in ("distill", "session lesson", "curate", "distillation")):
        return {"memory_operation": "distill", "reason": "Decide the Cognee memory operation for a goal."}
    if any(k in g for k in ("recall", "retrieve", "search", "query", "look up")):
        return {"memory_operation": "recall", "reason": "Decide the Cognee memory operation for a goal."}
    if any(k in g for k in ("cognify", "ingest", "build graph", "extract graph", "to graph")):
        return {"memory_operation": "cognify", "reason": "Decide the Cognee memory operation for a goal."}
    if any(k in g for k in ("remember", "store", "save", "persist", "add memory")):
        return {"memory_operation": "remember", "reason": "Decide the Cognee memory operation for a goal."}
    return {"memory_operation": "remember", "reason": "Decide the Cognee memory operation for a goal."}


def ingestion_path_decision(source: str) -> str:
    """Decide the Cognee ingestion path for a source.

    Mirrors Cognee's ingestion paths: **text** (documents →
    entities/relationships/chunks), **code** (symbols and dependencies
    graph), and **session** (conversation distillation).

    Args:
        source: a description of the ingested source.

    Returns:
        One of ``text``, ``code``, ``session``.
    """
    s = str(source or "").strip().lower()
    if any(k in s for k in ("code", "source code", "repository", "symbol", "function", "class", "git")):
        return {"ingestion_path": "code", "reason": "Decide the Cognee ingestion path for a source."}
    if any(k in s for k in ("session", "conversation", "chat", "dialog", "agent run")):
        return {"ingestion_path": "session", "reason": "Decide the Cognee ingestion path for a source."}
    return {"ingestion_path": "text", "reason": "Decide the Cognee ingestion path for a source."}


def retrieval_context_decision(query: str) -> List[str]:
    """Decide which Cognee retrieval contexts apply to a query.

    Mirrors Cognee's query-time context selection: **graph** (entities
    and relationships), **vector** (semantic similarity), and **code**
    (symbol/dependency context).

    Args:
        query: the recall/retrieval query.

    Returns:
        A list of the applicable context names (subset of the three).
    """
    q = str(query or "").strip().lower()
    contexts: List[str] = ["graph", "vector"]
    if any(k in q for k in ("code", "function", "symbol", "class", "dependency", "repo", "api", "implementation")):
        contexts.append("code")
    return {"retrieval_context": contexts, "reason": "Decide which Cognee retrieval contexts apply to a query."}


def extraction_target_decision(content: str) -> List[str]:
    """Decide the Cognee extraction targets for content.

    Mirrors Cognee's extraction: **entities**, **relationships**, and
    **chunks** (searchable text segments) are extracted so the graph is
    queryable and grounded.

    Args:
        content: the ingested content text.

    Returns:
        A list of the extraction targets (entities / relationships /
        chunks).
    """
    c = str(content or "").strip().lower()
    if not c:
        return {"extraction_target": ["entities", "relationships", "chunks"], "reason": "Decide the Cognee extraction targets for content."}
    targets: List[str] = []
    if any(k in c for k in ("entity", "entity:", "person", "concept", "product", "organization")):
        targets.append("entities")
    if any(k in c for k in ("relationship", "relation", "connects", "depends", "related to", "->")):
        targets.append("relationships")
    if any(k in c for k in ("chunk", "segment", "paragraph", "section", "passage")):
        targets.append("chunks")
    if not targets:
        targets = ["entities", "relationships", "chunks"]
    return {"extraction_target": targets, "reason": "Decide the Cognee extraction targets for content."}


def distillation_decision(session_content: str) -> Dict[str, object]:
    """Decide the session-distillation action.

    Mirrors Cognee's session distillation: accepted lessons are curated
    into permanent memory; raw noise is not. Distillation is warranted
    when the session contains reusable lessons.

    Args:
        session_content: the session content or a description of it.

    Returns:
        A dict: ``{"should_distill", "reason"}``.
    """
    s = str(session_content or "").strip().lower()
    if not s:
        return {"should_distill": False, "reason": "empty session; nothing to distill"}
    lesson_markers = ("lesson", "learned", "fix", "decision", "convention", "rule", "takeaway", "pattern")
    noise_markers = ("raw transcript", "verbatim", "noise", "chit-chat", "small talk")
    if any(k in s for k in noise_markers) and not any(k in s for k in lesson_markers):
        return {"should_distill": False, "reason": "session is raw noise without reusable lessons"}
    if any(k in s for k in lesson_markers):
        return {"should_distill": True, "reason": "session contains reusable lessons; curate them into permanent memory"}
    return {"should_distill": False, "reason": "session has no clear reusable lessons to distill"}


def provenance_decision(fact: str) -> Dict[str, object]:
    """Decide the provenance-tracking action for a derived fact.

    Mirrors Cognee's provenance: every derived fact must trace back to
    its source so it can be verified and debugged.

    Args:
        fact: the derived fact or a description of how it was derived.

    Returns:
        A dict: ``{"should_track", "reason"}``.
    """
    f = str(fact or "").strip().lower()
    if not f:
        return {"should_track": False, "reason": "empty fact; nothing to track"}
    if any(k in f for k in ("derived", "extracted", "inferred", "summarized", "generated", "concluded")):
        return {"should_track": True, "reason": "derived fact; track provenance so it traces back to its source"}
    return {"should_track": True, "reason": "fact; record provenance for verification and debugging"}


def cognify_target_decision(target: str) -> Dict[str, object]:
    """Decide the cognify target.

    Mirrors Cognee's cognify operation: the target that gets turned into
    a knowledge graph — a document, a codebase, or a session.

    Args:
        target: the cognify target description.

    Returns:
        A dict: ``{"target", "reason"}``.
    """
    t = str(target or "").strip().lower()
    if not t:
        return {"target": None, "reason": "no cognify target; nothing to turn into a graph"}
    if "code" in t or "repo" in t or "function" in t or "symbol" in t:
        return {"target": "code", "reason": f"cognify the code target {target!r} into a symbol graph"}
    if "session" in t or "conversation" in t or "chat" in t:
        return {"target": "session", "reason": f"cognify the session target {target!r} into a graph"}
    return {"target": "text", "reason": f"cognify the text target {target!r} into a knowledge graph"}


def symbol_graph_decision(is_code: bool) -> Dict[str, object]:
    """Decide the symbol-graph decision.

    Mirrors Cognee's code ingestion: code is cognified into a symbol
    graph (symbols and dependencies) rather than an entity graph.

    Args:
        is_code: whether the source is code.

    Returns:
        A dict: ``{"symbol_graph", "reason"}``.
    """
    if is_code:
        return {"symbol_graph": True,
                "reason": "code source; cognify into a symbol and dependency graph"}
    return {"symbol_graph": False,
            "reason": "non-code source; cognify into an entity and relationship graph"}


def vector_index_decision(needs_vector: bool) -> Dict[str, object]:
    """Decide the vector-index decision.

    Mirrors Cognee's storage: a vector index is built over the chunks
    so semantic retrieval is possible.

    Args:
        needs_vector: whether a vector index is needed.

    Returns:
        A dict: ``{"indexed", "reason"}``.
    """
    if needs_vector:
        return {"indexed": True,
                "reason": "vector index built over the chunks; semantic retrieval is possible"}
    return {"indexed": False,
            "reason": "no vector index; retrieval is limited to the graph context"}


def distillation_scope_decision(scope: str) -> Dict[str, object]:
    """Decide the Cognee distillation-scope decision.

    Mirrors Cognee's distillation: distilled knowledge is scoped to the
    graph or to the session it was drawn from.

    Args:
        scope: the distillation scope description.

    Returns:
        A dict: ``{"scope", "reason"}``.
    """
    s = str(scope or "").strip().lower()
    if "graph" in s:
        return {"scope": "graph",
                "reason": "distillation scoped to the graph; it is graph-backed and durable"}
    if "session" in s:
        return {"scope": "session",
                "reason": "distillation scoped to the session; it is session-cache-backed"}
    return {"scope": "graph",
            "reason": f"unspecified scope {scope!r}; defaulting to graph-backed"}


def chunk_decision(chunked: bool) -> Dict[str, object]:
    """Decide the Cognee chunking decision.

    Mirrors Cognee's ingestion: source content is chunked before
    cognify and indexing so the graph and vector store have units to
    operate on.

    Args:
        chunked: whether the content is chunked.

    Returns:
        A dict: ``{"chunked", "reason"}``.
    """
    if chunked:
        return {"chunked": True,
                "reason": "content chunked before cognify; the graph and index have units to operate on"}
    return {"chunked": False,
            "reason": "content not chunked; cognify and indexing operate on unsegmented text"}


def graph_context_decision(graph_context: bool) -> Dict[str, object]:
    """Decide the Cognee graph-context decision.

    Mirrors Cognee's retrieval context: the graph context (graph-backed
    rather than session-cache-backed) is returned for grounded retrieval.

    Args:
        graph_context: whether graph context is returned for retrieval.

    Returns:
        A dict: ``{"graph_context", "reason"}``.
    """
    if graph_context:
        return {"graph_context": True,
                "reason": "graph context returned; retrieval is grounded in the graph"}
    return {"graph_context": False,
            "reason": "no graph context; retrieval is not grounded in the graph"}


def graph_schema_decision(has_schema: bool) -> Dict[str, object]:
    """Decide the Cognee graph-schema decision.

    Mirrors Cognee's graph models: a GraphSchemaSpec declares the
    graph schema so the graph model is well-typed.

    Args:
        has_schema: whether a graph schema is declared.

    Returns:
        A dict: ``{"schema", "reason"}``.
    """
    if has_schema:
        return {"schema": True,
                "reason": "graph schema declared; the graph model is well-typed"}
    return {"schema": False,
            "reason": "no graph schema; the graph model is untyped"}


def graph_spec_decision(specified: bool) -> Dict[str, object]:
    """Decide the Cognee graph-spec decision.

    Mirrors Cognee's graph spec: the graph spec is converted to a JSON
    schema so the graph model can be serialized and validated.

    Args:
        specified: whether the graph spec is specified.

    Returns:
        A dict: ``{"specified", "reason"}``.
    """
    if specified:
        return {"specified": True,
                "reason": "graph spec specified; it is converted to a JSON schema for the model"}
    return {"specified": False,
            "reason": "graph spec not specified; the graph model has no serialized schema"}


def ingest_decision(ingested: bool) -> Dict[str, object]:
    """Decide the Cognee ingestion decision.

    Mirrors Cognee's ingestion: source content flows through the
    add+cognify ingestion path before it reaches the graph and index.

    Args:
        ingested: whether the content is ingested.

    Returns:
        A dict: ``{"ingested", "reason"}``.
    """
    if ingested:
        return {"ingested": True,
                "reason": "content ingested through the add+cognify path into the graph and index"}
    return {"ingested": False,
            "reason": "content not ingested; it never reaches the graph or index"}


def query_mode_decision(mode: str) -> str:
    """Decide the Cognee query mode.

    Mirrors Cognee: a query can run in different modes (graph, vector,
    hybrid) over the knowledge graph and index.

    Args:
        mode: the query mode description.

    Returns:
        One of ``graph``, ``vector``, ``hybrid``, or ``default``.
    """
    m = str(mode or "").strip().lower()
    if "graph" in m:
        return {"query_mode": "graph", "reason": "Decide the Cognee query mode."}
    if "vector" in m:
        return {"query_mode": "vector", "reason": "Decide the Cognee query mode."}
    if "hybrid" in m or "both" in m:
        return {"query_mode": "hybrid", "reason": "Decide the Cognee query mode."}
    return {"query_mode": "default", "reason": "Decide the Cognee query mode."}


def entry_type_decision(entry_type: str) -> str:
    """Decide the Cognee entry-type decision.

    Mirrors Cognee's entries: each memory entry carries a literal
    ``type`` discriminator so remember() can route rich structured
    payloads.

    Args:
        entry_type: the entry type description.

    Returns:
        The lowercased entry type, or ``generic`` if unspecified.
    """
    t = str(entry_type or "").strip().lower()
    return {"entry_type": t if t else "generic", "reason": "Decide the Cognee entry-type decision."}


def remember_decision(remember: bool) -> Dict[str, object]:
    """Decide the Cognee remember decision.

    Mirrors Cognee's remember/recall model: content is remembered into
    the graph/index and recalled on demand.

    Args:
        remember: whether the remember half is used.

    Returns:
        A dict: ``{"remember", "reason"}``.
    """
    if remember:
        return {"remember": True,
                "reason": "remember half used; content is written into the graph/index"}
    return {"remember": False,
            "reason": "remember half not used; content is not written into the graph/index"}


def session_pin_decision(pinned: bool) -> Dict[str, object]:
    """Decide the Cognee session-pin decision.

    Mirrors Cognee's SessionNodeSetEntry: the first entry that pins a
    node on the session sets the pin; later entries must match it.

    Args:
        pinned: whether a node is pinned on the session.

    Returns:
        A dict: ``{"pinned", "reason"}``.
    """
    if pinned:
        return {"pinned": True,
                "reason": "node pinned on the session; later entries must match the pin"}
    return {"pinned": False,
            "reason": "node not pinned on the session; the pin is not established"}


def lazy_export_decision(lazy: bool) -> Dict[str, object]:
    """Decide the lazy_export_decision decision.

Mirrors Cognee's low-level module: names resolve lazily through
``__getattr__``.

    Args:
        lazy: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if lazy:
        return {"lazy": True,
                "reason": "cognee resolves names lazily through low_level __getattr__"}
    return {"lazy": False,
            "reason": "names are resolved eagerly at import time"}



def pipeline_stage_decision(stage: str) -> Dict[str, object]:
    """Decide the pipeline_stage_decision decision.

Mirrors Cognee's cognify() pipeline: classify -> extract chunks ->
extract graph -> summarize -> add data points.

    Args:
        stage: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    choices = {
        "classify": "documents.classify_documents classifies input documents",
        "extract_chunks": "documents.extract_chunks_from_documents splits documents",
        "extract_graph": "graph.extract_graph_from_data builds the graph",
        "summarize": "summarization.summarize_text summarises content",
        "add_data_points": "storage.add_data_points stores the results",
    }
    key = stage.strip().lower()
    return {"stage": key,
            "reason": choices.get(key, "unrecognised pipeline stage; not part of cognify()")}



def improve_stage_decision(improving: bool) -> Dict[str, object]:
    """Decide the improve_stage_decision decision.

Mirrors Cognee's improve() stages: they chain the memify tasks over
existing data.

    Args:
        improving: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if improving:
        return {"improving": True,
                "reason": "improve() runs the memify-chained tasks over existing data"}
    return {"improving": False,
            "reason": "no improve stage; only the cognify pipeline runs"}


def memory_entry_kind_decision(kind: str) -> Dict[str, object]:
    """Decide the memory_entry_kind_decision decision.

Mirrors Cognee's memory entries: QA, Trace, Feedback and SkillRun
entry kinds are supported.

    Args:
        kind: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    choices = {
        "qa": "QAEntry stores question-answer memory",
        "trace": "TraceEntry stores trace memory",
        "feedback": "FeedbackEntry stores feedback memory",
        "skill_run": "SkillRunEntry stores skill-run memory",
    }
    key = kind.strip().lower()
    return {"kind": key,
            "reason": choices.get(key, "unrecognised memory entry kind; not a MEMORY_ENTRY_TYPE")}



def scope_normalization_decision(normalized: bool) -> Dict[str, object]:
    """Decide the scope_normalization_decision decision.

Mirrors Cognee's entries: a scope is normalized to the valid scope
set.

    Args:
        normalized: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if normalized:
        return {"normalized": True,
                "reason": "normalize_scope maps the scope to the valid scope set"}
    return {"normalized": False,
            "reason": "scope not normalized; deprecated aliases may remain"}



def feedback_entry_decision(recorded: bool) -> Dict[str, object]:
    """Decide the feedback_entry_decision decision.

Mirrors Cognee's entries: a FeedbackEntry records feedback memory.

    Args:
        recorded: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if recorded:
        return {"recorded": True,
                "reason": "FeedbackEntry records feedback memory"}
    return {"recorded": False,
            "reason": "no feedback entry recorded"}


# --- review -------------------------------------------------------------

@dataclass(frozen=True)
class CogneeReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_cognee_code(text: str) -> CogneeReview:
    """Review a Cognee concern or snippet deterministically."""
    area = classify_pattern_area(text)
    anti = tuple(detect_anti_pattern(text))
    return CogneeReview(area=area, anti_patterns=anti, idiom=select_idiom(area))


def format_review(review: CogneeReview) -> str:
    """Render a CogneeReview as a short deterministic report."""
    lines = [f"Cognee review — area: {review.area}"]
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
