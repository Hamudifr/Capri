"""Tests for capri_runtime.fact_consolidation — facts -> knowledge graph."""

import unittest

from capri_runtime.fact_extraction import ExtractedFact
from capri_runtime.fact_consolidation import (
    consolidate_facts_to_graph,
    fact_to_neuron,
)
from capri_runtime.knowledge_graph import GraphNeuron, GraphSynapse


def make_fact(**overrides) -> ExtractedFact:
    base = dict(
        subject="Capri",
        predicate="is",
        value="a runtime",
        source="https://example.com/doc",
        provenance="Reported",
        confidence=0.5,
        extracted_at="2026-11-29T00:00:00+00:00",
    )
    base.update(overrides)
    return ExtractedFact(**base)


class NeuronProjectionTests(unittest.TestCase):
    def test_projects_fact_to_neuron(self):
        f = make_fact(provenance="Verified", confidence=0.9)
        neuron = fact_to_neuron(f, now="2026-11-29T00:00:00+00:00")
        self.assertIsInstance(neuron, GraphNeuron)
        self.assertEqual(neuron.kind, "Fact")
        self.assertEqual(neuron.layer, "Input")
        self.assertEqual(neuron.evidence_state, "Verified")
        self.assertEqual(neuron.confidence, 0.9)
        self.assertEqual(neuron.source, "https://example.com/doc")
        self.assertEqual(neuron.title, "Capri is")

    def test_provenance_mapping(self):
        for prov, expected in [
            ("Verified", "Verified"),
            ("Reported", "Reported"),
            ("Extracted", "Reported"),
            ("Inferred", "Inferred"),
            ("Unverified", "Unverified"),
            ("Disputed", "Disputed"),
        ]:
            neuron = fact_to_neuron(make_fact(provenance=prov))
            self.assertEqual(neuron.evidence_state, expected, prov)

    def test_non_url_source_recorded_in_notes(self):
        f = make_fact(source="local.env", value="the value")
        neuron = fact_to_neuron(f)
        self.assertIsNone(neuron.source)
        self.assertIn("local.env", neuron.notes)
        self.assertIn("the value", neuron.notes)

    def test_deterministic_neuron_id(self):
        f = make_fact()
        self.assertEqual(fact_to_neuron(f).neuron_id, fact_to_neuron(f).neuron_id)

    def test_rejects_non_fact(self):
        with self.assertRaises(TypeError):
            fact_to_neuron("not a fact")  # type: ignore[arg-type]


class ConsolidationTests(unittest.TestCase):
    def test_single_fact_no_synapses(self):
        neurons, synapses = consolidate_facts_to_graph((make_fact(),))
        self.assertEqual(len(neurons), 1)
        self.assertEqual(synapses, ())

    def test_disagreement_creates_contradicts_synapse(self):
        a = make_fact(value="a runtime", source="https://a.example")
        b = make_fact(value="a library", source="https://b.example")
        neurons, synapses = consolidate_facts_to_graph((a, b))
        self.assertEqual(len(neurons), 2)
        self.assertEqual(len(synapses), 1)
        syn = synapses[0]
        self.assertEqual(syn.relationship, "Contradicts")
        self.assertEqual(syn.status, "Active")
        self.assertEqual(syn.from_neuron_id, fact_to_neuron(a).neuron_id)
        self.assertEqual(syn.to_neuron_id, fact_to_neuron(b).neuron_id)
        self.assertIn("disagree", syn.rationale)

    def test_matching_facts_collapse_to_one_neuron(self):
        # Same subject/predicate/value => same deterministic fact_id => one
        # neuron, no contradiction (they agree, not disagree).
        a = make_fact(value="a runtime")
        b = make_fact(value="a runtime", source="https://b.example")
        neurons, synapses = consolidate_facts_to_graph((a, b))
        self.assertEqual(len(neurons), 1)
        self.assertEqual(synapses, ())

    def test_independent_facts_no_synapse(self):
        a = make_fact(subject="Capri", predicate="is", value="a runtime")
        b = make_fact(subject="Python", predicate="is", value="a language")
        _, synapses = consolidate_facts_to_graph((a, b))
        self.assertEqual(synapses, ())

    def test_accepts_single_fact(self):
        neurons, synapses = consolidate_facts_to_graph(make_fact())
        self.assertEqual(len(neurons), 1)

    def test_rejects_mixed_types(self):
        with self.assertRaises(TypeError):
            consolidate_facts_to_graph((make_fact(), "x"))  # type: ignore[arg-type]

    def test_output_is_graph_snapshot(self):
        neurons, synapses = consolidate_facts_to_graph(
            (make_fact(value="a runtime"), make_fact(value="a library"))
        )
        self.assertTrue(all(isinstance(n, GraphNeuron) for n in neurons))
        self.assertTrue(all(isinstance(s, GraphSynapse) for s in synapses))


if __name__ == "__main__":
    unittest.main()
