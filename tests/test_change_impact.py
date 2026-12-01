"""Tests for capri_runtime.change_impact - dependency blast-radius analyzer."""
from __future__ import annotations

import unittest

from capri_runtime.change_impact import (
    ChangeImpactError,
    DependencyGraph,
    ImpactReport,
    blast_radius,
)


def _linear_graph():
    """A -> B -> C, with D depending on A."""
    graph = DependencyGraph()
    graph.add_dependencies("A", ("B",))
    graph.add_dependencies("B", ("C",))
    graph.add_dependencies("D", ("A",))
    return graph


class DependencyGraphTests(unittest.TestCase):

    def test_add_node_and_dependency(self) -> None:
        g = DependencyGraph()
        g.add_dependency("A", "B")
        self.assertIn("A", g.nodes)
        self.assertIn("B", g.nodes)
        self.assertEqual(g.dependencies_of("A"), ("B",))

    def test_dependents_of(self) -> None:
        g = _linear_graph()
        self.assertEqual(g.dependents_of("A"), ("D",))
        self.assertEqual(g.dependents_of("C"), ("B",))

    def test_unknown_node_dependencies_raises(self) -> None:
        with self.assertRaises(ChangeImpactError):
            DependencyGraph().dependencies_of("X")

    def test_invalid_node_rejected(self) -> None:
        with self.assertRaises(ChangeImpactError):
            DependencyGraph().add_node("")
        with self.assertRaises(ChangeImpactError):
            DependencyGraph().add_node("x" * 129)

    def test_invalid_dependency_rejected(self) -> None:
        with self.assertRaises(ChangeImpactError):
            DependencyGraph().add_dependency("A", 5)


class BlastRadiusTests(unittest.TestCase):

    def test_full_reverse_reachability(self) -> None:
        g = _linear_graph()
        r = blast_radius(g, ("C",))
        self.assertEqual(r.changed, ("C",))
        self.assertEqual(r.directly_affected, ("B",))
        self.assertEqual(r.affected, ("A", "B", "D"))
        self.assertEqual(r.blast_radius, 3)
        self.assertEqual(r.cycles, ())
        self.assertEqual(r.unverified, ())

    def test_leaf_change_affects_only_its_dependents(self) -> None:
        g = _linear_graph()
        r = blast_radius(g, ("A",))
        self.assertEqual(r.affected, ("D",))
        self.assertEqual(r.directly_affected, ("D",))

    def test_top_node_change_affects_nothing(self) -> None:
        g = _linear_graph()
        r = blast_radius(g, ("D",))
        self.assertEqual(r.affected, ())

    def test_multiple_changed_nodes_union(self) -> None:
        g = _linear_graph()
        r = blast_radius(g, ("A", "D"))
        self.assertEqual(r.affected, ("D",))

    def test_independent_graphs(self) -> None:
        g = DependencyGraph()
        g.add_dependencies("P", ("Q",))
        g.add_dependencies("R", ("S",))
        r = blast_radius(g, ("Q",))
        self.assertEqual(r.affected, ("P",))


class CycleTests(unittest.TestCase):

    def test_cycle_detected_and_marked_unverified(self) -> None:
        g = DependencyGraph()
        g.add_dependencies("A", ("B",))
        g.add_dependencies("B", ("A",))
        g.add_dependencies("C", ("A",))
        r = blast_radius(g, ("A",))
        self.assertEqual(set(r.cycles), {"A", "B"})
        self.assertIn("C", r.affected)
        self.assertEqual(set(r.unverified), {"A", "B"})

    def test_self_loop(self) -> None:
        g = DependencyGraph()
        g.add_dependency("X", "X")
        g.add_dependency("Y", "X")
        r = blast_radius(g, ("X",))
        self.assertEqual(r.cycles, ("X",))
        self.assertEqual(r.affected, ("X", "Y"))
        self.assertEqual(r.unverified, ("X",))


class ValidationTests(unittest.TestCase):

    def test_invalid_inputs_rejected(self) -> None:
        with self.assertRaises(ChangeImpactError):
            blast_radius("not-a-graph", ("A",))
        with self.assertRaises(ChangeImpactError):
            blast_radius(_linear_graph(), "not-a-tuple")
        with self.assertRaises(ChangeImpactError):
            blast_radius(_linear_graph(), ("Z",))  # unknown changed node
        with self.assertRaises(ChangeImpactError):
            blast_radius(_linear_graph(), ("",))


if __name__ == "__main__":
    unittest.main()
