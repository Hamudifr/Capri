"""Attack path analysis (S103): attack-graph construction,
reachability, blast-radius quantification, and critical paths.

A dependency-free reference model of attack-path analysis, encoded
as tested primitives (stdlib only) so it can be trained against
offline.

Covers:
- Attack graphs: nodes (assets) and edges (attacker capabilities/
  reachability)
- Reachability: which assets an attacker starting from an entry
  point can reach
- Blast radius: the set of assets affected by compromising a node
- Critical paths: the shortest attack path to high-value targets
- Path enumeration: all simple paths from entry to target
- Attack-path risk: scoring paths by target value and length
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field

__all__ = [
    "AttackPathError",
    "AttackNode",
    "AttackGraph",
    "PathVerdict",
    "is_reachable",
    "all_paths",
    "BlastRadius",
    "blast_radius",
    "AttackPath",
    "CriticalPathFinder",
]


class AttackPathError(Exception):
    """Raised on invalid attack-path inputs."""


@dataclass
class AttackNode:
    """A node in the attack graph (an asset or trust boundary)."""

    name: str
    value: str = "normal"      # normal, high, critical
    compromised_cost: float = 1.0   # effort to compromise this node

    def __post_init__(self) -> None:
        if self.value not in ("normal", "high", "critical"):
            raise AttackPathError(f"unknown value: {self.value}")


@dataclass
class AttackGraph:
    """An attack graph: nodes plus directed reachability edges."""

    nodes: dict[str, AttackNode] = field(default_factory=dict)
    edges: dict[str, set[str]] = field(default_factory=dict)

    def add_node(self, node: AttackNode) -> None:
        self.nodes[node.name] = node
        self.edges.setdefault(node.name, set())

    def add_edge(self, source: str, target: str) -> None:
        if source not in self.nodes or target not in self.nodes:
            raise AttackPathError("edge references unknown node")
        self.edges[source].add(target)

    def neighbors(self, name: str) -> set[str]:
        return set(self.edges.get(name, set()))


def is_reachable(graph: AttackGraph, start: str, target: str) -> bool:
    """BFS reachability from start to target."""
    if start not in graph.nodes or target not in graph.nodes:
        return False
    visited = {start}
    queue = deque([start])
    while queue:
        node = queue.popleft()
        if node == target:
            return True
        for neighbor in graph.neighbors(node):
            if neighbor not in visited:
                visited.add(neighbor)
                queue.append(neighbor)
    return False


def all_paths(graph: AttackGraph, start: str, target: str,
              max_depth: int = 10) -> list[list[str]]:
    """Enumerate all simple paths from start to target."""
    paths: list[list[str]] = []
    if start not in graph.nodes or target not in graph.nodes:
        return paths

    def dfs(node: str, trail: list[str]) -> None:
        if len(trail) > max_depth:
            return
        if node == target:
            paths.append(list(trail))
            return
        for neighbor in graph.neighbors(node):
            if neighbor not in trail:
                trail.append(neighbor)
                dfs(neighbor, trail)
                trail.pop()

    dfs(start, [start])
    return paths


@dataclass
class PathVerdict:
    """Result of a path check."""

    reachable: bool
    shortest_length: int = 0


@dataclass
class BlastRadius:
    """The blast radius of compromising a node."""

    node: str
    affected: set[str] = field(default_factory=set)
    total_value: str = "normal"

    @property
    def size(self) -> int:
        return len(self.affected)


def blast_radius(graph: AttackGraph, node: str) -> BlastRadius:
    """Compute the blast radius: nodes reachable FROM the compromised
    node (downstream impact)."""
    radius = BlastRadius(node)
    if node not in graph.nodes:
        return radius
    visited = {node}
    queue = deque([node])
    while queue:
        current = queue.popleft()
        for neighbor in graph.neighbors(current):
            if neighbor not in visited:
                visited.add(neighbor)
                radius.affected.add(neighbor)
                queue.append(neighbor)
    values = [graph.nodes[n].value for n in radius.affected]
    if "critical" in values:
        radius.total_value = "critical"
    elif "high" in values:
        radius.total_value = "high"
    return radius


@dataclass
class AttackPath:
    """An attack path with risk scoring."""

    nodes: list[str]
    cost: float
    target_value: str

    @property
    def risk(self) -> float:
        """Path risk: target value weight × 1/cost."""
        value_weight = {"normal": 1.0, "high": 2.0, "critical": 3.0}
        return value_weight[self.target_value] / self.cost


@dataclass
class CriticalPathFinder:
    """Finds the highest-risk attack paths to critical targets."""

    graph: AttackGraph

    def shortest_to_target(self, start: str, target: str
                           ) -> AttackPath | None:
        """Shortest path to a target, weighted by node cost."""
        if start not in self.graph.nodes or target not in self.graph.nodes:
            return None
        # Dijkstra over compromised_cost.
        import heapq
        best = {start: 0.0}
        previous: dict[str, str | None] = {start: None}
        queue = [(0.0, start)]
        while queue:
            cost, node = heapq.heappop(queue)
            if node == target:
                trail: list[str] = []
                current: str | None = node
                while current is not None:
                    trail.append(current)
                    current = previous[current]
                trail.reverse()
                return AttackPath(
                    trail, cost, self.graph.nodes[target].value)
            if cost > best.get(node, float("inf")):
                continue
            for neighbor in self.graph.neighbors(node):
                next_cost = cost + self.graph.nodes[neighbor].compromised_cost
                if next_cost < best.get(neighbor, float("inf")):
                    best[neighbor] = next_cost
                    previous[neighbor] = node
                    heapq.heappush(queue, (next_cost, neighbor))
        return None

    def critical_paths(self, start: str, max_results: int = 3
                       ) -> list[AttackPath]:
        """Find the highest-risk paths to critical/high-value targets."""
        high_value = [n for n, node in self.graph.nodes.items()
                      if node.value in ("critical", "high")]
        paths: list[AttackPath] = []
        for target in high_value:
            path = self.shortest_to_target(start, target)
            if path is not None:
                paths.append(path)
        paths.sort(key=lambda p: p.risk, reverse=True)
        return paths[:max_results]
