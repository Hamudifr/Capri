"""Tests for S103 — attack path analysis."""

from __future__ import annotations

import unittest

from capri_runtime.attack_path import (
    AttackGraph,
    AttackNode,
    AttackPath,
    AttackPathError,
    BlastRadius,
    CriticalPathFinder,
    PathVerdict,
    all_paths,
    blast_radius,
    is_reachable,
)


def build_graph() -> AttackGraph:
    graph = AttackGraph()
    for name, value in [
        ("entry", "normal"), ("fw", "normal"), ("web", "high"),
        ("db", "critical"), ("backup", "high"),
    ]:
        graph.add_node(AttackNode(name, value))
    graph.add_edge("entry", "fw")
    graph.add_edge("fw", "web")
    graph.add_edge("web", "db")
    graph.add_edge("db", "backup")
    graph.add_edge("entry", "web")
    return graph


class TestReachability(unittest.TestCase):
    def test_reachable(self) -> None:
        graph = build_graph()
        self.assertTrue(is_reachable(graph, "entry", "db"))

    def test_unreachable(self) -> None:
        graph = build_graph()
        graph.add_node(AttackNode("isolated"))
        self.assertFalse(is_reachable(graph, "entry", "isolated"))

    def test_unknown_nodes(self) -> None:
        graph = build_graph()
        self.assertFalse(is_reachable(graph, "ghost", "db"))


class TestPaths(unittest.TestCase):
    def test_all_paths(self) -> None:
        graph = build_graph()
        paths = all_paths(graph, "entry", "db")
        self.assertEqual(len(paths), 2)
        for path in paths:
            self.assertEqual(path[0], "entry")
            self.assertEqual(path[-1], "db")

    def test_no_paths(self) -> None:
        graph = build_graph()
        graph.add_node(AttackNode("isolated"))
        self.assertEqual(all_paths(graph, "entry", "isolated"), [])


class TestBlastRadius(unittest.TestCase):
    def test_radius(self) -> None:
        graph = build_graph()
        radius: BlastRadius = blast_radius(graph, "web")
        self.assertEqual(radius.affected, {"db", "backup"})
        self.assertEqual(radius.total_value, "critical")

    def test_entry_radius(self) -> None:
        graph = build_graph()
        radius = blast_radius(graph, "entry")
        self.assertEqual(radius.size, 4)
        self.assertEqual(radius.total_value, "critical")

    def test_unknown_node(self) -> None:
        graph = build_graph()
        radius = blast_radius(graph, "ghost")
        self.assertEqual(radius.size, 0)


class TestCriticalPaths(unittest.TestCase):
    def test_shortest_to_target(self) -> None:
        graph = build_graph()
        finder = CriticalPathFinder(graph)
        path: AttackPath | None = finder.shortest_to_target(
            "entry", "db")
        self.assertIsNotNone(path)
        assert path is not None
        self.assertEqual(path.nodes, ["entry", "web", "db"])
        self.assertEqual(path.target_value, "critical")
        self.assertEqual(path.cost, 2.0)  # entry -> web -> db, cost 1 each

    def test_critical_paths(self) -> None:
        graph = build_graph()
        finder = CriticalPathFinder(graph)
        paths = finder.critical_paths("entry")
        self.assertTrue(paths)
        # Risk ranks value/cost: web (high/1) outranks db (critical/2).
        self.assertEqual(paths[0].nodes[-1], "web")
        self.assertEqual({p.nodes[-1] for p in paths},
                         {"web", "db", "backup"})

    def test_no_path(self) -> None:
        graph = build_graph()
        graph.add_node(AttackNode("isolated"))
        finder = CriticalPathFinder(graph)
        self.assertIsNone(finder.shortest_to_target("entry", "isolated"))


class TestGraph(unittest.TestCase):
    def test_invalid_edge(self) -> None:
        graph = build_graph()
        with self.assertRaises(AttackPathError):
            graph.add_edge("entry", "ghost")

    def test_invalid_value(self) -> None:
        with self.assertRaises(AttackPathError):
            AttackNode("x", value="ultra")


if __name__ == "__main__":
    unittest.main()
