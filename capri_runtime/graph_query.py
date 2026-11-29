"""Knowledge-graph query engine.

The knowledge foundation (:mod:`.fact_consolidation`) builds a graph of
neurons (facts) connected by synapses (relationships, including
contradictions). This module provides the **query layer** over that graph:
index it once and answer structural questions — look up a neuron, find
neurons by tag/kind/evidence-state, traverse the graph by relationship, and
find the shortest path between two neurons.

It is a deterministic, offline, stdlib-only graph index. It answers
structural queries over the graph; it does not assert truth about the facts
the neurons carry (a path existing is a structural fact, not an endorsement
of the connected claims).

The index is built from the ``(neurons, synapses)`` tuple returned by
:func:`.fact_consolidation.consolidate_facts_to_graph`, or from any
compatible neuron/synapse objects with the same field names.
"""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass



class GraphQueryError(ValueError):
    """Graph query input violates the bounded contract."""


@dataclass(frozen=True, slots=True)
class GraphPath:
    """A path of neuron ids from a start neuron to an end neuron."""

    node_ids: tuple[str, ...]
    edge_relationships: tuple[str, ...]

    def __post_init__(self) -> None:
        if type(self.node_ids) is not tuple or not self.node_ids:
            raise GraphQueryError("path must be a non-empty tuple of node ids")
        if type(self.edge_relationships) is not tuple:
            raise GraphQueryError("edge_relationships must be a tuple")
        if len(self.edge_relationships) != len(self.node_ids) - 1:
            raise GraphQueryError("edge count must equal node count minus one")


class KnowledgeGraphIndex:
    """A bounded, queryable index over a knowledge graph.

    Build it from ``(neurons, synapses)`` via :meth:`from_graph` or by
    :meth:`add_neuron` / :meth:`add_synapse`. Relationships are stored as a
    symmetric adjacency list by default, so traversal crosses a synapse in
    either direction (the relationship label is preserved).
    """

    def __init__(self) -> None:
        self._neurons: dict[str, object] = {}
        # adjacency: neuron_id -> tuple of (neighbor_id, relationship)
        self._adj: dict[str, list[tuple[str, str]]] = {}
        # synapses retained for structural queries (e.g. contradiction lookup)
        self._synapses: list[object] = []

    @classmethod
    def from_graph(cls, graph) -> "KnowledgeGraphIndex":
        """Build an index from the ``(neurons, synapses)`` tuple."""
        index = cls()
        if type(graph) is not tuple or len(graph) != 2:
            raise GraphQueryError("graph must be a (neurons, synapses) tuple")
        neurons, synapses = graph
        for neuron in neurons:
            index.add_neuron(neuron)
        for synapse in synapses:
            index.add_synapse(synapse)
        return index

    def add_neuron(self, neuron) -> None:
        if not hasattr(neuron, "neuron_id"):
            raise GraphQueryError("neuron must have a neuron_id")
        nid = str(neuron.neuron_id)
        if len(nid) > 128:
            raise GraphQueryError("neuron_id is too long")
        self._neurons[nid] = neuron
        self._adj.setdefault(nid, [])

    def add_synapse(self, synapse) -> None:
        if not (hasattr(synapse, "from_neuron_id") and hasattr(synapse, "to_neuron_id")):
            raise GraphQueryError("synapse must have from/to neuron ids")
        frm = str(synapse.from_neuron_id)
        to = str(synapse.to_neuron_id)
        rel = str(getattr(synapse, "relationship", "Related"))
        if frm not in self._neurons or to not in self._neurons:
            raise GraphQueryError("synapse references an unknown neuron")
        if frm == to:
            raise GraphQueryError("self-loops are not supported")
        self._synapses.append(synapse)
        self._adj.setdefault(frm, []).append((to, rel))
        # Symmetric traversal, preserving the relationship label.
        self._adj.setdefault(to, []).append((frm, rel))

    @property
    def size(self) -> int:
        return len(self._neurons)

    def get(self, neuron_id: str) -> object:
        if type(neuron_id) is not str or neuron_id not in self._neurons:
            raise GraphQueryError("unknown neuron id")
        return self._neurons[neuron_id]

    def has(self, neuron_id: str) -> bool:
        return neuron_id in self._neurons

    def by_tag(self, tag: str) -> tuple[object, ...]:
        if type(tag) is not str or not tag.strip():
            raise GraphQueryError("tag must be a non-empty string")
        return tuple(
            n for n in self._neurons.values()
            if tag in (getattr(n, "tags", ()) or ())
        )

    def by_kind(self, kind: str) -> tuple[object, ...]:
        if type(kind) is not str or not kind.strip():
            raise GraphQueryError("kind must be a non-empty string")
        return tuple(
            n for n in self._neurons.values()
            if getattr(n, "kind", None) == kind
        )

    def by_evidence_state(self, state: str) -> tuple[object, ...]:
        if type(state) is not str or not state.strip():
            raise GraphQueryError("state must be a non-empty string")
        return tuple(
            n for n in self._neurons.values()
            if getattr(n, "evidence_state", None) == state
        )

    def neighbors(self, neuron_id: str) -> tuple[tuple[str, str], ...]:
        """Return ``(neighbor_id, relationship)`` pairs for a neuron."""
        if neuron_id not in self._neurons:
            raise GraphQueryError("unknown neuron id")
        return tuple(self._adj.get(neuron_id, ()))

    def relationships(self, neuron_id: str) -> tuple[str, ...]:
        return tuple(rel for _, rel in self.neighbors(neuron_id))

    def find_path(self, start_id: str, end_id: str, *, max_depth: int = 8) -> GraphPath | None:
        """Breadth-first shortest path from ``start`` to ``end``.

        Returns a :class:`GraphPath` or ``None`` if no path exists within
        ``max_depth`` hops. BFS guarantees the shortest path in hop count.
        """
        if start_id not in self._neurons or end_id not in self._neurons:
            raise GraphQueryError("start or end neuron is unknown")
        if max_depth < 1 or max_depth > 32:
            raise GraphQueryError("max_depth must be within bounds")
        if start_id == end_id:
            return GraphPath((start_id,), ())

        visited = {start_id}
        # queue: (node_id, path_of_ids, path_of_rels)
        queue: deque[tuple[str, tuple[str, ...], tuple[str, ...]]] = deque(
            [(start_id, (start_id,), ())]
        )
        while queue:
            node, path, rels = queue.popleft()
            if len(path) - 1 >= max_depth:
                continue
            for neighbor, rel in self._adj.get(node, ()):
                if neighbor in visited:
                    continue
                new_path = path + (neighbor,)
                new_rels = rels + (rel,)
                if neighbor == end_id:
                    return GraphPath(new_path, new_rels)
                visited.add(neighbor)
                queue.append((neighbor, new_path, new_rels))
        return None

    def connected(self, start_id: str, end_id: str, *, max_depth: int = 8) -> bool:
        return self.find_path(start_id, end_id, max_depth=max_depth) is not None

    def components(self) -> tuple[frozenset[str], ...]:
        """Return the connected components of the graph (by neuron id)."""
        seen: set[str] = set()
        components: list[frozenset[str]] = []
        for nid in self._neurons:
            if nid in seen:
                continue
            # BFS to collect the component.
            comp: list[str] = []
            queue = deque([nid])
            seen.add(nid)
            while queue:
                node = queue.popleft()
                comp.append(node)
                for neighbor, _ in self._adj.get(node, ()):
                    if neighbor not in seen:
                        seen.add(neighbor)
                        queue.append(neighbor)
            components.append(frozenset(comp))
        return tuple(components)

    def stats(self) -> dict:
        """Return structural statistics about the indexed graph."""
        edge_count = sum(len(v) for v in self._adj.values()) // 2
        return {
            "neurons": len(self._neurons),
            "edges": edge_count,
            "components": len(self.components()),
        }
