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
    "state_schema_valid", "reducer_decision", "retry_policy_decision",
    "node_cache_policy_decision", "node_timeout_policy_decision", "node_trace_policy_decision",
    "node_error_handling_decision", "stream_writer_decision", "node_store_decision",
    "checkpoint_saver_decision", "subgraph_decision", "stream_mode_decision",
    "durable_execution_decision", "human_in_the_loop_decision", "memory_tier_persistence_decision",
    "LangGraphReview", "review_langgraph_code", "format_review",
    "state_channel_decision",
    "state_coercion_decision",
    "node_input_decision",
    "state_graph_decision",
    "compiled_graph_decision",
    "control_branch_decision",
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


# --- S768 deepening: schema, reducer & retry-policy distillations --------
# Deterministic decision functions grounded in LangGraph's state-schema and
# node-policy source: the state-schema validity contract
# (state-schema.py _warn_invalid_state_schema), the channel/reducer model
# (LastValue vs BinaryOperatorAggregate), and the node retry policy
# (node-policy.py StateNodeSpec.retry_policy).


def state_schema_valid(schema):
    """Validate a state-schema declaration against LangGraph's contract.

    Mirrors LangGraph's ``_warn_invalid_state_schema``: a state schema must be
    a type (a TypedDict) or an ``Annotated[type, reducer]`` — a bare generic
    with no reducer is invalid because state updates would not aggregate
    correctly.

    Args:
        schema: a schema declaration string.

    Returns:
        A dict: ``{"valid", "has_reducer", "reason"}``.
    """
    s = str(schema or "")
    if not s.strip():
        return {"valid": False, "has_reducer": False, "reason": "schema declaration is empty"}
    has_reducer = "annotated" in s.lower() or "reducer" in s.lower()
    # A bare generic with no annotation is invalid (no reducer -> updates overwrite).
    if not has_reducer:
        return {"valid": False, "has_reducer": False,
                "reason": ("schema lacks a reducer; use Annotated[type, reducer] so state "
                           "updates aggregate correctly")}
    return {"valid": True, "has_reducer": True,
            "reason": "schema is a valid Annotated[type, reducer] declaration"}


def reducer_decision(multiple_writers, update_semantics=None):
    """Decide the channel reducer for a state key.

    Mirrors LangGraph's channel model: ``LastValue`` (overwrite) is correct
    when a single node owns a key; ``BinaryOperatorAggregate`` (merge, e.g.
    ``operator.add``) is required when multiple nodes write the same key so
    their updates combine rather than clobber each other.

    Args:
        multiple_writers: whether more than one node writes this state key.
        update_semantics: optional semantics hint (append, merge, overwrite, ...).

    Returns:
        A dict: ``{"channel", "reason"}``.
    """
    semantics = str(update_semantics or "").strip().lower()
    if multiple_writers:
        return {"channel": "binary_operator_aggregate",
                "reason": ("multiple nodes write this key; use a BinaryOperatorAggregate "
                           "reducer so updates merge rather than clobber")}
    if semantics in ("overwrite", "replace", "last"):
        return {"channel": "last_value",
                "reason": "single writer with overwrite semantics; LastValue is correct"}
    return {"channel": "last_value",
            "reason": "single writer; LastValue (keep the last value) is the conservative default"}


def retry_policy_decision(failure_mode, is_transient=True, max_attempts=3):
    """Decide the retry policy for a node.

    Mirrors LangGraph's ``StateNodeSpec.retry_policy``: transient failures
    (network, rate limits) warrant retrying with backoff; deterministic
    failures (bad input, assertion errors) should not be retried — they will
    fail identically each attempt.

    Args:
        failure_mode: a description of the node's failure mode.
        is_transient: whether the failure is transient.
        max_attempts: the maximum attempts for a transient failure.

    Returns:
        A dict: ``{"should_retry", "attempts", "reason"}``.
    """
    if not is_transient:
        return {"should_retry": False, "attempts": 0,
                "reason": ("failure is deterministic; retrying would fail identically, "
                           "so fail fast without a retry policy")}
    return {"should_retry": True, "attempts": max_attempts,
            "reason": ("failure is transient; set a retry policy with "
                       f"{max_attempts} attempts and backoff")}


def node_cache_policy_decision(policy: str) -> Dict[str, object]:
    """Decide the LangGraph node cache policy.

    Mirrors LangGraph's node policies: a node can declare a CachePolicy
    so its results are cached across runs.

    Args:
        policy: the cache policy description.

    Returns:
        A dict: ``{"cache", "reason"}``.
    """
    p = str(policy or "").strip().lower()
    if not p or p in ("none", "off", "disabled"):
        return {"cache": "none",
                "reason": "no cache policy; the node result is not cached"}
    return {"cache": p,
            "reason": f"cache policy {p!r}; the node result is cached across runs"}


def node_timeout_policy_decision(policy: str) -> Dict[str, object]:
    """Decide the LangGraph node timeout policy.

    Mirrors LangGraph's node policies: a node can declare a
    TimeoutPolicy bounding how long it may run.

    Args:
        policy: the timeout policy description.

    Returns:
        A dict: ``{"timeout", "reason"}``.
    """
    p = str(policy or "").strip().lower()
    if not p or p in ("none", "off", "unbounded"):
        return {"timeout": "unbounded",
                "reason": "no timeout policy; the node run is not time-bounded"}
    return {"timeout": p,
            "reason": f"timeout policy {p!r}; the node run is time-bounded"}


def node_trace_policy_decision(policy: str) -> Dict[str, object]:
    """Decide the LangGraph node trace policy.

    Mirrors LangGraph's node policies: a node can declare a
    TracePolicy controlling how its execution is traced.

    Args:
        policy: the trace policy description.

    Returns:
        A dict: ``{"trace", "reason"}``.
    """
    p = str(policy or "").strip().lower()
    if not p or p in ("none", "off"):
        return {"trace": "none",
                "reason": "no trace policy; the node execution is not traced"}
    return {"trace": p,
            "reason": f"trace policy {p!r}; the node execution is traced"}


def node_error_handling_decision(handled: bool) -> Dict[str, object]:
    """Decide the LangGraph node error-handling decision.

    Mirrors LangGraph's node policies: a node can declare error
    handling so failures are caught and routed rather than propagated.

    Args:
        handled: whether the node declares error handling.

    Returns:
        A dict: ``{"handled", "reason"}``.
    """
    if handled:
        return {"handled": True,
                "reason": "node declares error handling; failures are caught and routed"}
    return {"handled": False,
            "reason": "node does not declare error handling; failures propagate"}


def stream_writer_decision(writer: bool) -> Dict[str, object]:
    """Decide the LangGraph stream-writer decision.

    Mirrors LangGraph's nodes: a node can accept a ``StreamWriter`` to
    emit custom streaming events during execution.

    Args:
        writer: whether the node uses a StreamWriter.

    Returns:
        A dict: ``{"writer", "reason"}``.
    """
    if writer:
        return {"writer": True,
                "reason": "node accepts a StreamWriter; it emits custom streaming events"}
    return {"writer": False,
            "reason": "node does not accept a StreamWriter; it emits no custom events"}


def node_store_decision(store: bool) -> Dict[str, object]:
    """Decide the LangGraph node-store decision.

    Mirrors LangGraph's nodes: a node can accept a ``BaseStore`` to
    read and write long-term store data during execution.

    Args:
        store: whether the node accepts a BaseStore.

    Returns:
        A dict: ``{"store", "reason"}``.
    """
    if store:
        return {"store": True,
                "reason": "node accepts a BaseStore; it reads and writes long-term data"}
    return {"store": False,
            "reason": "node does not accept a BaseStore; it uses only graph state"}


def checkpoint_saver_decision(saver: bool) -> Dict[str, object]:
    """Decide the LangGraph checkpoint-saver decision.

    Mirrors LangGraph's checkpointing: checkpoint savers persist graph
    state so runs can be resumed after interruption.

    Args:
        saver: whether a checkpoint saver is configured.

    Returns:
        A dict: ``{"saver", "reason"}``.
    """
    if saver:
        return {"saver": True,
                "reason": "checkpoint saver configured; graph state persists for resume"}
    return {"saver": False,
            "reason": "no checkpoint saver; graph state is not persisted for resume"}


def subgraph_decision(subgraph: bool) -> Dict[str, object]:
    """Decide the LangGraph subgraph decision.

    Mirrors LangGraph's graphs: a graph can be nested as a subgraph,
    composing smaller graphs into larger orchestrations.

    Args:
        subgraph: whether the graph is used as a subgraph.

    Returns:
        A dict: ``{"subgraph", "reason"}``.
    """
    if subgraph:
        return {"subgraph": True,
                "reason": "graph used as a subgraph; smaller graphs compose into larger ones"}
    return {"subgraph": False,
            "reason": "graph is not a subgraph; it is a standalone orchestration"}


def stream_mode_decision(mode: str) -> str:
    """Decide the LangGraph stream mode.

    Mirrors LangGraph's streaming: the graph can stream in different
    modes (values, updates, messages, custom) as it runs.

    Args:
        mode: the stream mode description.

    Returns:
        One of ``values``, ``updates``, ``messages``, or ``custom``.
    """
    m = str(mode or "").strip().lower()
    if "message" in m:
        return {"stream_mode": "messages", "reason": "Decide the LangGraph stream mode."}
    if "update" in m:
        return {"stream_mode": "updates", "reason": "Decide the LangGraph stream mode."}
    if "custom" in m or "event" in m:
        return {"stream_mode": "custom", "reason": "Decide the LangGraph stream mode."}
    if "value" in m:
        return {"stream_mode": "values", "reason": "Decide the LangGraph stream mode."}
    return {"stream_mode": "values", "reason": "Decide the LangGraph stream mode."}


def durable_execution_decision(durable: bool) -> Dict[str, object]:
    """Decide the LangGraph durable-execution decision.

    Mirrors LangGraph's core concept: durable execution lets a graph's
    state survive interruption and resume cleanly.

    Args:
        durable: whether the graph uses durable execution.

    Returns:
        A dict: ``{"durable", "reason"}``.
    """
    if durable:
        return {"durable": True,
                "reason": "durable execution; the graph state survives interruption and resumes"}
    return {"durable": False,
            "reason": "not durable; the graph state does not survive interruption"}


def human_in_the_loop_decision(hitl: bool) -> Dict[str, object]:
    """Decide the LangGraph human-in-the-loop decision.

    Mirrors LangGraph's core concept: human-in-the-loop lets a graph
    interrupt to wait for human input before continuing.

    Args:
        hitl: whether human-in-the-loop is used.

    Returns:
        A dict: ``{"hitl", "reason"}``.
    """
    if hitl:
        return {"hitl": True,
                "reason": "human-in-the-loop; the graph interrupts to wait for human input"}
    return {"hitl": False,
            "reason": "no human-in-the-loop; the graph runs without human input"}


def memory_tier_persistence_decision(persistent: bool) -> Dict[str, object]:
    """Decide the LangGraph memory-tier-persistence decision.

    Mirrors LangGraph's memory tiers: memory can be persisted across
    runs in different tiers (short, long, store).

    Args:
        persistent: whether the memory tier is persisted.

    Returns:
        A dict: ``{"persistent", "reason"}``.
    """
    if persistent:
        return {"persistent": True,
                "reason": "memory tier persisted; memory survives across runs"}
    return {"persistent": False,
            "reason": "memory tier not persisted; memory is ephemeral"}


def state_channel_decision(channel: str) -> Dict[str, object]:
    """Decide the state_channel_decision decision.

Mirrors LangGraph's state schema: state fields map to channel types.

    Args:
        channel: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    choices = {
        "last_value": "LastValue channel keeps the last written value",
        "binary_operator": "BinaryOperatorAggregate merges writes with an operator",
        "managed_value": "ManagedValueSpec manages the field externally",
    }
    key = channel.strip().lower()
    return {"channel": key,
            "reason": choices.get(key, "unrecognised channel; LastValue default")}



def state_coercion_decision(coerced: bool) -> Dict[str, object]:
    """Decide the state_coercion_decision decision.

Mirrors LangGraph's state schema: ``_coerce_state`` maps raw input into
the state schema.

    Args:
        coerced: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if coerced:
        return {"coerced": True,
                "reason": "_coerce_state maps raw input into the state schema"}
    return {"coerced": False,
            "reason": "input used as-is without state coercion"}



def node_input_decision(input_kind: str) -> Dict[str, object]:
    """Decide the node_input_decision decision.

Mirrors LangGraph's node policies: nodes receive config, writer and
store inputs depending on their capabilities.

    Args:
        input_kind: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    choices = {
        "node": "plain node receives only state",
        "config": "node receives state and config",
        "writer": "node receives state and a stream writer",
        "store": "node receives state and a store",
    }
    key = input_kind.strip().lower()
    return {"input_kind": key,
            "reason": choices.get(key, "unrecognised node input kind; plain node default")}



def state_graph_decision(declared: bool) -> Dict[str, object]:
    """Decide the state_graph_decision decision.

Mirrors LangGraph's state schema: a StateGraph declares the graph.

    Args:
        declared: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if declared:
        return {"declared": True,
                "reason": "StateGraph declares the graph"}
    return {"declared": False,
            "reason": "no StateGraph; graph not declared"}



def compiled_graph_decision(compiled: bool) -> Dict[str, object]:
    """Decide the compiled_graph_decision decision.

Mirrors LangGraph's state schema: a StateGraph compiles to a
CompiledStateGraph.

    Args:
        compiled: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if compiled:
        return {"compiled": True,
                "reason": "StateGraph compiles to a CompiledStateGraph"}
    return {"compiled": False,
            "reason": "graph not compiled; remains a StateGraph"}



def control_branch_decision(branched: bool) -> Dict[str, object]:
    """Decide the control_branch_decision decision.

Mirrors LangGraph's state schema: ``_control_branch`` computes the
control flow branch.

    Args:
        branched: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if branched:
        return {"branched": True,
                "reason": "_control_branch computes the control flow branch"}
    return {"branched": False,
            "reason": "no control branch; static flow"}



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
