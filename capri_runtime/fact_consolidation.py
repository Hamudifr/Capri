"""Consolidate extracted facts into the evidence-aware knowledge graph.

Bridges the clean-information foundation (:mod:`.fact_extraction`) to the
durable knowledge graph (:mod:`.knowledge_graph`): each extracted fact becomes
a ``GraphNeuron`` (kind ``Fact``, evidence state derived from its provenance),
and disagreements between facts become explicit ``Contradicts`` synapses so the
contradiction is preserved in the graph rather than resolved away.

This is the "proof optimization" step for facts: a consolidated claim carries
its evidence and its contradiction status, so retrieval can distinguish a
verified fact from a disputed one.

Only the Python standard library is used. All content stays untrusted data.
"""
from __future__ import annotations

import uuid
from urllib.parse import urlsplit

from .fact_extraction import ExtractedFact
from .knowledge_graph import GraphNeuron, GraphSynapse

# Map the extraction provenance vocabulary onto the graph's evidence-state
# vocabulary. "Extracted" means a source reported it, so it maps to Reported.
_EVIDENCE_STATE_FROM_PROVENANCE = {
    "Verified": "Verified",
    "Reported": "Reported",
    "Extracted": "Reported",
    "Inferred": "Inferred",
    "Unverified": "Unverified",
    "Disputed": "Disputed",
}

_NAMESPACE = uuid.UUID("6ba7b810-9dad-11d1-80b4-00c04fd430c8")  # DNS namespace


def _neuron_id(fact: ExtractedFact) -> str:
    """Deterministic, valid UUID for a fact's neuron."""
    return str(uuid.uuid5(_NAMESPACE, f"capri-fact:{fact.fact_id}"))


def _conflict_synapse_id(a: ExtractedFact, b: ExtractedFact) -> str:
    key = f"capri-conflict:{a.fact_id}:{b.fact_id}"
    return str(uuid.uuid5(_NAMESPACE, key))


def _is_http_source(source: str) -> bool:
    try:
        parsed = urlsplit(source)
        return (
            parsed.scheme in {"https", "http"}
            and bool(parsed.hostname)
            and parsed.username is None
            and parsed.password is None
        )
    except ValueError:
        return False


def fact_to_neuron(fact: ExtractedFact, *, now: str = "") -> GraphNeuron:
    """Project one extracted fact into a knowledge-graph neuron."""
    if type(fact) is not ExtractedFact:
        raise TypeError("fact must be an ExtractedFact")
    evidence_state = _EVIDENCE_STATE_FROM_PROVENANCE.get(fact.provenance, "Unverified")
    # The graph requires an HTTP(S) URL for source; non-URL sources (e.g. a
    # local file) are recorded in notes instead of being dropped.
    source = fact.source if _is_http_source(fact.source) else None
    notes = fact.value
    if not _is_http_source(fact.source):
        notes = f"[source: {fact.source}] {fact.value}"
    return GraphNeuron(
        neuron_id=_neuron_id(fact),
        title=f"{fact.subject} {fact.predicate}".strip(),
        notes=notes,
        kind="Fact",
        layer="Input",
        evidence_state=evidence_state,
        confidence=round(float(fact.confidence), 3),
        source=source,
        tags=tuple(fact.tags),
        created_at=now,
        updated_at=now,
    )


def consolidate_facts_to_graph(
    facts,
    *,
    now: str = "",
) -> tuple[tuple[GraphNeuron, ...], tuple[GraphSynapse, ...]]:
    """Project extracted facts into graph neurons + contradiction synapses.

    Returns ``(neurons, synapses)``. Facts that disagree about the same
    ``(subject, predicate)`` are linked with an active ``Contradicts`` synapse
    (both sides preserved). The output is a pure, immutable snapshot suitable
    for a ``KnowledgeGraphProvider``.
    """
    if isinstance(facts, ExtractedFact):
        facts = (facts,)
    facts = tuple(facts)
    if any(type(f) is not ExtractedFact for f in facts):
        raise TypeError("all items must be ExtractedFact")

    neurons: dict[str, GraphNeuron] = {}
    for fact in facts:
        neuron = fact_to_neuron(fact, now=now)
        neurons[neuron.neuron_id] = neuron

    # Group by (subject, predicate) to detect disagreements.
    groups: dict[tuple[str, str], list[ExtractedFact]] = {}
    for fact in facts:
        groups.setdefault(
            (fact.subject.casefold(), fact.predicate.casefold()), []
        ).append(fact)

    synapses: list[GraphSynapse] = []
    for (subject, predicate), group in groups.items():
        if len(group) < 2:
            continue
        # Pairwise contradictions within the group (bounded: consecutive pairs).
        for i in range(len(group) - 1):
            a, b = group[i], group[i + 1]
            if a.fact_id == b.fact_id:
                continue
            synapses.append(
                GraphSynapse(
                    synapse_id=_conflict_synapse_id(a, b),
                    title=f"Conflict: {subject} {predicate}".strip(),
                    from_neuron_id=_neuron_id(a),
                    to_neuron_id=_neuron_id(b),
                    relationship="Contradicts",
                    rationale=(
                        f"'{a.source}' and '{b.source}' disagree on "
                        f"'{subject} {predicate}'."
                    ),
                    evidence=None,
                    strength=round(min(a.confidence, b.confidence), 3),
                    status="Active",
                )
            )

    return tuple(neurons.values()), tuple(synapses)
