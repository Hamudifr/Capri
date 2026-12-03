"""LangGraph patterns core (S759).

Deterministic, stdlib-only model of langchain-ai/langgraph's orchestration
disciplines: building stateful, long-running agents as graphs with durable
execution, human-in-the-loop interrupts, and tiered memory. The adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, review, and executable distillation** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(text)`` -> documented anti-patterns
  (state_overwritten, graph_unvalidated, checkpoint_skipped,
  interrupt_missing, policy_unset, memory_confused);
* ``CHANNEL_TYPES`` / ``channel_type(semantics)`` -> the state-channel
  aggregation type a state-update pattern implies;
* ``graph_topology(nodes, edges)`` -> analyze a graph for reachability,
  cycles, and dead-ends;
* ``checkpoint_resume(checkpointed, thread_id)`` -> the durable-execution
  resume decision;
* ``interrupt_gate(requires_human, response_schema)`` -> the
  human-in-the-loop gate decision;
* ``node_policy(retry, cache, timeout)`` -> the node policy bundle;
* ``memory_tier(persistence)`` -> the short-term vs long-term memory tier;
* ``LangGraphReview`` / ``review_langgraph_code(text)`` -> a deterministic
  review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

__all__ = [
    "AREA_STATE", "AREA_GRAPH", "AREA_CHECKPOINT", "AREA_INTERRUPT",
    "AREA_POLICY", "AREA_MEMORY",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "CHANNEL_TYPES",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "channel_type", "graph_topology", "checkpoint_resume",
    "interrupt_gate", "node_policy", "memory_tier",
    "LangGraphReview", "review_langgraph_code", "format_review",
]

AREA_STATE = "state"
AREA_GRAPH = "graph"
AREA_CHECKPOINT = "checkpoint"
AREA_INTERRUPT = "interrupt"
AREA_POLICY = "policy"
AREA_MEMORY = "memory"

PATTERN_AREAS: Dict[str, str] = {
    AREA_STATE: 'State: define the state schema and choose the channel aggregation for each field',
    AREA_GRAPH: 'Graph: structure nodes, edges, branching, and subgraphs, and validate the topology',
    AREA_CHECKPOINT: 'Checkpoint: persist state for durable execution and resume after failure',
    AREA_INTERRUPT: 'Interrupt: gate human-in-the-loop decisions with an explicit interrupt point',
    AREA_POLICY: 'Policy: set retry, cache, timeout, and error-handling policies on every node',
    AREA_MEMORY: 'Memory: separate short-term working memory from long-term persistent memory',
}

IDIOMS: Dict[str, str] = {
    AREA_STATE: 'Choose the channel aggregation that matches each state field update',
    AREA_GRAPH: 'Validate graph topology before running: reachability, cycles, dead-ends',
    AREA_CHECKPOINT: 'Checkpoint every step so execution can resume after failure',
    AREA_INTERRUPT: 'Pause at human-decision points with an explicit interrupt',
    AREA_POLICY: 'Set retry, cache, and timeout policies on every node',
    AREA_MEMORY: 'Keep short-term working memory separate from long-term memory',
}

# The state-channel aggregation types LangGraph defines, each with the
# update semantics it implies.
CHANNEL_TYPES: Dict[str, str] = {
    "last_value": 'Keep the last value written (overwrite semantics)',
    "binary_aggregate": 'Combine values with a binary operator (add, append)',
    "delta": 'Apply incremental delta updates to the accumulated value',
    "ephemeral": 'Hold a value that does not persist across super-steps',
    "barrier": 'Wait for a named set of values before proceeding',
    "topic": 'Route updates by topic for fan-out/fan-in',
    "untracked": 'Hold a value not tracked in the checkpoint',
    "any_value": 'Accept any value with no aggregation constraint',
}

ANTI_PATTERNS: Dict[str, str] = {
    'state_overwritten': 'A state field updated with the wrong channel, losing prior values',
    'graph_unvalidated': 'A graph run without validating reachability, cycles, or dead-ends',
    'checkpoint_skipped': 'Running without checkpointing, so failure loses all progress',
    'interrupt_missing': 'A human-decision point with no interrupt gate',
    'policy_unset': 'A node with no retry, cache, or timeout policy',
    'memory_confused': 'Mixing short-term working memory with long-term persistent memory',
}

# Each anti-pattern is data: a human description, the affirmative regex
# (trigger), and the guard regex (the positive restatement that suppresses a
# false positive).
_ANTI_DEFS: Dict[str, Dict[str, str]] = {
    'state_overwritten': {
        'description': 'A state field updated with the wrong channel, losing prior values',
        'affirm': r"state field updated with the wrong channel, losing prior values",
        'guard': r"state field updated with the matching channel aggregation",
    },
    'graph_unvalidated': {
        'description': 'A graph run without validating reachability, cycles, or dead-ends',
        'affirm': r"graph run without validating reachability, cycles, or dead-ends",
        'guard': r"graph topology validated for reachability, cycles, and dead-ends",
    },
    'checkpoint_skipped': {
        'description': 'Running without checkpointing, so failure loses all progress',
        'affirm': r"running without checkpointing, so failure loses all progress",
        'guard': r"checkpointing enabled so failure can resume from the last step",
    },
    'interrupt_missing': {
        'description': 'A human-decision point with no interrupt gate',
        'affirm': r"human-decision point with no interrupt gate",
        'guard': r"human-decision point gated with an explicit interrupt",
    },
    'policy_unset': {
        'description': 'A node with no retry, cache, or timeout policy',
        'affirm': r"node with no retry, cache, or timeout policy",
        'guard': r"node configured with retry, cache, and timeout policies",
    },
    'memory_confused': {
        'description': 'Mixing short-term working memory with long-term persistent memory',
        'affirm': r"short-term working memory mixed with long-term persistent memory",
        'guard': r"short-term and long-term memory kept in separate tiers",
    },
}

# Classify signals per area: distinctive phrases derived from CONCERNS.
_CLASSIFY_SIGNALS = {
    AREA_STATE: ['state schema', 'channel aggregation', 'state channel'],
    AREA_GRAPH: ['graph topology', 'graph structure', 'nodes and edges'],
    AREA_CHECKPOINT: ['checkpoint', 'durable execution', 'resume after failure'],
    AREA_INTERRUPT: ['interrupt gate', 'human-in-the-loop', 'human decision point'],
    AREA_POLICY: ['node policy', 'retry policy', 'timeout policy', 'policies on every node'],
    AREA_MEMORY: ['memory tier', 'short-term memory', 'long-term memory'],
}


def _check_anti(defs: Dict[str, str], text: str) -> bool:
    """Return True if an anti-pattern fires: affirm matches and guard does not."""
    if not re.search(defs["affirm"], text, re.IGNORECASE):
        return False
    return not re.search(defs["guard"], text, re.IGNORECASE)


def classify_pattern_area(concern: str) -> str:
    """Return the canonical area for a concern string."""
    c = concern.strip().lower()
    for area in (AREA_STATE, AREA_GRAPH, AREA_CHECKPOINT,
                 AREA_INTERRUPT, AREA_POLICY, AREA_MEMORY):
        for sig in _CLASSIFY_SIGNALS[area]:
            if sig in c:
                return area
    return AREA_STATE


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_STATE])


def detect_anti_pattern(text: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, defs in _ANTI_DEFS.items():
        if _check_anti(defs, text):
            hits.append(name)
    return sorted(hits)


# Keyword -> channel type. Ordered so the most specific match wins.
_CHANNEL_KEYWORDS: Tuple[Tuple[str, Tuple[str, ...]], ...] = (
    ("barrier", ("barrier", "wait for a named", "wait for named", "wait for a set")),
    ("topic", ("topic", "fan-out", "fan-in", "route by topic")),
    ("ephemeral", ("ephemeral", "does not persist", "not persist across")),
    ("untracked", ("untracked", "not tracked in checkpoint")),
    ("delta", ("delta", "incremental update", "apply a delta")),
    ("binary_aggregate", ("combine", "binary operator", "append", "add to")),
    ("any_value", ("any value", "no aggregation", "no constraint")),
    ("last_value", ("last value", "overwrite", "keep the last")),
)


def channel_type(semantics: str) -> str:
    """Return the state-channel aggregation type for a state-update pattern.

    Matches the semantics against the per-channel keyword sets, most-specific
    first. Defaults to ``last_value`` (the simplest overwrite semantics) when
    no keyword matches — the conservative default is to keep the last value
    written.
    """
    s = semantics.strip().lower()
    for ctype, keywords in _CHANNEL_KEYWORDS:
        if any(kw in s for kw in keywords):
            return ctype
    return "last_value"


def graph_topology(
    nodes: List[str],
    edges: List[Tuple[str, str]],
) -> Dict[str, object]:
    """Analyze a graph's topology: reachability, cycles, and dead-ends.

    ``nodes`` is the node set; ``edges`` is a list of ``(from, to)`` pairs.
    Returns a dict with the unreachable nodes (not reachable from any node
    with no incoming edge, i.e. a start), the dead-end nodes (no outgoing
    edges, excluding intentional terminals), and whether a cycle exists.
    """
    node_set = set(nodes)
    adj: Dict[str, set] = {n: set() for n in nodes}
    indeg: Dict[str, int] = {n: 0 for n in nodes}
    for src, tgt in edges:
        if src in adj and tgt in adj:
            adj[src].add(tgt)
            indeg[tgt] += 1

    # Reachability from start nodes (no incoming edges AND at least one
    # outgoing edge). Isolated nodes (no edges at all) are unreachable.
    starts = [n for n in nodes if indeg[n] == 0 and adj[n]]
    reachable: set = set()
    stack = list(starts)
    while stack:
        cur = stack.pop()
        if cur in reachable:
            continue
        reachable.add(cur)
        stack.extend(adj[cur])
    unreachable = [n for n in nodes if n not in reachable]

    # Dead-ends: no outgoing edges.
    dead_ends = [n for n in nodes if not adj[n]]

    # Cycle detection via DFS coloring.
    has_cycle = False
    color: Dict[str, int] = {n: 0 for n in nodes}  # 0 unvisited, 1 visiting, 2 done

    def _dfs(node: str) -> bool:
        nonlocal has_cycle
        color[node] = 1
        for nxt in adj[node]:
            if color[nxt] == 1:
                has_cycle = True
                return True
            if color[nxt] == 0 and _dfs(nxt):
                return True
        color[node] = 2
        return False

    for n in nodes:
        if color[n] == 0:
            if _dfs(n):
                break

    return {
        "unreachable": sorted(unreachable),
        "dead_ends": sorted(dead_ends),
        "has_cycle": has_cycle,
    }


def checkpoint_resume(
    checkpointed: bool,
    thread_id: Optional[str] = None,
) -> str:
    """Return the durable-execution resume decision.

    ``"resume"`` when the run is checkpointed and a thread id is present
    (state can be restored and execution resumed); ``"no_resume"`` when
    checkpointing is off; ``"incomplete"`` when checkpointing is on but no
    thread id is set (checkpoints exist but cannot be addressed).
    """
    if not checkpointed:
        return "no_resume"
    if not thread_id:
        return "incomplete"
    return "resume"


def interrupt_gate(
    requires_human: bool,
    response_schema: Optional[str] = None,
) -> str:
    """Return the human-in-the-loop gate decision.

    ``"interrupt"`` when a human decision is required and a response schema
    is declared (the interrupt can present a structured prompt and accept a
    structured response); ``"blocked"`` when a human decision is required
    but no response schema is set (the interrupt cannot be resolved);
    ``"proceed"`` when no human decision is required.
    """
    if not requires_human:
        return "proceed"
    if not response_schema:
        return "blocked"
    return "interrupt"


def node_policy(
    *,
    retry: bool = False,
    cache: bool = False,
    timeout: Optional[float] = None,
) -> Dict[str, object]:
    """Return the node policy bundle for retry, cache, and timeout.

    Returns a dict with each policy set or ``None``. A node with no policy
    at all (all unset) is flagged ``configured: False`` — the discipline is
    to set at least a retry policy on every node.
    """
    configured = retry or cache or timeout is not None
    return {
        "retry": retry,
        "cache": cache,
        "timeout": timeout,
        "configured": configured,
    }


def memory_tier(persistence: str = "short") -> str:
    """Return the memory tier for a persistence requirement.

    ``"short_term"`` for working memory that only needs to survive the
    current run (checkpointed state); ``"long_term"`` for memory that must
    persist across sessions (the store). Unknown values default to
    ``short_term``.
    """
    p = persistence.strip().lower()
    if p in ("long", "long_term", "persistent", "cross_session", "store"):
        return "long_term"
    return "short_term"


@dataclass(frozen=True)
class LangGraphReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_langgraph_code(text: str) -> LangGraphReview:
    area = classify_pattern_area(text)
    return LangGraphReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(text)),
        idiom=select_idiom(area),
    )


def format_review(review: LangGraphReview) -> str:
    lines = ["# LangGraph Review", ""]
    lines.append(f"area: {review.area}")
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    else:
        lines.append("anti-patterns: none")
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
