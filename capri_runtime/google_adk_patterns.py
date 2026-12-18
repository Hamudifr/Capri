"""Google ADK patterns core (S771).

Deterministic, stdlib-only model of google/adk-python — the Agent
Development Kit: multi-agent systems, workflow execution, task
delegation and model-independent integrations. The adoptable
deterministic core is the **classification, idiom selection,
anti-pattern detection, review, and executable distillation**
machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(text)`` -> documented
  anti-patterns (agent_untyped, tool_unconfirmed, memory_unbounded,
  retry_unconfigured, workflow_uncompiled, eval_unaggregated);
* ``agent_kind(text)`` -> the agent type (llm / sequential / parallel /
  loop / custom / workflow);
* ``tool_kind(text)`` -> the tool kind (function / mcp / agent /
  long_running / confirmation);
* ``memory_service_decision(requirement)`` -> the memory-service
  decision (in_memory / sqlite / vertex_bank / vertex_rag);
* ``retry_policy_decision(max_attempts, backoff_factor)`` -> the
  workflow-node retry policy;
* ``workflow_node_kind(text)`` -> the workflow node kind (function /
  tool / llm / join / dynamic);
* ``eval_aggregation_decision(runs)`` -> the eval multi-run aggregation
  decision;
* ``GoogleADKReview`` / ``review_google_adk_code(text)`` -> a
  deterministic review; ``format_review(review)`` renders it.

Grounded in the preserved source (``skills/google_adk/``): base_agent.py,
llm_agent.py, sequential/parallel/loop agents, base_tool.py,
function_tool.py, tool_configs.py, base_memory_service.py,
in_memory_memory_service.py, memory_entry.py, _workflow.py,
_retry_config.py. Deterministic, offline, stdlib-only.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

__all__ = [
    "AREA_AGENTS", "AREA_TOOLS", "AREA_MEMORY", "AREA_EVAL",
    "AREA_WORKFLOW", "AREA_FLOWS",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "AGENT_KINDS", "TOOL_KINDS", "MEMORY_SERVICES",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "agent_kind", "tool_kind", "memory_service_decision",
    "retry_policy_decision", "workflow_node_kind", "eval_aggregation_decision",
    "transfer_decision", "subagent_decision", "streaming_mode_decision",
    "agent_composition_decision", "branch_isolation_decision",
    "tool_context_decision",
    "workflow_node_decision", "loop_iteration_decision",
    "memory_entry_decision", "subagent_transfer_decision",
    "agent_callback_decision", "parallel_agent_decision", "tool_config_decision",
    "GoogleADKReview", "review_google_adk_code", "format_review",
    "sequential_flow_decision",
    "loop_flow_decision",
    "model_cache_decision",
    "tool_declaration_decision",
    "retry_budget_decision",
    "agent_state_decision",
]

AREA_AGENTS = "agents"
AREA_TOOLS = "tools"
AREA_MEMORY = "memory"
AREA_EVAL = "eval"
AREA_WORKFLOW = "workflow"
AREA_FLOWS = "flows"

PATTERN_AREAS: Dict[str, str] = {
    AREA_AGENTS: 'Agents: LlmAgent, SequentialAgent, ParallelAgent, LoopAgent, CustomAgent and WorkflowAgent composition',
    AREA_TOOLS: 'Tools: FunctionTool, BaseTool/BaseToolset, MCP tools, agent tools, confirmation and long-running tools',
    AREA_MEMORY: 'Memory: session/artifact memory services (in-memory, SQLite, Vertex memory bank, Vertex RAG)',
    AREA_EVAL: 'Evaluation: eval cases, evaluators and multi-run aggregation for agent correctness',
    AREA_WORKFLOW: 'Workflow: graph-compiled workflows with function/tool/llm/join/dynamic nodes and retry config',
    AREA_FLOWS: 'Flows: event-driven flow control and streaming modes for agent runs',
}

IDIOMS: Dict[str, str] = {
    AREA_AGENTS: "Pick the agent type that matches the job: LlmAgent for a single model turn, Sequential/Parallel/Loop for structured composition, WorkflowAgent for a compiled graph.",
    AREA_TOOLS: "Declare tools as typed FunctionTools with explicit confirmation for destructive calls, and group them into toolsets.",
    AREA_MEMORY: "Choose a memory service to the durability requirement: in-memory for tests, SQLite for local persistence, Vertex for managed long-term memory.",
    AREA_EVAL: "Author eval cases and aggregate multi-run results so a change is judged against a frozen set, not a single anecdote.",
    AREA_WORKFLOW: "Compile a workflow graph from typed nodes and set a bounded retry policy on each node.",
    AREA_FLOWS: "Drive agent runs through flows with an explicit streaming mode so events are observable and resumable.",
}

_ANTI_DEFS: Dict[str, Dict[str, str]] = {
    "agent_untyped": {
        "description": "An agent with no declared type or model, so its execution behaviour is undefined",
        "affirm": r"agent with no declared type|untyped agent|agent with no model|agent with no type",
        "guard": r"agent with a declared type|llmagent|sequentialagent|parallelagent|loopagent|workflowagent",
    },
    "tool_unconfirmed": {
        "description": "A destructive tool call with no confirmation gate, so it runs without user consent",
        "affirm": r"destructive tool call with no confirmation|tool call without confirmation|unconfirmed destructive tool",
        "guard": r"tool confirmation|confirmation enabled|toolconfirmation",
    },
    "memory_unbounded": {
        "description": "A memory service chosen without regard to the durability requirement, losing or over-retaining state",
        "affirm": r"memory service chosen without regard|memory with no durability|unbounded memory without a service",
        "guard": r"memory service selected|in_memory service|sqlite memory|vertex memory",
    },
    "retry_unconfigured": {
        "description": "A workflow node with no retry policy, so a transient failure fails the whole workflow",
        "affirm": r"workflow node with no retry|node with no retry policy|retry not configured",
        "guard": r"retry policy configured|retryconfig|max_attempts",
    },
    "workflow_uncompiled": {
        "description": "A workflow expressed without compiling its graph, so node ordering and triggers are implicit",
        "affirm": r"workflow without compiling|uncompiled workflow|workflow with implicit node ordering",
        "guard": r"compiled workflow|workflow graph|workflowagent",
    },
    "eval_unaggregated": {
        "description": "An eval judged on a single run with no multi-run aggregation, so noise is mistaken for signal",
        "affirm": r"eval on a single run|eval with no aggregation|single-run eval with no aggregation",
        "guard": r"multi-run aggregation|aggregated eval|multi_run",
    },
}

ANTI_PATTERNS: Dict[str, str] = {k: v["description"] for k, v in _ANTI_DEFS.items()}

# Concern-keyword sets for classify_pattern_area, most-specific first.
_AREA_KEYWORDS: List[Tuple[str, Tuple[str, ...]]] = [
    (AREA_WORKFLOW, ("workflow", "workflow graph", "compiled workflow", "workflow node", "workflowagent", "workflow agent")),
    (AREA_FLOWS, ("flow", "flows", "streaming mode", "event-driven", "flow control")),
    (AREA_EVAL, ("eval", "evaluation", "eval case", "evaluator", "multi-run", "aggregation")),
    (AREA_MEMORY, ("memory", "memory service", "session", "artifact", "memory bank", "sqlite memory", "retrieval")),
    (AREA_TOOLS, ("tool", "tools", "functiontool", "toolset", "mcp tool", "tool confirmation", "long-running tool")),
    (AREA_AGENTS, ("agent", "agents", "llmagent", "sequentialagent", "parallelagent", "loopagent", "multi-agent", "task delegation")),
]

AGENT_KINDS = ("llm", "sequential", "parallel", "loop", "custom", "workflow")
TOOL_KINDS = ("function", "mcp", "agent", "long_running", "confirmation")
MEMORY_SERVICES = ("in_memory", "sqlite", "vertex_bank", "vertex_rag")


def _check_anti(defs: Dict[str, str], text: str) -> bool:
    """Return True if an anti-pattern fires: affirm matches and guard does not."""
    if not re.search(defs["affirm"], text, re.IGNORECASE):
        return False
    return not re.search(defs["guard"], text, re.IGNORECASE)


def classify_pattern_area(concern: str) -> str:
    """Classify a concern into a Google ADK pattern area.

    Matches the concern against the per-area keyword sets, most-specific
    first. Defaults to ``agents`` — the foundational area — when no
    keyword matches.
    """
    s = concern.strip().lower()
    for area, keywords in _AREA_KEYWORDS:
        if any(kw in s for kw in keywords):
            return area
    return AREA_AGENTS


def select_idiom(area: str) -> str:
    """Return the recommended technique for a pattern area."""
    return IDIOMS.get(area, IDIOMS[AREA_AGENTS])


def detect_anti_pattern(text: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, defs in _ANTI_DEFS.items():
        if _check_anti(defs, text):
            hits.append(name)
    return sorted(hits)


# --- executable distillations --------------------------------------------

def agent_kind(text: str) -> str:
    """Return the ADK agent type for an agent declaration.

    Mirrors ADK's agent model: ``LlmAgent`` (single model turn),
    ``SequentialAgent`` (ordered sub-agents), ``ParallelAgent``
    (concurrent sub-agents), ``LoopAgent`` (repeat until done),
    ``CustomAgent`` (hand-written behaviour), or ``WorkflowAgent``
    (a compiled graph).

    Args:
        text: the agent declaration text.

    Returns:
        One of the agent kinds, defaulting to ``llm``.
    """
    t = str(text).lower()
    if "sequential" in t:
        return "sequential"
    if "parallel" in t:
        return "parallel"
    if "loop" in t:
        return "loop"
    if "custom" in t:
        return "custom"
    if "workflow" in t:
        return "workflow"
    if "llm" in t or "model" in t:
        return "llm"
    return "llm"


def tool_kind(text: str) -> str:
    """Return the ADK tool kind for a tool declaration.

    Mirrors ADK's tool model: ``FunctionTool``, an MCP tool, an
    ``agent_tool`` (delegation to another agent), a long-running tool,
    or a confirmation-gated tool.

    Args:
        text: the tool declaration text.

    Returns:
        One of the tool kinds, defaulting to ``function``.
    """
    t = str(text).lower()
    if "confirmation" in t or "confirm" in t:
        return "confirmation"
    if "long_running" in t or "long-running" in t or "long running" in t:
        return "long_running"
    if "mcp" in t or "model context protocol" in t:
        return "mcp"
    if "agent_tool" in t or "agent tool" in t or "transfer_to_agent" in t:
        return "agent"
    return "function"


def memory_service_decision(requirement: str) -> Dict[str, object]:
    """Decide the ADK memory service for a durability requirement.

    Mirrors ADK's memory services: ``in_memory`` for tests/ephemeral,
    ``sqlite`` for local durable persistence, ``vertex_bank`` for
    managed long-term memory, and ``vertex_rag`` for retrieval-augmented
    long-term memory.

    Args:
        requirement: a description of the memory durability requirement.

    Returns:
        A dict: ``{"service", "reason"}``.
    """
    r = str(requirement or "").strip().lower()
    if not r or r in ("none", "ephemeral", "test", "temporary", "in-memory only"):
        return {"service": "in_memory", "reason": "ephemeral/test memory; in-memory service"}
    if "rag" in r or "retrieval" in r or "vector" in r:
        return {"service": "vertex_rag", "reason": "retrieval-augmented long-term memory"}
    if "vertex" in r or "managed" in r or "long-term" in r or "persistent" in r:
        return {"service": "vertex_bank", "reason": "managed long-term memory bank"}
    if "sqlite" in r or "local" in r or "durable" in r or "persist" in r:
        return {"service": "sqlite", "reason": "local durable persistence"}
    return {"service": "in_memory", "reason": "default ephemeral in-memory service"}


def retry_policy_decision(max_attempts: Optional[int] = None, backoff_factor: float = 2.0) -> Dict[str, object]:
    """Return the workflow-node retry policy decision.

    Mirrors ADK's ``RetryConfig``: a bounded ``max_attempts`` with an
    exponential ``backoff_factor``. A missing or non-positive
    ``max_attempts`` means no retry policy (fail fast).

    Args:
        max_attempts: the maximum retry attempts.
        backoff_factor: the exponential backoff multiplier.

    Returns:
        A dict: ``{"should_retry", "attempts", "backoff", "reason"}``.
    """
    if max_attempts is None or max_attempts <= 0:
        return {"should_retry": False, "attempts": 0, "backoff": backoff_factor,
                "reason": "no retry policy; a transient failure fails the workflow node"}
    if max_attempts > 10:
        return {"should_retry": False, "attempts": max_attempts, "backoff": backoff_factor,
                "reason": "retry budget unreasonably large; cap the attempts"}
    return {"should_retry": True, "attempts": max_attempts, "backoff": backoff_factor,
            "reason": f"bounded retry policy: {max_attempts} attempts, backoff x{backoff_factor}"}


def workflow_node_kind(text: str) -> str:
    """Return the ADK workflow node kind for a node declaration.

    Mirrors ADK's workflow graph: ``function_node``, ``tool_node``,
    ``llm_agent_wrapper``, ``join_node``, or a ``dynamic_node``
    scheduler.

    Args:
        text: the node declaration text.

    Returns:
        One of ``function``, ``tool``, ``llm``, ``join``, ``dynamic``.
    """
    t = str(text).lower()
    if "dynamic" in t or "scheduler" in t:
        return "dynamic"
    if "join" in t:
        return "join"
    if "tool" in t:
        return "tool"
    if "llm" in t or "agent" in t:
        return "llm"
    return "function"


def eval_aggregation_decision(runs: int) -> Dict[str, object]:
    """Decide the eval multi-run aggregation for a set of runs.

    Mirrors ADK's eval aggregation: a single run gives no aggregation
    signal (noise is mistaken for signal); multiple runs are aggregated
    (mean/majority) so a change is judged against a frozen set.

    Args:
        runs: the number of eval runs.

    Returns:
        A dict: ``{"aggregate", "reason"}``.
    """
    if runs <= 1:
        return {"aggregate": False, "reason": "single run; no aggregation signal, noise is mistaken for signal"}
    return {"aggregate": True, "reason": f"{runs} runs; aggregate (mean/majority) over the frozen eval set"}


def transfer_decision(transfers: int) -> Dict[str, object]:
    """Decide the agent-transfer (handoff) decision.

    Mirrors ADK's agent transfer: a parent agent hands control to a
    child agent via an explicit transfer, so the right specialist
    handles the task.

    Args:
        transfers: the number of agent transfers.

    Returns:
        A dict: ``{"transfers", "reason"}``.
    """
    if transfers <= 0:
        return {"transfers": 0, "reason": "no transfer; the parent agent handles the task directly"}
    return {"transfers": transfers,
            "reason": f"{transfers} agent transfer(s); hand control to the specialist agent"}


def subagent_decision(delegates: int) -> Dict[str, object]:
    """Decide the sub-agent delegation decision.

    Mirrors ADK's sub-agent delegation: a parent agent delegates work
    to sub-agents (sequential or parallel) to parallelize or specialize.

    Args:
        delegates: the number of sub-agents delegated to.

    Returns:
        A dict: ``{"delegates", "reason"}``.
    """
    if delegates <= 0:
        return {"delegates": 0, "reason": "no sub-agent delegation; the agent works alone"}
    return {"delegates": delegates,
            "reason": f"{delegates} sub-agent(s); delegate to parallelize or specialize the work"}


def streaming_mode_decision(mode: str) -> str:
    """Decide the flow streaming mode.

    Mirrors ADK's flow streaming modes: ``streaming`` (events streamed
    live), ``non_streaming`` (buffered), or ``auto``.

    Args:
        mode: the streaming mode description.

    Returns:
        One of ``streaming``, ``non_streaming``, ``auto``.
    """
    m = str(mode or "").strip().lower()
    if "non" in m or "buffer" in m:
        return {"streaming_mode": "non_streaming", "reason": "Decide the flow streaming mode."}
    if "auto" in m:
        return {"streaming_mode": "auto", "reason": "Decide the flow streaming mode."}
    return {"streaming_mode": "streaming", "reason": "Decide the flow streaming mode."}


def agent_composition_decision(kind: str) -> Dict[str, object]:
    """Decide the ADK agent-composition decision.

    Mirrors ADK's agent composition: a parent agent composes
    sub-agents either sequentially (run in order) or in parallel
    (run concurrently) to structure the workflow.

    Args:
        kind: the composition kind description.

    Returns:
        A dict: ``{"composition", "reason"}``.
    """
    k = str(kind or "").strip().lower()
    if "parallel" in k or "concurrent" in k or "fan" in k:
        return {"composition": "parallel",
                "reason": "sub-agents run concurrently; the workflow parallelizes the work"}
    if "sequential" in k or "chain" in k or "order" in k:
        return {"composition": "sequential",
                "reason": "sub-agents run in order; the workflow chains the steps"}
    return {"composition": "single",
            "reason": f"no composition {kind!r}; a single agent handles the task"}


def branch_isolation_decision(isolated: bool) -> Dict[str, object]:
    """Decide the ADK parallel-branch isolation decision.

    Mirrors ADK's parallel agent: every sub-agent runs in its own
    isolated branch context so parallel runs do not interfere.

    Args:
        isolated: whether each sub-agent gets an isolated branch.

    Returns:
        A dict: ``{"isolated", "reason"}``.
    """
    if isolated:
        return {"isolated": True,
                "reason": "each sub-agent runs in its own branch; parallel runs do not interfere"}
    return {"isolated": False,
            "reason": "sub-agents share one branch; parallel runs can interfere"}


def tool_context_decision(has_context: bool) -> Dict[str, object]:
    """Decide the ADK tool-context decision.

    Mirrors ADK's tools: a tool can receive a ToolContext carrying
    invocation state and shared state rather than only its arguments.

    Args:
        has_context: whether the tool receives a ToolContext.

    Returns:
        A dict: ``{"contexted", "reason"}``.
    """
    if has_context:
        return {"contexted": True,
                "reason": "tool receives a ToolContext; it can access invocation and shared state"}
    return {"contexted": False,
            "reason": "tool receives only its arguments; no invocation context is available"}


def workflow_node_decision(node: str) -> Dict[str, object]:
    """Decide the ADK workflow-node decision.

    Mirrors ADK's Workflow: the workflow is a graph of nodes
    (BaseNode) orchestrated by a run loop, with START and transitions.

    Args:
        node: the workflow node description.

    Returns:
        A dict: ``{"node", "reason"}``.
    """
    n = str(node or "").strip().lower()
    if not n:
        return {"node": "unspecified",
                "reason": "no workflow node specified; the graph has no orchestration unit"}
    return {"node": n,
            "reason": f"workflow node {n!r} is a graph orchestration unit in the run loop"}


def loop_iteration_decision(iterations: int) -> Dict[str, object]:
    """Decide the ADK loop-iteration decision.

    Mirrors ADK's LoopAgent: the agent loops until a condition or a
    maximum iteration count is reached.

    Args:
        iterations: the configured maximum iterations.

    Returns:
        A dict: ``{"bounded", "iterations", "reason"}``.
    """
    if iterations <= 0:
        return {"bounded": False, "iterations": iterations,
                "reason": "no iteration bound; the loop could run unbounded"}
    return {"bounded": True, "iterations": iterations,
            "reason": f"loop bounded to {iterations} iteration(s); the run terminates"}


def memory_entry_decision(has_entry: bool) -> Dict[str, object]:
    """Decide the ADK memory-entry decision.

    Mirrors ADK's MemoryEntry: a memory entry carries content, a role,
    and a timestamp, forming the memory the agent reasons over.

    Args:
        has_entry: whether a memory entry is present.

    Returns:
        A dict: ``{"entry", "reason"}``.
    """
    if has_entry:
        return {"entry": True,
                "reason": "memory entry present; it carries content, role and timestamp"}
    return {"entry": False,
            "reason": "no memory entry; the agent has no memory to reason over"}


def subagent_transfer_decision(transferred: bool) -> Dict[str, object]:
    """Decide the Google ADK subagent-transfer decision.

    Mirrors Google ADK: an agent can transfer control to a sub-agent
    or hand off a task, moving the conversation to another agent.

    Args:
        transferred: whether the agent transfers control to a sub-agent.

    Returns:
        A dict: ``{"transferred", "reason"}``.
    """
    if transferred:
        return {"transferred": True,
                "reason": "agent transfers control to a sub-agent; the task is handed off"}
    return {"transferred": False,
            "reason": "agent does not transfer; it completes the task itself"}


def agent_callback_decision(has_callback: bool) -> Dict[str, object]:
    """Decide the Google ADK agent-callback decision.

    Mirrors Google ADK's BaseAgent: an agent can register a
    before-agent callback that runs before the agent starts processing.

    Args:
        has_callback: whether a before-agent callback is registered.

    Returns:
        A dict: ``{"callback", "reason"}``.
    """
    if has_callback:
        return {"callback": True,
                "reason": "before-agent callback registered; it runs before processing"}
    return {"callback": False,
            "reason": "no before-agent callback; the agent processes without a pre-hook"}


def parallel_agent_decision(parallel: bool) -> Dict[str, object]:
    """Decide the Google ADK parallel-agent decision.

    Mirrors Google ADK's ParallelAgent: an agent can run its
    sub-agents in parallel and aggregate their responses.

    Args:
        parallel: whether the agent runs sub-agents in parallel.

    Returns:
        A dict: ``{"parallel", "reason"}``.
    """
    if parallel:
        return {"parallel": True,
                "reason": "agent runs sub-agents in parallel; responses are aggregated"}
    return {"parallel": False,
            "reason": "agent runs sub-agents sequentially; responses are combined in order"}


def tool_config_decision(configured: bool) -> Dict[str, object]:
    """Decide the Google ADK tool-config decision.

    Mirrors Google ADK's tool_configs: a tool carries a ToolConfig that
    declares its args and free key-value pairs for the call.

    Args:
        configured: whether the tool declares a ToolConfig.

    Returns:
        A dict: ``{"config", "reason"}``.
    """
    if configured:
        return {"config": True,
                "reason": "tool declares a ToolConfig; its args and key-value pairs are declared"}
    return {"config": False,
            "reason": "tool declares no ToolConfig; the call uses default argument handling"}


def sequential_flow_decision(sequential: bool) -> Dict[str, object]:
    """Decide the sequential_flow_decision decision.

Mirrors Google ADK's SequentialAgent: sub-agents run in a fixed linear
order.

    Args:
        sequential: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if sequential:
        return {"sequential": True,
                "reason": "SequentialAgent runs its sub-agents in a fixed linear order"}
    return {"sequential": False,
            "reason": "not a sequential flow; sub-agent ordering is not fixed linear"}



def loop_flow_decision(looping: bool) -> Dict[str, object]:
    """Decide the loop_flow_decision decision.

Mirrors Google ADK's LoopAgent: sub-agents are re-run until a
termination condition is met.

    Args:
        looping: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if looping:
        return {"looping": True,
                "reason": "LoopAgent re-runs its sub-agents until a termination condition"}
    return {"looping": False,
            "reason": "not a loop flow; sub-agents run a fixed number of times"}



def model_cache_decision(cached: bool) -> Dict[str, object]:
    """Decide the model_cache_decision decision.

Mirrors Google ADK's LlmAgent: constructed model clients are cached in
``_ModelCache`` to avoid rebuilding them.

    Args:
        cached: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if cached:
        return {"cached": True,
                "reason": "LlmAgent caches constructed model clients in _ModelCache"}
    return {"cached": False,
            "reason": "model clients are not cached; each call rebuilds them"}


def tool_declaration_decision(declared: bool) -> Dict[str, object]:
    """Decide the tool_declaration_decision decision.

Mirrors Google ADK's tools: a BaseTool (or FunctionTool) declares its
schema for the model.

    Args:
        declared: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if declared:
        return {"declared": True,
                "reason": "BaseTool/FunctionTool declares its schema for the model"}
    return {"declared": False,
            "reason": "tool schema not declared; model sees no tool signature"}



def retry_budget_decision(bounded: bool) -> Dict[str, object]:
    """Decide the retry_budget_decision decision.

Mirrors Google ADK's RetryConfig: a retry budget bounds retries on
transient failures.

    Args:
        bounded: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if bounded:
        return {"bounded": True,
                "reason": "RetryConfig bounds retries on transient failures"}
    return {"bounded": False,
            "reason": "retries unbounded; no RetryConfig budget set"}



def agent_state_decision(typed: bool) -> Dict[str, object]:
    """Decide the agent_state_decision decision.

Mirrors Google ADK's BaseAgent: each agent carries a typed
``BaseAgentState``.

    Args:
        typed: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if typed:
        return {"typed": True,
                "reason": "agent carries a typed BaseAgentState"}
    return {"typed": False,
            "reason": "agent state is untyped; no BaseAgentState"}


# --- review -------------------------------------------------------------

@dataclass(frozen=True)
class GoogleADKReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_google_adk_code(text: str) -> GoogleADKReview:
    """Review a Google ADK concern or snippet deterministically."""
    area = classify_pattern_area(text)
    anti = tuple(detect_anti_pattern(text))
    return GoogleADKReview(area=area, anti_patterns=anti, idiom=select_idiom(area))


def format_review(review: GoogleADKReview) -> str:
    """Render a GoogleADKReview as a short deterministic report."""
    lines = [f"Google ADK review — area: {review.area}"]
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
