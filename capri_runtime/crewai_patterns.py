"""CrewAI multi-agent orchestration patterns core (S813).

Deterministic, stdlib-only model of CrewAI's multi-AI-agent orchestration
framework. CrewAI composes autonomous **Agents** (role, goal, backstory,
tools), **Tasks** (a unit of work assigned to an agent), **Crews** (a
collection of agents and tasks with a process), **Flows** (event-driven
multi-step orchestration), **Artifacts** (shareable outputs), plus
**memory**, **knowledge**, **planning**, **collaboration**, and
**checkpointing**.

The adoptable deterministic core is the **classification, idiom selection,
anti-pattern detection, and review machinery**:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> the CrewAI area
  a concern or component belongs to;
* ``IDIOMS`` / ``select_idiom(area)`` -> the recommended technique for an
  area;
* ``ANTI_PATTERNS`` / ``_ANTI_DEFS`` / ``detect_anti_pattern(text)`` ->
  detect documented CrewAI anti-patterns;
* ``CrewAIReview`` / ``format_review(review)`` -> render a deterministic
  review.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

__all__ = [
    "AREA_AGENTS",
    "AREA_TASKS",
    "AREA_CREWS",
    "AREA_FLOWS",
    "AREA_ARTIFACTS",
    "AREA_MEMORY",
    "AREA_TOOLS",
    "PATTERN_AREAS",
    "IDIOMS",
    "ANTI_PATTERNS",
    "classify_pattern_area",
    "select_idiom",
    "select_process_type",
    "select_task_outcome",
    "select_flow_trigger",
    "classify_collaboration_mode",
    "detect_anti_pattern",
    "crewai_agents_decision",
    "crewai_tasks_decision",
    "crewai_crews_decision",
    "crewai_flows_decision",
    "crewai_artifacts_decision",
    "crewai_memory_decision",
    "crewai_tools_decision",
    "crewai_anti_role_overlap_decision",
    "crewai_anti_task_ambiguity_decision",
    "crewai_anti_circular_handoff_decision",
    "crewai_anti_shared_state_decision",
    "crewai_anti_orphan_artifact_decision",
    "CrewAIReview",
    "format_review",
    "CrewAIPlan",
    "plan_crew",
    "format_plan",
]

AREA_AGENTS = "agents"
AREA_TASKS = "tasks"
AREA_CREWS = "crews"
AREA_FLOWS = "flows"
AREA_ARTIFACTS = "artifacts"
AREA_MEMORY = "memory"
AREA_TOOLS = "tools"

PATTERN_AREAS: Dict[str, str] = {
    AREA_AGENTS: "Define an autonomous agent with a role, goal, backstory, and tool set",
    AREA_TASKS: "Assign a clear unit of work to an agent with an expected outcome",
    AREA_CREWS: "Compose agents and tasks into a crew with an orchestration process",
    AREA_FLOWS: "Orchestrate multi-step, event-driven flows that trigger crews",
    AREA_ARTIFACTS: "Produce and share artifacts as the crew's durable outputs",
    AREA_MEMORY: "Store short-term, long-term, and entity memory for the crew",
    AREA_TOOLS: "Bind validated tools to agents for capability and side effects",
}

IDIOMS: Dict[str, str] = {
    AREA_AGENTS: "Give each agent a single clear role and a focused tool set",
    AREA_TASKS: "Write tasks with an explicit description and a concrete expected outcome",
    AREA_CREWS: "Pick a sequential process for ordered work and a hierarchical one for delegation",
    AREA_FLOWS: "Trigger flows from events and persist state at each step boundary",
    AREA_ARTIFACTS: "Return artifacts as versioned, shareable outputs instead of discarded text",
    AREA_MEMORY: "Use short-term for the crew, long-term for cross-run memory, entity for facts",
    AREA_TOOLS: "Validate tool inputs and restrict side effects to explicit, audited tools",
}

_CLASSIFY_SIGNALS = {
    AREA_AGENTS: ("agent", "role", "goal", "backstory", "autonomous", "delegation"),
    AREA_TASKS: ("task", "unit of work", "assign", "expected outcome", "deliverable"),
    AREA_CREWS: ("crew", "collection", "orchestrat", "process", "team", "sequential", "hierarchical"),
    AREA_FLOWS: ("flow", "event-driven", "trigger", "multi-step", "state", "persist"),
    AREA_ARTIFACTS: ("artifact", "output", "shareable", "versioned", "deliverable artifact"),
    AREA_MEMORY: ("memory", "short-term", "long-term", "entity memory", "recall", "storage"),
    AREA_TOOLS: ("tool", "capability", "side effect", "validate", "bind"),
}

# Anti-pattern -> problem.
ANTI_PATTERNS: Dict[str, str] = {
    "role_overlap": "agents with overlapping or indistinct roles",
    "task_ambiguity": "a task with no clear expected outcome",
    "circular_handoff": "agents hand work back and forth in a loop",
    "shared_state": "agents mutate shared state without coordination",
    "orphan_artifact": "artifact produced but never persisted or consumed",
}


def classify_pattern_area(concern: str) -> str:
    """Classify a CrewAI concern into a CrewAI pattern area."""
    c = concern.strip().lower()
    for area in (AREA_AGENTS, AREA_TASKS, AREA_CREWS, AREA_FLOWS,
                 AREA_ARTIFACTS, AREA_MEMORY, AREA_TOOLS):
        if any(sig in c for sig in _CLASSIFY_SIGNALS[area]):
            return area
    return AREA_AGENTS


def select_idiom(area: str) -> str:
    """Return the recommended technique for a CrewAI area."""
    return IDIOMS.get(area, IDIOMS[AREA_AGENTS])


def select_process_type(workflow: str) -> str:
    """Select the crew process (sequential/hierarchical/consensual)."""
    w = workflow.strip().lower()
    if "hierarch" in w or "delegation" in w or "manager" in w:
        return "hierarchical"
    if "consensus" in w or "vote" in w or "agree" in w:
        return "consensual"
    return "sequential"


def select_task_outcome(task: str) -> str:
    """Select the expected outcome kind (deliverable/analysis/approval)."""
    t = task.strip().lower()
    if "approve" in t or "review" in t or "sign off" in t:
        return "approval"
    if "analyze" in t or "analy" in t or "research" in t:
        return "analysis"
    return "deliverable"


def select_flow_trigger(trigger: str) -> str:
    """Select the flow trigger type (event/schedule/manual)."""
    t = trigger.strip().lower()
    if "schedule" in t or "cron" in t or "timer" in t:
        return "schedule"
    if "manual" in t or "human" in t or "start" in t:
        return "manual"
    return "event"


def classify_collaboration_mode(mode: str) -> str:
    """Classify the collaboration mode (delegation/cooperation/broadcast)."""
    m = mode.strip().lower()
    if "delegate" in m or "manager" in m or "handoff" in m:
        return "delegation"
    if "broadcast" in m or "all" in m or "everyone" in m:
        return "broadcast"
    return "cooperation"


_ANTI_DEFS: Dict[str, Dict[str, Tuple[str, ...]]] = {
    "role_overlap": {
        "affirm": ("agents with overlapping roles", "indistinct agent roles", "role overlap", "two agents same role"),
        "guard": ("distinct roles", "roles separated", "each agent a unique role"),
    },
    "task_ambiguity": {
        "affirm": ("task with no clear outcome", "ambiguous task", "task without an expected outcome", "undefined task goal"),
        "guard": ("task has an outcome", "clear expected outcome", "task defined"),
    },
    "circular_handoff": {
        "affirm": ("agents hand work back and forth", "circular handoff", "handoff loop", "agents ping-pong"),
        "guard": ("handoff terminates", "one-way handoff", "handoff guarded", "no handoff loop"),
    },
    "shared_state": {
        "affirm": ("agents mutate shared state", "shared mutable state", "concurrent state mutation", "state race"),
        "guard": ("state coordinated", "immutable state", "state serialized", "state owned"),
    },
    "orphan_artifact": {
        "affirm": ("artifact produced but never used", "orphan artifact", "artifact discarded", "output never consumed"),
        "guard": ("artifact persisted", "artifact consumed", "artifact referenced"),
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


def crewai_agents_decision(ok: bool) -> dict:
    """Decide the agents decision.

    Grounded in the CrewAI idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"agents": bool, "reason": str}``.
    """
    if ok:
        return {"agents": True, "reason": "Give each agent a single clear role and a focused tool set"}
    return {"agents": False, "reason": "the agents idiom is not satisfied"}


def crewai_tasks_decision(ok: bool) -> dict:
    """Decide the tasks decision.

    Grounded in the CrewAI idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"tasks": bool, "reason": str}``.
    """
    if ok:
        return {"tasks": True, "reason": "Write tasks with an explicit description and a concrete expected outcome"}
    return {"tasks": False, "reason": "the tasks idiom is not satisfied"}


def crewai_crews_decision(ok: bool) -> dict:
    """Decide the crews decision.

    Grounded in the CrewAI idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"crews": bool, "reason": str}``.
    """
    if ok:
        return {"crews": True, "reason": "Pick a sequential process for ordered work and a hierarchical one for delegation"}
    return {"crews": False, "reason": "the crews idiom is not satisfied"}


def crewai_flows_decision(ok: bool) -> dict:
    """Decide the flows decision.

    Grounded in the CrewAI idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"flows": bool, "reason": str}``.
    """
    if ok:
        return {"flows": True, "reason": "Trigger flows from events and persist state at each step boundary"}
    return {"flows": False, "reason": "the flows idiom is not satisfied"}


def crewai_artifacts_decision(ok: bool) -> dict:
    """Decide the artifacts decision.

    Grounded in the CrewAI idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"artifacts": bool, "reason": str}``.
    """
    if ok:
        return {"artifacts": True, "reason": "Return artifacts as versioned, shareable outputs instead of discarded text"}
    return {"artifacts": False, "reason": "the artifacts idiom is not satisfied"}


def crewai_memory_decision(ok: bool) -> dict:
    """Decide the memory decision.

    Grounded in the CrewAI idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"memory": bool, "reason": str}``.
    """
    if ok:
        return {"memory": True, "reason": "Use short-term for the crew, long-term for cross-run memory, entity for facts"}
    return {"memory": False, "reason": "the memory idiom is not satisfied"}


def crewai_tools_decision(ok: bool) -> dict:
    """Decide the tools decision.

    Grounded in the CrewAI idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"tools": bool, "reason": str}``.
    """
    if ok:
        return {"tools": True, "reason": "Validate tool inputs and restrict side effects to explicit, audited tools"}
    return {"tools": False, "reason": "the tools idiom is not satisfied"}


def crewai_anti_role_overlap_decision(clean: bool) -> dict:
    """Decide the crewai anti-role_overlap decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: agents with overlapping or indistinct roles"}
    return {"clean": False, "reason": "anti-pattern present: agents with overlapping or indistinct roles"}


def crewai_anti_task_ambiguity_decision(clean: bool) -> dict:
    """Decide the crewai anti-task_ambiguity decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: a task with no clear expected outcome"}
    return {"clean": False, "reason": "anti-pattern present: a task with no clear expected outcome"}


def crewai_anti_circular_handoff_decision(clean: bool) -> dict:
    """Decide the crewai anti-circular_handoff decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: agents hand work back and forth in a loop"}
    return {"clean": False, "reason": "anti-pattern present: agents hand work back and forth in a loop"}


def crewai_anti_shared_state_decision(clean: bool) -> dict:
    """Decide the crewai anti-shared_state decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: agents mutate shared state without coordination"}
    return {"clean": False, "reason": "anti-pattern present: agents mutate shared state without coordination"}


def crewai_anti_orphan_artifact_decision(clean: bool) -> dict:
    """Decide the crewai anti-orphan_artifact decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: artifact produced but never persisted or consumed"}
    return {"clean": False, "reason": "anti-pattern present: artifact produced but never persisted or consumed"}


@dataclass(frozen=True)
class CrewAIReview:
    """A deterministic CrewAI orchestration review."""

    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def format_review(review: CrewAIReview) -> str:
    """Render the CrewAI orchestration review report."""
    lines = ["# CrewAI Pattern Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    if review.anti_patterns:
        lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}")
    else:
        lines.append("- anti-patterns: none")
    return "\n".join(lines) + "\n"


@dataclass(frozen=True)
class CrewAIPlan:
    """A deterministic CrewAI orchestration plan."""

    concern: str
    area: str
    process_type: str
    task_outcome: str
    flow_trigger: str
    collaboration_mode: str
    idiom: str
    anti_pattern: Optional[str]


def plan_crew(
    concern: str,
    workflow: str = "",
    task: str = "",
    trigger: str = "",
    mode: str = "",
) -> CrewAIPlan:
    """Compose a deterministic CrewAI orchestration plan from the inputs."""
    area = classify_pattern_area(concern)
    workflow_text = workflow or concern
    task_text = task or concern
    trigger_text = trigger or concern
    mode_text = mode or workflow or concern
    hits = detect_anti_pattern(concern + " " + workflow + " " + task)
    return CrewAIPlan(
        concern=concern,
        area=area,
        process_type=select_process_type(workflow_text),
        task_outcome=select_task_outcome(task_text),
        flow_trigger=select_flow_trigger(trigger_text),
        collaboration_mode=classify_collaboration_mode(mode_text),
        idiom=select_idiom(area),
        anti_pattern=hits[0] if hits else None,
    )


def format_plan(plan: CrewAIPlan) -> str:
    """Render the CrewAI orchestration plan."""
    lines = ["# CrewAI Orchestration Plan", ""]
    lines.append(f"- concern: {plan.concern}")
    lines.append(f"- area: {plan.area}")
    lines.append(f"- process type: {plan.process_type}")
    lines.append(f"- task outcome: {plan.task_outcome}")
    lines.append(f"- flow trigger: {plan.flow_trigger}")
    lines.append(f"- collaboration mode: {plan.collaboration_mode}")
    lines.append(f"- idiom: {plan.idiom}")
    if plan.anti_pattern:
        lines.append(f"- WARNING anti-pattern: {plan.anti_pattern}")
    return "\n".join(lines) + "\n"
