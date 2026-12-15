"""LangChain LLM application patterns core (S814).

Deterministic, stdlib-only model of the `LangChain` LLM application
framework. LangChain composes applications from **chains** (ordered
steps), **agents** (LLM-routed tool use), **tools** (capability
bindings), **memory** (conversation/short/long-term), **retrievers**
(document retrieval), **prompts** (templates), **output parsers**,
**vectorstores**/**embeddings**, and **document loaders/transformers**,
wired together with runnables.

The adoptable deterministic core is the **classification, idiom selection,
anti-pattern detection, and review machinery**:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> the LangChain
  area a concern or component belongs to;
* ``IDIOMS`` / ``select_idiom(area)`` -> the recommended technique for an
  area;
* ``ANTI_PATTERNS`` / ``_ANTI_DEFS`` / ``detect_anti_pattern(text)`` ->
  detect documented LangChain anti-patterns;
* ``LangChainReview`` / ``format_review(review)`` -> render a deterministic
  review.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

__all__ = [
    "AREA_AGENTS",
    "AREA_CHAINS",
    "AREA_TOOLS",
    "AREA_MEMORY",
    "AREA_RETRIEVERS",
    "AREA_PROMPTS",
    "AREA_VECTORSTORES",
    "PATTERN_AREAS",
    "IDIOMS",
    "ANTI_PATTERNS",
    "classify_pattern_area",
    "select_idiom",
    "select_agent_strategy",
    "select_retriever_strategy",
    "select_memory_kind",
    "classify_document_transform",
    "detect_anti_pattern",
    "langchain_agents_decision",
    "langchain_chains_decision",
    "langchain_tools_decision",
    "langchain_memory_decision",
    "langchain_retrievers_decision",
    "langchain_prompts_decision",
    "langchain_vectorstores_decision",
    "langchain_anti_ungrounded_chain_decision",
    "langchain_anti_tool_without_schema_decision",
    "langchain_anti_memory_leak_decision",
    "langchain_anti_retriever_without_rerank_decision",
    "langchain_anti_prompt_injection_decision",
    "LangChainReview",
    "format_review",
    "LangChainPlan",
    "plan_chain",
    "format_plan",
]

AREA_AGENTS = "agents"
AREA_CHAINS = "chains"
AREA_TOOLS = "tools"
AREA_MEMORY = "memory"
AREA_RETRIEVERS = "retrievers"
AREA_PROMPTS = "prompts"
AREA_VECTORSTORES = "vectorstores"

PATTERN_AREAS: Dict[str, str] = {
    AREA_AGENTS: "Route an LLM over a tool set with an agent strategy (zero-shot, conversational, plan-and-execute)",
    AREA_CHAINS: "Compose an ordered sequence of steps (LLM chain, sequential, map-reduce)",
    AREA_TOOLS: "Bind a validated capability to the model with a clear schema and description",
    AREA_MEMORY: "Store conversation, short-term, or long-term memory for grounding",
    AREA_RETRIEVERS: "Retrieve documents by similarity, with optional reranking",
    AREA_PROMPTS: "Author and format prompt templates with structured variables",
    AREA_VECTORSTORES: "Index and query embeddings in a vector store",
}

IDIOMS: Dict[str, str] = {
    AREA_AGENTS: "Use a conversational agent for multi-turn tool use and a plan-and-execute agent for complex goals",
    AREA_CHAINS: "Compose small atomic chains; use map-reduce for fan-out and sequential for linear flows",
    AREA_TOOLS: "Give every tool a precise description and an arg schema so the model routes correctly",
    AREA_MEMORY: "Use conversation memory for the current thread and long-term memory for cross-run facts",
    AREA_RETRIEVERS: "Retrieve with a similarity search and add a reranker for precision",
    AREA_PROMPTS: "Parameterize prompts with typed variables and validate before rendering",
    AREA_VECTORSTORES: "Chunk documents, embed them, and query by similarity with a relevance threshold",
}

_CLASSIFY_SIGNALS = {
    AREA_AGENTS: ("agent", "route", "tool use", "plan-and-execute", "conversational agent", "zero-shot"),
    AREA_CHAINS: ("chain", "sequential", "map-reduce", "fan-out", "step", "composition"),
    AREA_TOOLS: ("tool", "capability", "schema", "bind", "function calling"),
    AREA_MEMORY: ("memory", "conversation", "short-term", "long-term", "recall", "context window"),
    AREA_RETRIEVERS: ("retriever", "retrieval", "similarity search", "rerank", "document search"),
    AREA_PROMPTS: ("prompt", "template", "variable", "format", "render"),
    AREA_VECTORSTORES: ("vectorstore", "embedding", "vector", "index", "chunk"),
}

# Anti-pattern -> problem.
ANTI_PATTERNS: Dict[str, str] = {
    "ungrounded_chain": "a chain produces output not grounded in any input or tool",
    "tool_without_schema": "a tool bound without an argument schema or description",
    "memory_leak": "memory grows unbounded and exceeds the context window",
    "retriever_without_rerank": "retrieval returns raw similarity results with no rerank or threshold",
    "prompt_injection": "untrusted input is interpolated into a prompt without sanitization",
}


def classify_pattern_area(concern: str) -> str:
    """Classify a LangChain concern into a LangChain pattern area."""
    c = concern.strip().lower()
    for area in (AREA_AGENTS, AREA_CHAINS, AREA_TOOLS, AREA_MEMORY,
                 AREA_RETRIEVERS, AREA_PROMPTS, AREA_VECTORSTORES):
        if any(sig in c for sig in _CLASSIFY_SIGNALS[area]):
            return area
    return AREA_CHAINS


def select_idiom(area: str) -> str:
    """Return the recommended technique for a LangChain area."""
    return IDIOMS.get(area, IDIOMS[AREA_CHAINS])


def select_agent_strategy(goal: str) -> str:
    """Select an agent strategy (conversational/plan_execute/zero_shot)."""
    g = goal.strip().lower()
    if "plan" in g or "execute" in g or "complex" in g or "multi-step" in g:
        return "plan_execute"
    if "conversation" in g or "multi-turn" in g or "chat" in g:
        return "conversational"
    return "zero_shot"


def select_retriever_strategy(need: str) -> str:
    """Select a retriever strategy (similarity/mmr/contextual_compression)."""
    n = need.strip().lower()
    if "precision" in n or "rerank" in n or "relevant" in n:
        return "contextual_compression"
    if "diversity" in n or "variety" in n or "mmr" in n:
        return "mmr"
    return "similarity"


def select_memory_kind(use: str) -> str:
    """Select the memory kind (conversation/short_term/long_term)."""
    u = use.strip().lower()
    if "long-term" in u or "cross-run" in u or "persistent" in u:
        return "long_term"
    if "short-term" in u or "scratch" in u or "session" in u:
        return "short_term"
    return "conversation"


def classify_document_transform(op: str) -> str:
    """Classify a document transformation (split/transform/filter)."""
    o = op.strip().lower()
    if "split" in o or "chunk" in o:
        return "split"
    if "filter" in o or "dedupe" in o or "clean" in o:
        return "filter"
    return "transform"


_ANTI_DEFS: Dict[str, Dict[str, Tuple[str, ...]]] = {
    "ungrounded_chain": {
        "affirm": ("chain with no input", "output not grounded", "ungrounded chain", "chain produces output without input"),
        "guard": ("grounded in input", "chain takes input", "output derived from context", "chain wired to input"),
    },
    "tool_without_schema": {
        "affirm": ("tool without a schema", "tool without description", "unbound tool", "tool missing arg schema"),
        "guard": ("tool has a schema", "tool description set", "tool bound with schema", "arg schema defined"),
    },
    "memory_leak": {
        "affirm": ("memory grows unbounded", "context window exceeded", "unbounded memory", "memory without a cap"),
        "guard": ("memory bounded", "context window managed", "memory capped", "memory trimmed"),
    },
    "retriever_without_rerank": {
        "affirm": ("retriever without rerank", "raw similarity results", "no rerank", "no relevance threshold"),
        "guard": ("retriever reranked", "relevance threshold set", "rerank applied", "threshold enforced"),
    },
    "prompt_injection": {
        "affirm": ("untrusted input in prompt", "prompt injection", "unsanitized input", "raw user input interpolated"),
        "guard": ("input sanitized", "input validated", "prompt escaped", "trusted input only"),
    },
}


def detect_anti_pattern(text: str) -> List[str]:
    """Return the anti-patterns affirmed by text (empty when none or guarded)."""
    t = text.lower()
    found: List[str] = []
    for name, defs in _ANTI_DEFS.items():
        fires = defs["affirm"]
        guards = defs["guard"]
        if any((f.lower() in t for f in fires)) and (not any((g.lower() in t for g in guards))):
            found.append(name)
    return found


def langchain_agents_decision(ok: bool) -> dict:
    """Decide the agents decision.

    Grounded in the LangChain idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"agents": bool, "reason": str}``.
    """
    if ok:
        return {"agents": True, "reason": "Use a conversational agent for multi-turn tool use and a plan-and-execute agent for complex goals"}
    return {"agents": False, "reason": "the agents idiom is not satisfied"}


def langchain_chains_decision(ok: bool) -> dict:
    """Decide the chains decision.

    Grounded in the LangChain idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"chains": bool, "reason": str}``.
    """
    if ok:
        return {"chains": True, "reason": "Compose small atomic chains; use map-reduce for fan-out and sequential for linear flows"}
    return {"chains": False, "reason": "the chains idiom is not satisfied"}


def langchain_tools_decision(ok: bool) -> dict:
    """Decide the tools decision.

    Grounded in the LangChain idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"tools": bool, "reason": str}``.
    """
    if ok:
        return {"tools": True, "reason": "Give every tool a precise description and an arg schema so the model routes correctly"}
    return {"tools": False, "reason": "the tools idiom is not satisfied"}


def langchain_memory_decision(ok: bool) -> dict:
    """Decide the memory decision.

    Grounded in the LangChain idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"memory": bool, "reason": str}``.
    """
    if ok:
        return {"memory": True, "reason": "Use conversation memory for the current thread and long-term memory for cross-run facts"}
    return {"memory": False, "reason": "the memory idiom is not satisfied"}


def langchain_retrievers_decision(ok: bool) -> dict:
    """Decide the retrievers decision.

    Grounded in the LangChain idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"retrievers": bool, "reason": str}``.
    """
    if ok:
        return {"retrievers": True, "reason": "Retrieve with a similarity search and add a reranker for precision"}
    return {"retrievers": False, "reason": "the retrievers idiom is not satisfied"}


def langchain_prompts_decision(ok: bool) -> dict:
    """Decide the prompts decision.

    Grounded in the LangChain idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"prompts": bool, "reason": str}``.
    """
    if ok:
        return {"prompts": True, "reason": "Parameterize prompts with typed variables and validate before rendering"}
    return {"prompts": False, "reason": "the prompts idiom is not satisfied"}


def langchain_vectorstores_decision(ok: bool) -> dict:
    """Decide the vectorstores decision.

    Grounded in the LangChain idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"vectorstores": bool, "reason": str}``.
    """
    if ok:
        return {"vectorstores": True, "reason": "Chunk documents, embed them, and query by similarity with a relevance threshold"}
    return {"vectorstores": False, "reason": "the vectorstores idiom is not satisfied"}


def langchain_anti_ungrounded_chain_decision(clean: bool) -> dict:
    """Decide the langchain anti-ungrounded_chain decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: a chain produces output not grounded in any input or tool"}
    return {"clean": False, "reason": "anti-pattern present: a chain produces output not grounded in any input or tool"}


def langchain_anti_tool_without_schema_decision(clean: bool) -> dict:
    """Decide the langchain anti-tool_without_schema decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: a tool bound without an argument schema or description"}
    return {"clean": False, "reason": "anti-pattern present: a tool bound without an argument schema or description"}


def langchain_anti_memory_leak_decision(clean: bool) -> dict:
    """Decide the langchain anti-memory_leak decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: memory grows unbounded and exceeds the context window"}
    return {"clean": False, "reason": "anti-pattern present: memory grows unbounded and exceeds the context window"}


def langchain_anti_retriever_without_rerank_decision(clean: bool) -> dict:
    """Decide the langchain anti-retriever_without_rerank decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: retrieval returns raw similarity results with no rerank or threshold"}
    return {"clean": False, "reason": "anti-pattern present: retrieval returns raw similarity results with no rerank or threshold"}


def langchain_anti_prompt_injection_decision(clean: bool) -> dict:
    """Decide the langchain anti-prompt_injection decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: untrusted input is interpolated into a prompt without sanitization"}
    return {"clean": False, "reason": "anti-pattern present: untrusted input is interpolated into a prompt without sanitization"}


@dataclass(frozen=True)
class LangChainReview:
    """A deterministic LangChain application review."""

    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def format_review(review: LangChainReview) -> str:
    """Render the LangChain application review report."""
    lines = ["# LangChain Pattern Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    if review.anti_patterns:
        lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}")
    else:
        lines.append("- anti-patterns: none")
    return "\n".join(lines) + "\n"


@dataclass(frozen=True)
class LangChainPlan:
    """A deterministic LangChain composition plan."""

    concern: str
    area: str
    agent_strategy: str
    retriever_strategy: str
    memory_kind: str
    document_transform: str
    idiom: str
    anti_pattern: Optional[str]


def plan_chain(
    concern: str,
    goal: str = "",
    need: str = "",
    use: str = "",
    doc_op: str = "",
) -> LangChainPlan:
    """Compose a deterministic LangChain composition plan from the inputs."""
    area = classify_pattern_area(concern)
    goal_text = goal or concern
    need_text = need or concern
    use_text = use or concern
    doc_text = doc_op or concern
    hits = detect_anti_pattern(concern + " " + goal + " " + need)
    return LangChainPlan(
        concern=concern,
        area=area,
        agent_strategy=select_agent_strategy(goal_text),
        retriever_strategy=select_retriever_strategy(need_text),
        memory_kind=select_memory_kind(use_text),
        document_transform=classify_document_transform(doc_text),
        idiom=select_idiom(area),
        anti_pattern=hits[0] if hits else None,
    )


def format_plan(plan: LangChainPlan) -> str:
    """Render the LangChain composition plan."""
    lines = ["# LangChain Composition Plan", ""]
    lines.append(f"- concern: {plan.concern}")
    lines.append(f"- area: {plan.area}")
    lines.append(f"- agent strategy: {plan.agent_strategy}")
    lines.append(f"- retriever strategy: {plan.retriever_strategy}")
    lines.append(f"- memory kind: {plan.memory_kind}")
    lines.append(f"- document transform: {plan.document_transform}")
    lines.append(f"- idiom: {plan.idiom}")
    if plan.anti_pattern:
        lines.append(f"- WARNING anti-pattern: {plan.anti_pattern}")
    return "\n".join(lines) + "\n"
