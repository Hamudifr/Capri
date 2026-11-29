"""Tests for the knowledge-graph query engine."""
from __future__ import annotations

import unittest
from uuid import uuid4

from capri_runtime.fact_consolidation import consolidate_facts_to_graph
from capri_runtime.fact_extraction import extract_from_structured
from capri_runtime.graph_query import (
    GraphQueryError,
    KnowledgeGraphIndex,
)


def _graph_from_facts():
    facts = [
        extract_from_structured(
            {"subject": "Apple", "predicate": "reports_Revenues", "value": "394328"},
            source="sec-edgar", tags=("finance",)),
        extract_from_structured(
            {"subject": "Apple", "predicate": "reports_Assets", "value": "352755"},
            source="sec-edgar", tags=("finance",)),
        extract_from_structured(
            {"subject": "Apple", "predicate": "has_ceo", "value": "Tim Cook"},
            source="news", tags=("people",)),
        # A conflicting fact to produce a Contradicts synapse.
        extract_from_structured(
            {"subject": "Apple", "predicate": "reports_Revenues", "value": "999999"},
            source="blog", tags=("finance",)),
    ]
    return consolidate_facts_to_graph(tuple(facts))


class BuildTests(unittest.TestCase):
    def setUp(self) -> None:
        self.neurons, self.synapses = _graph_from_facts()
        self.index = KnowledgeGraphIndex.from_graph((self.neurons, self.synapses))

    def test_size(self) -> None:
        self.assertEqual(self.index.size, len(self.neurons))

    def test_stats(self) -> None:
        stats = self.index.stats()
        self.assertEqual(stats["neurons"], len(self.neurons))
        self.assertGreaterEqual(stats["edges"], 0)
        self.assertGreaterEqual(stats["components"], 1)

    def test_get_neuron(self) -> None:
        nid = self.neurons[0].neuron_id
        got = self.index.get(nid)
        self.assertEqual(got.neuron_id, nid)

    def test_get_unknown_raises(self) -> None:
        with self.assertRaises(GraphQueryError):
            self.index.get("nope")

    def test_has(self) -> None:
        nid = self.neurons[0].neuron_id
        self.assertTrue(self.index.has(nid))
        self.assertFalse(self.index.has("nope"))


class FilterTests(unittest.TestCase):
    def setUp(self) -> None:
        self.neurons, self.synapses = _graph_from_facts()
        self.index = KnowledgeGraphIndex.from_graph((self.neurons, self.synapses))

    def test_by_tag(self) -> None:
        finance = self.index.by_tag("finance")
        self.assertTrue(finance)
        self.assertTrue(all("finance" in (n.tags or ()) for n in finance))

    def test_by_kind(self) -> None:
        # Consolidation neurons carry a kind; just ensure the query runs and
        # returns only matching kinds.
        kinds = {getattr(n, "kind", None) for n in self.neurons}
        for kind in kinds:
            found = self.index.by_kind(kind)
            self.assertTrue(all(getattr(n, "kind", None) == kind for n in found))

    def test_by_evidence_state(self) -> None:
        states = {getattr(n, "evidence_state", None) for n in self.neurons}
        for state in states:
            found = self.index.by_evidence_state(state)
            self.assertTrue(all(getattr(n, "evidence_state", None) == state
                                for n in found))

    def test_invalid_tag_raises(self) -> None:
        with self.assertRaises(GraphQueryError):
            self.index.by_tag("")


class TraversalTests(unittest.TestCase):
    def setUp(self) -> None:
        self.neurons, self.synapses = _graph_from_facts()
        self.index = KnowledgeGraphIndex.from_graph((self.neurons, self.synapses))

    def test_neighbors_symmetric(self) -> None:
        if self.synapses:
            s = self.synapses[0]
            from_neighbors = self.index.neighbors(s.from_neuron_id)
            to_ids = {nid for nid, _ in from_neighbors}
            self.assertIn(s.to_neuron_id, to_ids)
            # And the reverse direction is present.
            to_neighbors = self.index.neighbors(s.to_neuron_id)
            from_ids = {nid for nid, _ in to_neighbors}
            self.assertIn(s.from_neuron_id, from_ids)

    def test_find_path_same_node(self) -> None:
        nid = self.neurons[0].neuron_id
        path = self.index.find_path(nid, nid)
        self.assertEqual(path.node_ids, (nid,))

    def test_find_path_connected(self) -> None:
        # The conflict synapse connects the two revenue neurons.
        rev = [n for n in self.neurons if "Revenues" in (n.title or "")]
        if len(rev) >= 2:
            path = self.index.find_path(rev[0].neuron_id, rev[1].neuron_id)
            self.assertIsNotNone(path)
            self.assertEqual(path.node_ids[0], rev[0].neuron_id)
            self.assertEqual(path.node_ids[-1], rev[1].neuron_id)

    def test_find_path_disconnected_returns_none(self) -> None:
        index = KnowledgeGraphIndex()
        # Two isolated neurons.
        from capri_runtime.fact_consolidation import GraphNeuron
        ida = str(uuid4())
        idb = str(uuid4())
        index.add_neuron(GraphNeuron(ida, "A", "", "Fact", "Input", "Verified",
                                     0.9, "https://example.com/src", (), "t", "t"))
        index.add_neuron(GraphNeuron(idb, "B", "", "Fact", "Input", "Verified",
                                     0.9, "https://example.com/src", (), "t", "t"))
        self.assertIsNone(index.find_path(ida, idb))

    def test_connected_flag(self) -> None:
        rev = [n for n in self.neurons if "Revenues" in (n.title or "")]
        if len(rev) >= 2:
            self.assertTrue(self.index.connected(rev[0].neuron_id, rev[1].neuron_id))

    def test_max_depth_bound(self) -> None:
        nid = self.neurons[0].neuron_id
        with self.assertRaises(GraphQueryError):
            self.index.find_path(nid, nid, max_depth=0)

    def test_unknown_endpoints_raise(self) -> None:
        with self.assertRaises(GraphQueryError):
            self.index.find_path("nope", self.neurons[0].neuron_id)


class ComponentsTests(unittest.TestCase):
    def test_components_partition(self) -> None:
        index = KnowledgeGraphIndex()
        from capri_runtime.fact_consolidation import GraphNeuron, GraphSynapse
        na, nb, nc = str(uuid4()), str(uuid4()), str(uuid4())
        index.add_neuron(GraphNeuron(na, "A", "", "Fact", "Input", "Verified", 0.9, "https://example.com/src", (), "t", "t"))
        index.add_neuron(GraphNeuron(nb, "B", "", "Fact", "Input", "Verified", 0.9, "https://example.com/src", (), "t", "t"))
        index.add_neuron(GraphNeuron(nc, "C", "", "Fact", "Input", "Verified", 0.9, "https://example.com/src", (), "t", "t"))
        index.add_synapse(GraphSynapse(str(uuid4()), "t", na, nb, "Related to", "", None, 0.5, "Active"))
        comps = index.components()
        self.assertEqual(len(comps), 2)
        sizes = sorted(len(c) for c in comps)
        self.assertEqual(sizes, [1, 2])


class ValidationTests(unittest.TestCase):
    def test_synapse_unknown_neuron_raises(self) -> None:
        from capri_runtime.fact_consolidation import GraphNeuron, GraphSynapse
        index = KnowledgeGraphIndex()
        na = str(uuid4())
        index.add_neuron(GraphNeuron(na, "A", "", "Fact", "Input", "Verified", 0.9, "https://example.com/src", (), "t", "t"))
        with self.assertRaises(GraphQueryError):
            index.add_synapse(GraphSynapse(str(uuid4()), "t", na, str(uuid4()), "Related to", "", None, 0.5, "Active"))

    def test_self_loop_rejected(self) -> None:
        from types import SimpleNamespace
        index = KnowledgeGraphIndex()
        index.add_neuron(SimpleNamespace(neuron_id="n1"))
        # A lightweight self-loop synapse exercises the INDEX-level guard
        # (the GraphSynapse dataclass rejects self-loops at construction, a
        # separate layer).
        self_loop = SimpleNamespace(from_neuron_id="n1", to_neuron_id="n1",
                                    relationship="Related to")
        with self.assertRaises(GraphQueryError):
            index.add_synapse(self_loop)

    def test_invalid_graph_tuple(self) -> None:
        with self.assertRaises(GraphQueryError):
            KnowledgeGraphIndex.from_graph("not-a-graph")  # type: ignore[arg-type]


if __name__ == "__main__":
    unittest.main()
