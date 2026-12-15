"""LlamaIndex patterns core (S786).

Deterministic, stdlib-only model of run-llama/llama_index — the
open-source framework for building agentic applications and RAG: an
ingestion pipeline (parsing, chunking, transformation, indexing), a
query engine (retrieval, synthesis), agents, and a plugin ecosystem.
The adoptable deterministic core is the **classification, idiom
selection, anti-pattern detection, review, and executable distillation**
machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(text)`` -> documented
  anti-patterns (chunk_unsized, index_unbuilt, retrieval_ungrounded,
  synthesis_unreferenced, agent_toolless, integration_unpinned);
* ``ingestion_step_decision(step)`` -> the ingestion pipeline step;
* ``chunk_strategy_decision(strategy)`` -> the chunking strategy;
* ``index_decision(indexed)`` -> the index decision;
* ``retrieval_decision(grounded)`` -> the retrieval decision;
* ``synthesis_decision(referenced)`` -> the synthesis decision;
* ``agent_tool_decision(tooled)`` -> the agent-tool decision;
* ``LlamaIndexReview`` / ``review_llamaindex_code(text)`` -> a
  deterministic review; ``format_review(review)`` renders it.

Grounded in the preserved source (``skills/llamaindex/``): README.
Deterministic, offline, stdlib-only.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_INGESTION", "AREA_CHUNKING", "AREA_INDEXING", "AREA_RETRIEVAL",
    "AREA_SYNTHESIS", "AREA_AGENTS",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "INGESTION_STEPS", "CHUNK_STRATEGIES",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "ingestion_step_decision", "chunk_strategy_decision", "index_decision",
    "retrieval_decision", "synthesis_decision", "agent_tool_decision",
    "node_parser_decision", "query_pipeline_decision", "vector_store_decision",
    "chunk_size_decision", "retriever_decision", "query_engine_decision",
    "parse_decision", "benchmark_decision", "rag_application_decision",
    "liteparse_decision", "document_agent_decision", "agentic_consumer_decision",
    "LlamaIndexReview", "review_llamaindex_code", "format_review",
    "integration_scope_decision",
    "index_structure_decision",
    "parse_split_decision",
    "data_connector_decision",
    "retrieval_interface_decision",
    "integration_count_decision",
]

AREA_INGESTION = "ingestion"
AREA_CHUNKING = "chunking"
AREA_INDEXING = "indexing"
AREA_RETRIEVAL = "retrieval"
AREA_SYNTHESIS = "synthesis"
AREA_AGENTS = "agents"

PATTERN_AREAS: Dict[str, str] = {
    AREA_INGESTION: "Ingestion: the pipeline that loads documents (parsing) into the index",
    AREA_CHUNKING: "Chunking: splitting documents into indexable chunks with a strategy",
    AREA_INDEXING: "Indexing: building the vector/structured index over the chunks",
    AREA_RETRIEVAL: "Retrieval: fetching the relevant chunks for a query",
    AREA_SYNTHESIS: "Synthesis: composing the retrieved chunks into a grounded answer",
    AREA_AGENTS: "Agents: tool-using agents built on the index and query engine",
}

IDIOMS: Dict[str, str] = {
    AREA_INGESTION: "Parse documents through the ingestion pipeline before indexing.",
    AREA_CHUNKING: "Chunk documents with a strategy (size, structure) that fits the retrieval.",
    AREA_INDEXING: "Build the index over the chunks so retrieval has something to fetch.",
    AREA_RETRIEVAL: "Retrieve the relevant chunks so synthesis is grounded in context.",
    AREA_SYNTHESIS: "Synthesize the answer from the retrieved chunks, referencing them.",
    AREA_AGENTS: "Give agents tools over the index and query engine so they can act.",
}

_ANTI_DEFS: Dict[str, Dict[str, str]] = {
    "chunk_unsized": {
        "description": "Documents chunked with no strategy, so chunks are ill-suited for retrieval",
        "affirm": r"documents chunked with no strategy|chunking without a strategy|unsized chunks",
        "guard": r"chunking with a strategy|chunk strategy defined|sized chunks",
    },
    "index_unbuilt": {
        "description": "Chunks that are not indexed, so retrieval has nothing to fetch",
        "affirm": r"chunks not indexed|index not built|no index over the chunks",
        "guard": r"chunks indexed|index built|index over the chunks",
    },
    "retrieval_ungrounded": {
        "description": "A query answered without retrieving chunks, so the answer is ungrounded",
        "affirm": r"query answered without retrieval|no retrieval for the query|answer not grounded in retrieval",
        "guard": r"query with retrieval|retrieval grounds the answer|grounded in retrieved chunks",
    },
    "synthesis_unreferenced": {
        "description": "A synthesized answer with no reference to the retrieved chunks, so it is untraceable",
        "affirm": r"answer with no reference to chunks|synthesis not referenced|unreferenced synthesis",
        "guard": r"answer references the chunks|synthesis referenced|grounded synthesis",
    },
    "agent_toolless": {
        "description": "An agent with no tools over the index, so it cannot act on the data",
        "affirm": r"agent with no tools|agent without tools|toolless agent",
        "guard": r"agent with tools|tools over the index|agent tooled",
    },
    "integration_unpinned": {
        "description": "An integration or plugin with no pinned version, so the pipeline is not reproducible",
        "affirm": r"integration with no pinned version|unpinned integration|plugin not pinned",
        "guard": r"pinned integration|version-pinned plugin|integration pinned",
    },
}

ANTI_PATTERNS: Dict[str, str] = {k: v["description"] for k, v in _ANTI_DEFS.items()}

INGESTION_STEPS = ("load", "parse", "transform", "chunk", "index")
CHUNK_STRATEGIES = ("size", "structure", "sentence", "recursive", "semantic")

_AREA_KEYWORDS: List[Tuple[str, Tuple[str, ...]]] = [
    (AREA_AGENTS, ("agent", "agents", "tool", "tools", "act on the data")),
    (AREA_SYNTHESIS, ("synthesis", "synthesize", "compose", "answer", "reference the chunks")),
    (AREA_RETRIEVAL, ("retrieve", "retrieval", "fetch chunks", "relevant chunks", "grounded in context")),
    (AREA_INDEXING, ("index", "indexing", "build the index", "vector index", "index over chunks")),
    (AREA_CHUNKING, ("chunk", "chunking", "chunk strategy", "split documents", "chunk size")),
    (AREA_INGESTION, ("ingest", "ingestion", "parse", "parsing", "load documents", "pipeline")),
]


def _check_anti(defs: Dict[str, str], text: str) -> bool:
    if not re.search(defs["affirm"], text, re.IGNORECASE):
        return False
    return not re.search(defs["guard"], text, re.IGNORECASE)


def classify_pattern_area(concern: str) -> str:
    """Classify a concern into a LlamaIndex pattern area, most-specific first.

    Defaults to ``ingestion`` — the foundational pipeline activity —
    when no keyword matches.
    """
    s = concern.strip().lower()
    for area, keywords in _AREA_KEYWORDS:
        if any(kw in s for kw in keywords):
            return area
    return AREA_INGESTION


def select_idiom(area: str) -> str:
    """Return the recommended technique for a pattern area."""
    return IDIOMS.get(area, IDIOMS[AREA_INGESTION])


def detect_anti_pattern(text: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, defs in _ANTI_DEFS.items():
        if _check_anti(defs, text):
            hits.append(name)
    return sorted(hits)


# --- executable distillations --------------------------------------------

def ingestion_step_decision(step: str) -> str:
    """Decide the LlamaIndex ingestion step.

    Mirrors LlamaIndex's ingestion pipeline: load, parse, transform,
    chunk, index.

    Args:
        step: the ingestion step description.

    Returns:
        One of the ingestion steps, defaulting to ``parse``.
    """
    s = str(step or "").strip().lower()
    if "load" in s:
        return {"ingestion_step": "load", "reason": "Decide the LlamaIndex ingestion step."}
    if "parse" in s:
        return {"ingestion_step": "parse", "reason": "Decide the LlamaIndex ingestion step."}
    if "transform" in s or "clean" in s or "normalize" in s:
        return {"ingestion_step": "transform", "reason": "Decide the LlamaIndex ingestion step."}
    if "index" in s:
        return {"ingestion_step": "index", "reason": "Decide the LlamaIndex ingestion step."}
    if "chunk" in s or "split" in s:
        return {"ingestion_step": "chunk", "reason": "Decide the LlamaIndex ingestion step."}
    return {"ingestion_step": "parse", "reason": "Decide the LlamaIndex ingestion step."}


def chunk_strategy_decision(strategy: str) -> str:
    """Decide the LlamaIndex chunk strategy.

    Mirrors LlamaIndex's chunking: size, structure, sentence, recursive,
    semantic.

    Args:
        strategy: the chunking strategy description.

    Returns:
        One of the chunk strategies, defaulting to ``size``.
    """
    s = str(strategy or "").strip().lower()
    if "structure" in s or "structure-aware" in s:
        return {"chunk_strategy": "structure", "reason": "Decide the LlamaIndex chunk strategy."}
    if "sentence" in s:
        return {"chunk_strategy": "sentence", "reason": "Decide the LlamaIndex chunk strategy."}
    if "recursive" in s:
        return {"chunk_strategy": "recursive", "reason": "Decide the LlamaIndex chunk strategy."}
    if "semantic" in s:
        return {"chunk_strategy": "semantic", "reason": "Decide the LlamaIndex chunk strategy."}
    return {"chunk_strategy": "size", "reason": "Decide the LlamaIndex chunk strategy."}


def index_decision(indexed: bool) -> Dict[str, object]:
    """Decide the LlamaIndex index decision.

    Mirrors LlamaIndex's indexing: the index is built over the chunks.

    Args:
        indexed: whether the index is built.

    Returns:
        A dict: ``{"indexed", "reason"}``.
    """
    if indexed:
        return {"indexed": True, "reason": "index built over the chunks; retrieval has something to fetch"}
    return {"indexed": False, "reason": "index not built; retrieval has nothing to fetch"}


def retrieval_decision(grounded: bool) -> Dict[str, object]:
    """Decide the LlamaIndex retrieval decision.

    Mirrors LlamaIndex's retrieval: the query is answered from retrieved
    chunks.

    Args:
        grounded: whether retrieval grounds the answer.

    Returns:
        A dict: ``{"grounded", "reason"}``.
    """
    if grounded:
        return {"grounded": True, "reason": "query answered from retrieved chunks; grounded in context"}
    return {"grounded": False, "reason": "query answered without retrieval; the answer is ungrounded"}


def synthesis_decision(referenced: bool) -> Dict[str, object]:
    """Decide the LlamaIndex synthesis decision.

    Mirrors LlamaIndex's synthesis: the answer is composed from the
    retrieved chunks and references them.

    Args:
        referenced: whether the synthesis references the chunks.

    Returns:
        A dict: ``{"referenced", "reason"}``.
    """
    if referenced:
        return {"referenced": True, "reason": "answer synthesized from the chunks, referencing them"}
    return {"referenced": False, "reason": "answer synthesized with no reference to the chunks; untraceable"}


def agent_tool_decision(tooled: bool) -> Dict[str, object]:
    """Decide the LlamaIndex agent-tool decision.

    Mirrors LlamaIndex's agents: agents are given tools over the index
    and query engine.

    Args:
        tooled: whether the agent is given tools.

    Returns:
        A dict: ``{"tooled", "reason"}``.
    """
    if tooled:
        return {"tooled": True, "reason": "agent given tools over the index and query engine"}
    return {"tooled": False, "reason": "agent has no tools; it cannot act on the data"}


def node_parser_decision(parsed: bool) -> Dict[str, object]:
    """Decide the LlamaIndex node-parser decision.

    Mirrors LlamaIndex's ingestion: documents are parsed into nodes
    (the unit the index operates on) before chunking and indexing.

    Args:
        parsed: whether the document is parsed into nodes.

    Returns:
        A dict: ``{"parsed", "reason"}``.
    """
    if parsed:
        return {"parsed": True,
                "reason": "document parsed into nodes; the index has a unit to chunk and index"}
    return {"parsed": False,
            "reason": "document not parsed into nodes; the index has no unit to operate on"}


def query_pipeline_decision(pipeline: bool) -> Dict[str, object]:
    """Decide the LlamaIndex query-pipeline decision.

    Mirrors LlamaIndex's query engine: a query pipeline orchestrates
    retrieval and synthesis into a coherent answer.

    Args:
        pipeline: whether the query pipeline is configured.

    Returns:
        A dict: ``{"pipeline", "reason"}``.
    """
    if pipeline:
        return {"pipeline": True,
                "reason": "query pipeline configured; retrieval and synthesis are orchestrated"}
    return {"pipeline": False,
            "reason": "query pipeline not configured; retrieval and synthesis are not orchestrated"}


def vector_store_decision(vectorized: bool) -> Dict[str, object]:
    """Decide the LlamaIndex vector-store decision.

    Mirrors LlamaIndex's vector index: chunks are embedded and stored
    in a vector store for similarity retrieval.

    Args:
        vectorized: whether the chunks are embedded into a vector store.

    Returns:
        A dict: ``{"vectorized", "reason"}``.
    """
    if vectorized:
        return {"vectorized": True,
                "reason": "chunks embedded into a vector store for similarity retrieval"}
    return {"vectorized": False,
            "reason": "chunks not embedded; there is no vector store for similarity retrieval"}


def chunk_size_decision(chunked: bool) -> Dict[str, object]:
    """Decide the LlamaIndex chunk-size decision.

    Mirrors LlamaIndex's chunking: the chunk size is chosen so the
    chunks are small enough to retrieve but large enough to stay
    meaningful.

    Args:
        chunked: whether the chunk size is tuned.

    Returns:
        A dict: ``{"tuned", "reason"}``.
    """
    if chunked:
        return {"tuned": True,
                "reason": "chunk size tuned; chunks are retrievable and meaningful"}
    return {"tuned": False,
            "reason": "chunk size not tuned; chunks may be too large or too small to retrieve well"}


def retriever_decision(retriever: bool) -> Dict[str, object]:
    """Decide the LlamaIndex retriever decision.

    Mirrors LlamaIndex's retrieval: a retriever is selected over the
    index to fetch the relevant chunks for a query.

    Args:
        retriever: whether a retriever is selected over the index.

    Returns:
        A dict: ``{"retrieved", "reason"}``.
    """
    if retriever:
        return {"retrieved": True,
                "reason": "retriever selected over the index; relevant chunks are fetched"}
    return {"retrieved": False,
            "reason": "no retriever selected; the query has nothing to fetch chunks with"}


def query_engine_decision(engine: str) -> Dict[str, object]:
    """Decide the LlamaIndex query-engine decision.

    Mirrors LlamaIndex's query engines: the engine type (e.g.
    vector, tree, keyword) shapes how the query is answered from the
    index.

    Args:
        engine: the query engine description.

    Returns:
        A dict: ``{"engine", "reason"}``.
    """
    e = str(engine or "").strip().lower()
    if not e:
        return {"engine": "default",
                "reason": "no engine specified; the default query engine is used"}
    return {"engine": e,
            "reason": f"query engine {e!r} selected; it shapes how the query is answered"}


def parse_decision(parsed_agentically: bool) -> Dict[str, object]:
    """Decide the LlamaIndex parse decision.

    Mirrors LlamaIndex's LlamaParse: agentic OCR, parsing, and
    extraction turn documents into indexable content.

    Args:
        parsed_agentically: whether documents are parsed agentic-ally.

    Returns:
        A dict: ``{"parsed", "reason"}``.
    """
    if parsed_agentically:
        return {"parsed": True,
                "reason": "documents parsed agentic-ally; content is extracted for indexing"}
    return {"parsed": False,
            "reason": "documents not parsed agentic-ally; content is not extracted for indexing"}


def benchmark_decision(benchmarked: bool) -> Dict[str, object]:
    """Decide the LlamaIndex benchmark decision.

    Mirrors LlamaIndex's ParseBench and ExtractBench: parsing and
    extraction are openly benchmarked for quality.

    Args:
        benchmarked: whether parsing/extraction is benchmarked.

    Returns:
        A dict: ``{"benchmarked", "reason"}``.
    """
    if benchmarked:
        return {"benchmarked": True,
                "reason": "parsing and extraction benchmarked; quality is measured openly"}
    return {"benchmarked": False,
            "reason": "parsing and extraction not benchmarked; quality is not measured"}


def rag_application_decision(rag_app: bool) -> Dict[str, object]:
    """Decide the LlamaIndex RAG-application decision.

    Mirrors LlamaIndex's framework: it is a broad set of orchestration
    tools for building RAG and agent applications.

    Args:
        rag_app: whether the use is a RAG or agent application.

    Returns:
        A dict: ``{"application", "reason"}``.
    """
    if rag_app:
        return {"application": True,
                "reason": "a RAG or agent application; the framework orchestrates it"}
    return {"application": False,
            "reason": "not a RAG or agent application; the framework is not orchestrating it"}


def liteparse_decision(liteparse: bool) -> Dict[str, object]:
    """Decide the LlamaIndex liteparse decision.

    Mirrors LlamaIndex's LiteParse: a free, fast, cheap text parser for
    document parsing and extraction.

    Args:
        liteparse: whether LiteParse is used.

    Returns:
        A dict: ``{"liteparse", "reason"}``.
    """
    if liteparse:
        return {"liteparse": True,
                "reason": "LiteParse used; parsing is free, fast, and cheap"}
    return {"liteparse": False,
            "reason": "LiteParse not used; parsing uses another parser"}


def document_agent_decision(document_agent: bool) -> Dict[str, object]:
    """Decide the LlamaIndex document-agent decision.

    Mirrors LlamaIndex's LlamaParse: an enterprise document-agent
    platform for agentic OCR, parsing, extraction, and indexing.

    Args:
        document_agent: whether the document-agent platform is used.

    Returns:
        A dict: ``{"document_agent", "reason"}``.
    """
    if document_agent:
        return {"document_agent": True,
                "reason": "document-agent platform used; agentic OCR, parsing, and indexing"}
    return {"document_agent": False,
            "reason": "document-agent platform not used; the OSS framework is used directly"}


def agentic_consumer_decision(consumer: bool) -> Dict[str, object]:
    """Decide the LlamaIndex agentic-consumer decision.

    Mirrors LlamaIndex's belief: agents are the new consumers of
    documents, needing the right tools to unlock context from hard
    documents.

    Args:
        consumer: whether the use is an agent consuming documents.

    Returns:
        A dict: ``{"consumer", "reason"}``.
    """
    if consumer:
        return {"consumer": True,
                "reason": "agent consuming documents; it unlocks context from hard documents"}
    return {"consumer": False,
            "reason": "not an agent consuming documents; documents are processed directly"}


def integration_scope_decision(scope: str) -> Dict[str, object]:
    """Decide the integration_scope_decision decision.

Mirrors LlamaIndex's installs: the starter package bundles core plus
integrations, or core is customized with selected integrations.

    Args:
        scope: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    choices = {
        "starter": "llama-index starter bundles core plus a selection of integrations",
        "customized": "llama-index-core plus chosen integration packages",
    }
    key = scope.strip().lower()
    return {"scope": key,
            "reason": choices.get(key, "unrecognised integration scope; starter default")}



def index_structure_decision(structure: str) -> Dict[str, object]:
    """Decide the index_structure_decision decision.

Mirrors LlamaIndex's data structuring: data is structured into
indices and graphs for retrieval.

    Args:
        structure: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    choices = {
        "index": "data structured into a vector index",
        "graph": "data structured into a knowledge graph",
    }
    key = structure.strip().lower()
    return {"structure": key,
            "reason": choices.get(key, "unrecognised structure; index default")}



def parse_split_decision(split: bool) -> Dict[str, object]:
    """Decide the parse_split_decision decision.

Mirrors LlamaParse's Split: it divides large documents into
subcategories.

    Args:
        split: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if split:
        return {"split": True,
                "reason": "LlamaParse Split divides large documents into subcategories"}
    return {"split": False,
            "reason": "documents parsed whole, without splitting"}


def data_connector_decision(connected: bool) -> Dict[str, object]:
    """Decide the data_connector_decision decision.

Mirrors LlamaIndex's data connectors: they ingest existing data
sources and formats.

    Args:
        connected: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if connected:
        return {"connected": True,
                "reason": "data connectors ingest existing data sources and formats"}
    return {"connected": False,
            "reason": "no data connector; data ingested manually"}



def retrieval_interface_decision(queried: bool) -> Dict[str, object]:
    """Decide the retrieval_interface_decision decision.

Mirrors LlamaIndex: it provides an advanced retrieval/query interface
over the data.

    Args:
        queried: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if queried:
        return {"queried": True,
                "reason": "advanced retrieval/query interface over the data"}
    return {"queried": False,
            "reason": "no retrieval interface; raw data returned"}



def integration_count_decision(expanded: bool) -> Dict[str, object]:
    """Decide the integration_count_decision decision.

Mirrors LlamaIndex's integrations: over 300 integration packages
work with core.

    Args:
        expanded: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if expanded:
        return {"expanded": True,
                "reason": "over 300 integration packages work with core"}
    return {"expanded": False,
            "reason": "core used without the integration ecosystem"}


# --- review -------------------------------------------------------------

@dataclass(frozen=True)
class LlamaIndexReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_llamaindex_code(text: str) -> LlamaIndexReview:
    """Review a LlamaIndex concern or snippet deterministically."""
    area = classify_pattern_area(text)
    anti = tuple(detect_anti_pattern(text))
    return LlamaIndexReview(area=area, anti_patterns=anti, idiom=select_idiom(area))


def format_review(review: LlamaIndexReview) -> str:
    """Render a LlamaIndexReview as a short deterministic report."""
    lines = [f"LlamaIndex review — area: {review.area}"]
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
