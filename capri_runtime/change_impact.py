"""Change impact blast-radius analyzer - the dependency-graph impact surface, made deterministic.

ECC's ``change-impact`` skill performs evidence-backed impact analysis before
changing code, data, interfaces, or governance documents. Its buildable core is
the **blast-radius computation**: given a dependency graph and the set of
nodes being changed, prove the impact surface - the set of downstream consumers
transitively affected by the change - from real dependencies, and mark
unknowns explicitly. A change to a node affects every node that (transitively)
depends on it; the affected set is the reverse-reachable closure from the
changed nodes.

This module turns that into a deterministic, count-backed analyzer.
`DependencyGraph` holds nodes and their forward dependencies (a node lists the
nodes it depends on). `blast_radius` computes, for a set of changed nodes, the
**directly affected** immediate dependents and the full **affected** set via
reverse traversal, detecting **cycles** in the dependency graph (a cycle means
the affected set cannot be fully resolved, so the affected nodes in the cycle
are marked unverified).

The point is that "what does this change break?" becomes a computed, checkable
answer against the real dependency graph - not a guess from directory names.
Deterministic, offline, stdlib-only.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from capri_core.validation import contains_surrogate


class ChangeImpactError(ValueError):
    """Change-impact input violates the bounded contract."""


@dataclass(slots=True)
class DependencyGraph:
    """A directed dependency graph: each node lists the nodes it depends on."""

    _deps: dict = field(default_factory=dict)

    def add_node(self, node: str) -> None:
        if type(node) is not str or not node.strip() or len(node) > 128:
            raise ChangeImpactError("node is invalid")
        if contains_surrogate(node):
            raise ChangeImpactError("node contains invalid Unicode")
        self._deps.setdefault(node, set())

    def add_dependency(self, node: str, depends_on: str) -> None:
        """Record that ``node`` depends on ``depends_on``."""
        self.add_node(node)
        self.add_node(depends_on)
        self._deps[node].add(depends_on)

    def add_dependencies(self, node: str, depends_on) -> None:
        if type(depends_on) is not tuple or any(
                type(d) is not str for d in depends_on):
            raise ChangeImpactError("depends_on must be a tuple of str")
        for dep in depends_on:
            self.add_dependency(node, dep)

    @property
    def nodes(self) -> tuple:
        return tuple(self._deps)

    def dependencies_of(self, node: str) -> tuple:
        if node not in self._deps:
            raise ChangeImpactError(f"unknown node {node!r}")
        return tuple(sorted(self._deps[node]))

    def dependents_of(self, node: str) -> tuple:
        """The nodes that directly depend on ``node`` (reverse edges)."""
        return tuple(sorted(n for n, deps in self._deps.items() if node in deps))


@dataclass(frozen=True, slots=True)
class ImpactReport:
    """The blast-radius verdict for a set of changed nodes."""

    changed: tuple
    directly_affected: tuple
    affected: tuple
    unverified: tuple
    cycles: tuple

    def __post_init__(self) -> None:
        for name in ("changed", "directly_affected", "affected",
                     "unverified", "cycles"):
            value = getattr(self, name)
            if type(value) is not tuple or any(type(v) is not str for v in value):
                raise ChangeImpactError(f"{name} must be a tuple of str")

    @property
    def blast_radius(self) -> int:
        """The number of affected nodes (the size of the impact surface)."""
        return len(self.affected)


def _detect_cycles(graph: DependencyGraph) -> tuple:
    """Return the set of nodes that participate in a dependency cycle."""
    WHITE, GREY, BLACK = 0, 1, 2
    color = {n: WHITE for n in graph._deps}
    in_cycle = set()

    def visit(node, path):
        color[node] = GREY
        path.add(node)
        for dep in graph._deps.get(node, ()):
            if color.get(dep, WHITE) == GREY:
                # Back edge: dep is on the current path -> cycle.
                in_cycle.add(node)
                in_cycle.add(dep)
            elif color.get(dep, WHITE) == WHITE:
                visit(dep, path)
        path.discard(node)
        color[node] = BLACK

    for node in list(graph._deps):
        if color[node] == WHITE:
            visit(node, set())
    return tuple(sorted(in_cycle))


def blast_radius(graph: DependencyGraph, changed) -> ImpactReport:
    """Compute the impact surface for a set of changed nodes.

    ``affected`` is the set of nodes that transitively depend on any changed
    node (reverse reachability). ``directly_affected`` are the immediate
    dependents. Nodes in a dependency cycle are marked ``unverified`` because
    their full affected set cannot be resolved.
    """
    if type(graph) is not DependencyGraph:
        raise ChangeImpactError("graph must be a DependencyGraph")
    if type(changed) is not tuple or any(
            type(c) is not str or not c for c in changed):
        raise ChangeImpactError("changed must be a tuple of non-empty str")
    for node in changed:
        if node not in graph._deps:
            raise ChangeImpactError(f"changed node {node!r} is not in the graph")

    cycles = _detect_cycles(graph)

    # Reverse reachability: affected nodes are those reachable from changed
    # nodes via dependents edges.
    visited = set()
    directly = set()
    for root in changed:
        for dep in graph.dependents_of(root):
            directly.add(dep)

    # BFS over dependents from the directly-affected set.
    queue = list(directly)
    while queue:
        node = queue.pop()
        if node in visited:
            continue
        visited.add(node)
        for dep in graph.dependents_of(node):
            if dep not in visited:
                queue.append(dep)

    affected = tuple(sorted(visited))
    unverified = tuple(sorted(n for n in affected if n in cycles))
    return ImpactReport(tuple(sorted(changed)), tuple(sorted(directly)),
                        affected, unverified, cycles)
