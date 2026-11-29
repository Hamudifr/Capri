"""Bounded graph context builder (Graph Retrieval roadmap, Stage 2).

The Graph Retrieval & LLM Integration roadmap identifies a gap: a
**standalone bounded traversal/context builder** that turns a query into a
bounded, evidence-aware subgraph of the knowledge graph — with verified
one-hop (and multi-hop) traversal and contradiction detection — ready to be
fed as typed context to a reasoning engine. This module implements it.

Given a :class:`.graph_query.KnowledgeGraphIndex` and a query, a
:class:`GraphContextBuilder` produces a :class:`GraphContext`:

* a **seed set** of neurons selected by lexical relevance (via the
  :mod:`.memory_retrieval` TF-IDF index built over the graph),
* a **bounded neighborhood** expanded by ``max_hops`` synapse hops from the
  seeds (so the context is the relevant subgraph, not the whole graph),
* **contradictions** — synapses labelled "Contradicts" whose endpoints are
  in the context, surfaced explicitly so the reasoner sees unresolved
  conflicts rather than a flattened, conflict-free view,
* a **provenance chain** (via :mod:`.provenance`) over the selected
  neurons/synapses, so the context's derivation is auditable.

The builder is bounded and deterministic. It builds context; it does not
assert truth — a contradiction in the context is surfaced, not resolved.
"""
from __future__ import annotations

from dataclasses import dataclass

from capri_core.validation import contains_surrogate
from .memory_retrieval import MemoryDoc, MemoryIndex
from .provenance import ProvenanceChain, build_chain, verify_chain


class GraphContextError(ValueError):
    """Graph context input violates the bounded contract."""


_MAX_SEEDS = 20
_MAX_HOPS = 3
_MAX_CONTEXT_NODES = 100


def _text(value: object, field_name: str, maximum: int, *, empty: bool = False) -> str:
    if type(value) is not str or len(value) > maximum or (
        not empty and not value.strip()
    ):
        raise GraphContextError(f"{field_name} is invalid")
    if contains_surrogate(value):
        raise GraphContextError(f"{field_name} contains invalid Unicode")
    return value


@dataclass(frozen=True, slots=True)
class ContextNeuron:
    """A neuron included in the built context."""

    neuron_id: str
    title: str
    evidence_state: str
    confidence: float
    hop: int

    def __post_init__(self) -> None:
        _text(self.neuron_id, "neuron_id", 128)
        _text(self.title, "title", 400)
        _text(self.evidence_state, "evidence_state", 32)
        if isinstance(self.confidence, bool) or not isinstance(self.confidence, (int, float)):
            raise GraphContextError("confidence must be a number")
        if type(self.hop) is not int or self.hop < 0:
            raise GraphContextError("hop must be a non-negative integer")


@dataclass(frozen=True, slots=True)
class ContextContradiction:
    """A contradiction surfaced within the context."""

    from_neuron_id: str
    to_neuron_id: str
    rationale: str

    def __post_init__(self) -> None:
        _text(self.from_neuron_id, "from_neuron_id", 128)
        _text(self.to_neuron_id, "to_neuron_id", 128)
        _text(self.rationale, "rationale", 2000, empty=True)


@dataclass(frozen=True, slots=True)
class GraphContext:
    """A bounded, provenance-tagged subgraph built for a query."""

    query: str
    neurons: tuple[ContextNeuron, ...]
    contradictions: tuple[ContextContradiction, ...]
    chain: ProvenanceChain

    def __post_init__(self) -> None:
        _text(self.query, "query", 500)
        if type(self.neurons) is not tuple:
            raise GraphContextError("neurons must be a tuple")
        if len(self.neurons) > _MAX_CONTEXT_NODES:
            raise GraphContextError("context exceeds the node limit")
        if any(type(n) is not ContextNeuron for n in self.neurons):
            raise GraphContextError("neurons contain an invalid entry")
        if type(self.contradictions) is not tuple:
            raise GraphContextError("contradictions must be a tuple")
        if any(type(c) is not ContextContradiction for c in self.contradictions):
            raise GraphContextError("contradictions contain an invalid entry")
        if type(self.chain) is not ProvenanceChain:
            raise GraphContextError("chain must be a ProvenanceChain")

    @property
    def verified(self) -> bool:
        return verify_chain(self.chain)

    @property
    def has_contradictions(self) -> bool:
        return bool(self.contradictions)


class GraphContextBuilder:
    """Build a bounded, provenance-tagged graph context for a query.

    Composes the graph index (:class:`.graph_query.KnowledgeGraphIndex`)
    with the memory retrieval index (:class:`.memory_retrieval.MemoryIndex`)
    to select seed neurons by relevance, then expands a bounded
    neighborhood and surfaces contradictions.
    """

    def __init__(self, graph, *, max_hops: int = 2, max_seeds: int = 10) -> None:
        if type(max_hops) is not int or not 1 <= max_hops <= _MAX_HOPS:
            raise GraphContextError("max_hops must be within bounds")
        if type(max_seeds) is not int or not 1 <= max_seeds <= _MAX_SEEDS:
            raise GraphContextError("max_seeds must be within bounds")
        self._graph = graph
        self._max_hops = max_hops
        self._max_seeds = max_seeds

    def _memory_index(self) -> MemoryIndex:
        index = MemoryIndex()
        for neuron in self._graph._neurons.values():
            title = getattr(neuron, "title", "") or ""
            notes = getattr(neuron, "notes", "") or ""
            tags = " ".join(getattr(neuron, "tags", ()) or ())
            index.add(MemoryDoc(
                doc_id=getattr(neuron, "neuron_id", ""),
                text=f"{title} {notes} {tags}",
                metadata={"neuron_id": getattr(neuron, "neuron_id", "")},
            ))
        return index

    def build(self, query: str, *, top_k: int = 10) -> GraphContext:
        """Build a :class:`GraphContext` for ``query``."""
        _text(query, "query", 500)
        if type(top_k) is not int or not 1 <= top_k <= _MAX_SEEDS:
            raise GraphContextError("top_k must be within bounds")

        # 1. Select seed neurons by lexical relevance.
        mem_index = self._memory_index()
        hits = mem_index.retrieve(query, top_k=min(top_k, self._max_seeds))
        seed_ids = [h.doc_id for h in hits]
        if not seed_ids:
            # No relevance match: fall back to no context (empty, verified).
            chain = build_chain([{
                "step_type": "context", "actor": "graph-context-builder",
                "payload": {"query": query, "seeds": 0, "status": "empty"},
            }])
            return GraphContext(query, (), (), chain)

        # 2. Expand a bounded neighborhood by synapse hops.
        selected: dict[str, int] = {}  # neuron_id -> hop distance
        frontier = list(seed_ids)
        for hop in range(self._max_hops + 1):
            new_frontier: list[str] = []
            for nid in frontier:
                if nid in selected:
                    continue
                selected[nid] = hop
                if len(selected) >= _MAX_CONTEXT_NODES:
                    break
                if hop < self._max_hops:
                    for neighbor, _ in self._graph.neighbors(nid):
                        if neighbor not in selected:
                            new_frontier.append(neighbor)
            if len(selected) >= _MAX_CONTEXT_NODES:
                break
            frontier = new_frontier

        # 3. Collect neurons + surface contradictions within the context.
        neurons: list[ContextNeuron] = []
        for nid, hop in selected.items():
            neuron = self._graph.get(nid)
            neurons.append(ContextNeuron(
                neuron_id=nid,
                title=getattr(neuron, "title", "") or "",
                evidence_state=getattr(neuron, "evidence_state", "") or "",
                confidence=float(getattr(neuron, "confidence", 0.0) or 0.0),
                hop=hop,
            ))

        contradictions: list[ContextContradiction] = []
        context_ids = set(selected)
        for synapse in self._graph._synapses:
            rel = getattr(synapse, "relationship", "") or ""
            frm = str(getattr(synapse, "from_neuron_id", ""))
            to = str(getattr(synapse, "to_neuron_id", ""))
            if rel == "Contradicts" and frm in context_ids and to in context_ids:
                contradictions.append(ContextContradiction(
                    from_neuron_id=frm,
                    to_neuron_id=to,
                    rationale=getattr(synapse, "rationale", "") or "",
                ))

        # 4. Provenance chain over the selected neurons + contradictions.
        chain_inputs = [{
            "step_type": "seed", "actor": "graph-context-builder",
            "payload": {"query": query, "seed_ids": list(seed_ids)},
        }]
        for n in sorted(neurons, key=lambda x: x.neuron_id):
            chain_inputs.append({
                "step_type": "neuron", "actor": "graph-context-builder",
                "payload": {"neuron_id": n.neuron_id, "hop": n.hop,
                            "evidence_state": n.evidence_state},
            })
        for c in contradictions:
            chain_inputs.append({
                "step_type": "contradiction", "actor": "graph-context-builder",
                "payload": {"from": c.from_neuron_id, "to": c.to_neuron_id},
            })
        chain = build_chain(chain_inputs)

        return GraphContext(
            query=query,
            neurons=tuple(neurons),
            contradictions=tuple(contradictions),
            chain=chain,
        )
