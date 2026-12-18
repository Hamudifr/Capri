"""Tests for the bounded graph context builder."""
from __future__ import annotations

import unittest

from capri_runtime.fact_consolidation import consolidate_facts_to_graph
from capri_runtime.fact_extraction import extract_from_structured
from capri_runtime.graph_context import (
    GraphContextBuilder,
    GraphContextError,
)
from capri_runtime.graph_query import KnowledgeGraphIndex
from capri_runtime.provenance import verify_chain


def _graph_index():
    facts = [
        extract_from_structured(
            {"subject": "Apple", "predicate": "reports_Revenues", "value": "394328"},
            source="sec-edgar", tags=("finance", "revenue")),
        extract_from_structured(
            {"subject": "Apple", "predicate": "reports_Assets", "value": "352755"},
            source="sec-edgar", tags=("finance", "balance")),
        extract_from_structured(
            {"subject": "Apple", "predicate": "has_ceo", "value": "Tim Cook"},
            source="news", tags=("people",)),
        extract_from_structured(
            {"subject": "Apple", "predicate": "reports_Revenues", "value": "999999"},
            source="blog", tags=("finance", "revenue")),
    ]
    neurons, synapses = consolidate_facts_to_graph(tuple(facts))
    return KnowledgeGraphIndex.from_graph((neurons, synapses))


class BuildTests(unittest.TestCase):
    def setUp(self) -> None:
        self.index = _graph_index()
        self.builder = GraphContextBuilder(self.index, max_hops=2, max_seeds=5)

    def test_builds_context_for_query(self) -> None:
        ctx = self.builder.build("Apple revenue finance")
        self.assertEqual(ctx.query, "Apple revenue finance")
        self.assertTrue(ctx.neurons)

    def test_context_provenance_verifies(self) -> None:
        ctx = self.builder.build("Apple revenue")
        self.assertTrue(ctx.verified)
        self.assertTrue(verify_chain(ctx.chain))

    def test_seeds_are_relevant(self) -> None:
        ctx = self.builder.build("Apple revenue finance")
        # At least one finance/revenue neuron should be in the context.
        ids = {n.neuron_id for n in ctx.neurons}
        rev_neurons = [n for n in self.index._neurons.values()
                       if "Revenues" in (getattr(n, "title", "") or "")]
        self.assertTrue(any(n.neuron_id in ids for n in rev_neurons))

    def test_neighborhood_expands_by_hops(self) -> None:
        ctx = self.builder.build("Apple", top_k=1)
        hops = {n.hop for n in ctx.neurons}
        # With max_hops=2, some neuron should be at hop >= 1.
        self.assertTrue(any(h >= 1 for h in hops))

    def test_contradiction_surfaced(self) -> None:
        # The conflicting Revenues fact produces a Contradicts synapse.
        ctx = self.builder.build("Apple revenue finance")
        self.assertTrue(ctx.has_contradictions)
        for c in ctx.contradictions:
            # A contradiction connects two distinct neurons.
            self.assertNotEqual(c.from_neuron_id, c.to_neuron_id)

    def test_no_contradiction_for_unrelated_query(self) -> None:
        ctx = self.builder.build("quantum entanglement physics")
        # No relevance -> empty context, no contradictions.
        self.assertEqual(ctx.neurons, ())
        self.assertEqual(ctx.contradictions, ())

    def test_context_bounded(self) -> None:
        ctx = self.builder.build("Apple")
        self.assertLessEqual(len(ctx.neurons), 100)


class ValidationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.builder = GraphContextBuilder(_graph_index())

    def test_invalid_max_hops(self) -> None:
        with self.assertRaises(GraphContextError):
            GraphContextBuilder(_graph_index(), max_hops=0)
        with self.assertRaises(GraphContextError):
            GraphContextBuilder(_graph_index(), max_hops=4)

    def test_invalid_max_seeds(self) -> None:
        with self.assertRaises(GraphContextError):
            GraphContextBuilder(_graph_index(), max_seeds=0)

    def test_invalid_query(self) -> None:
        with self.assertRaises(GraphContextError):
            self.builder.build("")

    def test_invalid_top_k(self) -> None:
        with self.assertRaises(GraphContextError):
            self.builder.build("Apple", top_k=0)

    def test_context_neuron_validation(self) -> None:
        from capri_runtime.graph_context import ContextNeuron
        with self.assertRaises(GraphContextError):
            ContextNeuron("n", "t", "s", True, 0)  # bool confidence
        with self.assertRaises(GraphContextError):
            ContextNeuron("n", "t", "s", 0.5, -1)  # negative hop


class EmptyContextTests(unittest.TestCase):
    def test_empty_graph_returns_empty_context(self) -> None:
        builder = GraphContextBuilder(KnowledgeGraphIndex())
        ctx = builder.build("anything")
        self.assertEqual(ctx.neurons, ())
        self.assertTrue(ctx.verified)


if __name__ == "__main__":
    unittest.main()
