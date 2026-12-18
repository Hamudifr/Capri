"""Microsoft Semantic Kernel patterns core (S813).

Deterministic, stdlib-only model of Microsoft's `Semantic Kernel` SDK for
building and orchestrating AI agents and multi-agent systems. The kernel
composes **plugins** (native code, prompt templates, OpenAPI, or MCP),
**planners** (step-by-step task planning), **memory** (semantic/vector
stores), **processes** (auto/function-calling/handoff workflows), and
**agents** that collaborate in multi-agent systems, with model-agnostic
connectors and reliability filters.

The adoptable deterministic core is the **classification, idiom selection,
anti-pattern detection, and review machinery**:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> the SK area a
  concern or component belongs to;
* ``IDIOMS`` / ``select_idiom(area)`` -> the recommended technique for an
  area;
* ``ANTI_PATTERNS`` / ``_ANTI_DEFS`` / ``detect_anti_pattern(text)`` ->
  detect documented SK anti-patterns;
* ``SemanticKernelReview`` / ``format_review(review)`` -> render a
  deterministic review.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

__all__ = [
    "AREA_PLUGINS",
    "AREA_PLANNERS",
    "AREA_MEMORY",
    "AREA_PROCESSES",
    "AREA_AGENTS",
    "AREA_CONNECTORS",
    "AREA_RELIABILITY",
    "PATTERN_AREAS",
    "IDIOMS",
    "ANTI_PATTERNS",
    "classify_pattern_area",
    "select_idiom",
    "select_plugin_kind",
    "select_process_type",
    "select_planner_strategy",
    "classify_connector_family",
    "detect_anti_pattern",
    "semantic_kernel_plugins_decision",
    "semantic_kernel_planners_decision",
    "semantic_kernel_memory_decision",
    "semantic_kernel_processes_decision",
    "semantic_kernel_agents_decision",
    "semantic_kernel_connectors_decision",
    "semantic_kernel_reliability_decision",
    "semantic_kernel_anti_prompt_leak_decision",
    "semantic_kernel_anti_plugin_sprawl_decision",
    "semantic_kernel_anti_unbounded_plan_decision",
    "semantic_kernel_anti_orphan_memory_decision",
    "semantic_kernel_anti_brittle_handoff_decision",
    "SemanticKernelReview",
    "format_review",
    "SemanticKernelPlan",
    "plan_kernel",
    "format_plan",
]

AREA_PLUGINS = "plugins"
AREA_PLANNERS = "planners"
AREA_MEMORY = "memory"
AREA_PROCESSES = "processes"
AREA_AGENTS = "agents"
AREA_CONNECTORS = "connectors"
AREA_RELIABILITY = "reliability"

PATTERN_AREAS: Dict[str, str] = {
    AREA_PLUGINS: "Compose capabilities from native code, prompt templates, OpenAPI, or MCP plugins",
    AREA_PLANNERS: "Plan a multi-step task into an ordered sequence of function calls",
    AREA_MEMORY: "Store and retrieve semantic/vector memory for grounding",
    AREA_PROCESSES: "Select the orchestration process (auto, function-calling, handoff)",
    AREA_AGENTS: "Define and collaborate agents in a multi-agent system",
    AREA_CONNECTORS: "Connect model and service endpoints via model-agnostic connectors",
    AREA_RELIABILITY: "Apply filters and retry/reliability safeguards around calls",
}

IDIOMS: Dict[str, str] = {
    AREA_PLUGINS: "Prefer prompt-template plugins for text, native plugins for logic, MCP for external tools",
    AREA_PLANNERS: "Use a function-calling planner for structured tasks and a step-planner for decomposed goals",
    AREA_MEMORY: "Store embeddings in a vector store and retrieve by similarity with a memory filter",
    AREA_PROCESSES: "Use auto process for single-agent loops and handoff for multi-agent routing",
    AREA_AGENTS: "Give each agent a role, goal, and tool set; route between them via handoffs",
    AREA_CONNECTORS: "Abstract the model behind a connector so the kernel stays model-agnostic",
    AREA_RELIABILITY: "Wrap calls in retry filters and validate function arguments before execution",
}

_CLASSIFY_SIGNALS = {
    AREA_PLUGINS: ("plugin", "native function", "prompt template", "openapi", "mcp", "tool"),
    AREA_PLANNERS: ("planner", "plan", "step", "function calling", "decompose", "task sequence"),
    AREA_MEMORY: ("memory", "embedding", "vector store", "semantic", "retrieve", "recall"),
    AREA_PROCESSES: ("process", "orchestration", "auto", "handoff", "function-calling", "workflow"),
    AREA_AGENTS: ("agent", "multi-agent", "collaborat", "role", "handoff agent", "specialist"),
    AREA_CONNECTORS: ("connector", "model", "endpoint", "openai", "azure", "provider"),
    AREA_RELIABILITY: ("filter", "retry", "reliability", "safeguard", "validate", "robust"),
}

# Anti-pattern -> problem.
ANTI_PATTERNS: Dict[str, str] = {
    "prompt_leak": "system prompt or instructions leak into the output",
    "plugin_sprawl": "plugins added without a clear owner or boundary",
    "unbounded_plan": "planner generates an unbounded or circular step sequence",
    "orphan_memory": "memory stored but never retrieved or referenced",
    "brittle_handoff": "agent handoff that loses context or loops without a guard",
}


def classify_pattern_area(concern: str) -> str:
    """Classify a Semantic Kernel concern into a kernel pattern area."""
    c = concern.strip().lower()
    for area in (AREA_PLUGINS, AREA_PLANNERS, AREA_MEMORY, AREA_PROCESSES,
                 AREA_AGENTS, AREA_CONNECTORS, AREA_RELIABILITY):
        if any(sig in c for sig in _CLASSIFY_SIGNALS[area]):
            return area
    return AREA_PLUGINS


def select_idiom(area: str) -> str:
    """Return the recommended technique for a Semantic Kernel area."""
    return IDIOMS.get(area, IDIOMS[AREA_PLUGINS])


def select_plugin_kind(plugin: str) -> str:
    """Select the plugin kind (prompt/native/openapi/mcp) from the description."""
    p = plugin.strip().lower()
    if "mcp" in p or "model context" in p:
        return "mcp"
    if "openapi" in p or "rest" in p or "api spec" in p:
        return "openapi"
    if "prompt" in p or "template" in p or "semantic" in p:
        return "prompt"
    return "native"


def select_process_type(workflow: str) -> str:
    """Select the orchestration process type (auto/function_calling/handoff)."""
    w = workflow.strip().lower()
    if "handoff" in w or "multi-agent" in w or "route" in w:
        return "handoff"
    if "function" in w or "calling" in w:
        return "function_calling"
    return "auto"


def select_planner_strategy(goal: str) -> str:
    """Select a planner strategy (function_calling/step_planner) from the goal."""
    g = goal.strip().lower()
    if "decompose" in g or "step" in g or "sequence" in g or "multi-step" in g:
        return "step_planner"
    return "function_calling"


def classify_connector_family(connector: str) -> str:
    """Classify a connector into its family (openai/azure/ollama/onnx)."""
    c = connector.strip().lower()
    if "azure" in c:
        return "azure"
    if "ollama" in c or "local" in c or "lmstudio" in c:
        return "local"
    if "onnx" in c:
        return "onnx"
    return "openai"


_ANTI_DEFS: Dict[str, Dict[str, Tuple[str, ...]]] = {
    "prompt_leak": {
        "affirm": ("system prompt leaked", "instructions leak into output", "prompt exposed in response", "hidden prompt revealed"),
        "guard": ("prompt contained", "instructions stripped", "prompt not exposed", "sanitized output"),
    },
    "plugin_sprawl": {
        "affirm": ("plugins added without boundary", "unowned plugin", "plugin sprawl", "plugins without a clear owner"),
        "guard": ("plugin boundary defined", "plugin owner assigned", "plugins scoped"),
    },
    "unbounded_plan": {
        "affirm": ("unbounded plan", "circular step sequence", "plan loops without guard", "planner never terminates"),
        "guard": ("bounded plan", "max steps enforced", "plan terminates", "plan guard set"),
    },
    "orphan_memory": {
        "affirm": ("memory stored but never retrieved", "orphan memory", "embedding never used", "memory not referenced"),
        "guard": ("memory retrieved", "embedding used", "memory referenced", "memory grounded"),
    },
    "brittle_handoff": {
        "affirm": ("handoff loses context", "agent handoff loops", "handoff without guard", "handoff drops state"),
        "guard": ("handoff context preserved", "handoff guarded", "handoff state carried"),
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


def semantic_kernel_plugins_decision(ok: bool) -> dict:
    """Decide the plugins decision.

    Grounded in the Semantic Kernel idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"plugins": bool, "reason": str}``.
    """
    if ok:
        return {"plugins": True, "reason": "Prefer prompt-template plugins for text, native plugins for logic, MCP for external tools"}
    return {"plugins": False, "reason": "the plugins idiom is not satisfied"}


def semantic_kernel_planners_decision(ok: bool) -> dict:
    """Decide the planners decision.

    Grounded in the Semantic Kernel idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"planners": bool, "reason": str}``.
    """
    if ok:
        return {"planners": True, "reason": "Use a function-calling planner for structured tasks and a step-planner for decomposed goals"}
    return {"planners": False, "reason": "the planners idiom is not satisfied"}


def semantic_kernel_memory_decision(ok: bool) -> dict:
    """Decide the memory decision.

    Grounded in the Semantic Kernel idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"memory": bool, "reason": str}``.
    """
    if ok:
        return {"memory": True, "reason": "Store embeddings in a vector store and retrieve by similarity with a memory filter"}
    return {"memory": False, "reason": "the memory idiom is not satisfied"}


def semantic_kernel_processes_decision(ok: bool) -> dict:
    """Decide the processes decision.

    Grounded in the Semantic Kernel idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"processes": bool, "reason": str}``.
    """
    if ok:
        return {"processes": True, "reason": "Use auto process for single-agent loops and handoff for multi-agent routing"}
    return {"processes": False, "reason": "the processes idiom is not satisfied"}


def semantic_kernel_agents_decision(ok: bool) -> dict:
    """Decide the agents decision.

    Grounded in the Semantic Kernel idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"agents": bool, "reason": str}``.
    """
    if ok:
        return {"agents": True, "reason": "Give each agent a role, goal, and tool set; route between them via handoffs"}
    return {"agents": False, "reason": "the agents idiom is not satisfied"}


def semantic_kernel_connectors_decision(ok: bool) -> dict:
    """Decide the connectors decision.

    Grounded in the Semantic Kernel idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"connectors": bool, "reason": str}``.
    """
    if ok:
        return {"connectors": True, "reason": "Abstract the model behind a connector so the kernel stays model-agnostic"}
    return {"connectors": False, "reason": "the connectors idiom is not satisfied"}


def semantic_kernel_reliability_decision(ok: bool) -> dict:
    """Decide the reliability decision.

    Grounded in the Semantic Kernel idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"reliability": bool, "reason": str}``.
    """
    if ok:
        return {"reliability": True, "reason": "Wrap calls in retry filters and validate function arguments before execution"}
    return {"reliability": False, "reason": "the reliability idiom is not satisfied"}


def semantic_kernel_anti_prompt_leak_decision(clean: bool) -> dict:
    """Decide the semantic_kernel anti-prompt_leak decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: system prompt or instructions leak into the output"}
    return {"clean": False, "reason": "anti-pattern present: system prompt or instructions leak into the output"}


def semantic_kernel_anti_plugin_sprawl_decision(clean: bool) -> dict:
    """Decide the semantic_kernel anti-plugin_sprawl decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: plugins added without a clear owner or boundary"}
    return {"clean": False, "reason": "anti-pattern present: plugins added without a clear owner or boundary"}


def semantic_kernel_anti_unbounded_plan_decision(clean: bool) -> dict:
    """Decide the semantic_kernel anti-unbounded_plan decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: planner generates an unbounded or circular step sequence"}
    return {"clean": False, "reason": "anti-pattern present: planner generates an unbounded or circular step sequence"}


def semantic_kernel_anti_orphan_memory_decision(clean: bool) -> dict:
    """Decide the semantic_kernel anti-orphan_memory decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: memory stored but never retrieved or referenced"}
    return {"clean": False, "reason": "anti-pattern present: memory stored but never retrieved or referenced"}


def semantic_kernel_anti_brittle_handoff_decision(clean: bool) -> dict:
    """Decide the semantic_kernel anti-brittle_handoff decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: agent handoff that loses context or loops without a guard"}
    return {"clean": False, "reason": "anti-pattern present: agent handoff that loses context or loops without a guard"}


@dataclass(frozen=True)
class SemanticKernelReview:
    """A deterministic Semantic Kernel architecture review."""

    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def format_review(review: SemanticKernelReview) -> str:
    """Render the Semantic Kernel architecture review report."""
    lines = ["# Semantic Kernel Pattern Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    if review.anti_patterns:
        lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}")
    else:
        lines.append("- anti-patterns: none")
    return "\n".join(lines) + "\n"


@dataclass(frozen=True)
class SemanticKernelPlan:
    """A deterministic Semantic Kernel composition plan."""

    concern: str
    area: str
    plugin_kind: str
    process_type: str
    planner_strategy: str
    connector_family: str
    idiom: str
    anti_pattern: Optional[str]


def plan_kernel(
    concern: str,
    plugin: str = "",
    workflow: str = "",
    goal: str = "",
    connector: str = "",
) -> SemanticKernelPlan:
    """Compose a deterministic Semantic Kernel composition plan from the inputs."""
    area = classify_pattern_area(concern)
    plugin_name = plugin or area
    workflow_text = workflow or goal or concern
    goal_text = goal or concern
    hits = detect_anti_pattern(concern + " " + workflow + " " + goal)
    return SemanticKernelPlan(
        concern=concern,
        area=area,
        plugin_kind=select_plugin_kind(plugin_name),
        process_type=select_process_type(workflow_text),
        planner_strategy=select_planner_strategy(goal_text),
        connector_family=classify_connector_family(connector or "openai"),
        idiom=select_idiom(area),
        anti_pattern=hits[0] if hits else None,
    )


def format_plan(plan: SemanticKernelPlan) -> str:
    """Render the Semantic Kernel composition plan."""
    lines = ["# Semantic Kernel Composition Plan", ""]
    lines.append(f"- concern: {plan.concern}")
    lines.append(f"- area: {plan.area}")
    lines.append(f"- plugin kind: {plan.plugin_kind}")
    lines.append(f"- process type: {plan.process_type}")
    lines.append(f"- planner strategy: {plan.planner_strategy}")
    lines.append(f"- connector family: {plan.connector_family}")
    lines.append(f"- idiom: {plan.idiom}")
    if plan.anti_pattern:
        lines.append(f"- WARNING anti-pattern: {plan.anti_pattern}")
    return "\n".join(lines) + "\n"
