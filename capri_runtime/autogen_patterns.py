"""AutoGen patterns core (S760).

Deterministic, stdlib-only model of microsoft/autogen's multi-agent
orchestration disciplines: composable termination conditions, group-chat
topologies, handoff-based delegation, speaker selection, the stateful Team
abstraction, and model-context management. The adoptable deterministic core
is the **classification, idiom selection, anti-pattern detection, review,
and executable distillation** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(text)`` -> documented
  anti-patterns (termination_missing, termination_not_reset,
  handoff_unvalidated, speaker_starved, topology_unvalidated,
  context_unbounded);
* ``TERMINATION_TYPES`` / ``termination_type(semantics)`` -> the termination
  condition a stopping rule implies (max_message, text_mention, handoff,
  token_usage, stop_message, timeout, external, source_match,
  function_call, functional);
* ``compose_termination(kinds, op)`` -> the composed termination decision
  with its reset requirement;
* ``SPEAKER_STRATEGIES`` / ``speaker_strategy(semantics)`` -> the
  next-speaker topology a coordination pattern implies (round_robin,
  selector, handoff, digraph, magentic);
* ``handoff_target(text, participants)`` -> resolve + validate a handoff
  target against the participant set;
* ``team_topology(participants, edges)`` -> analyze a DiGraph team for
  entry points, final nodes, and cycles lacking a conditional edge;
* ``message_type(text)`` -> classify the message kind a payload implies;
* ``context_policy(buffer_size)`` -> the model-context management policy;
* ``AutoGenReview`` / ``review_autogen_code(text)`` -> a deterministic
  review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

__all__ = [
    "AREA_TERMINATION", "AREA_TOPOLOGY", "AREA_HANDOFF", "AREA_SPEAKER",
    "AREA_TEAM", "AREA_CONTEXT",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "TERMINATION_TYPES", "SPEAKER_STRATEGIES",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "termination_type", "compose_termination", "speaker_strategy",
    "handoff_target", "team_topology", "message_type", "context_policy",
    "activation_group_decision", "selector_fallback", "termination_reuse_safe",
    "stop_message_termination_decision", "handoff_target_decision", "handoff_description_decision",
    "handoff_message_decision", "swarm_speaker_decision", "message_type_decision",
    "group_chat_termination_decision", "handoff_tool_decision",
    "team_runtime_decision", "group_chat_state_decision", "agent_event_decision",
    "AutoGenReview", "review_autogen_code", "format_review",
    "termination_combine_decision",
    "max_message_decision",
    "handoff_tool_config_decision",
    "swarm_config_decision",
    "digraph_edge_decision",
    "graph_flow_decision",
]

AREA_TERMINATION = "termination"
AREA_TOPOLOGY = "topology"
AREA_HANDOFF = "handoff"
AREA_SPEAKER = "speaker"
AREA_TEAM = "team"
AREA_CONTEXT = "context"

PATTERN_AREAS: Dict[str, str] = {
    AREA_TERMINATION: 'Termination: define composable, resetable stopping conditions that end a conversation deterministically',
    AREA_TOPOLOGY: 'Topology: choose the group-chat topology (round-robin, selector, swarm, digraph, magentic) for the coordination pattern',
    AREA_HANDOFF: 'Handoff: delegate control between agents via an explicit handoff message and handoff tool',
    AREA_SPEAKER: 'Speaker: select the next speaker deterministically from the conversation state',
    AREA_TEAM: 'Team: model a stateful team with save, load, reset, pause, and resume',
    AREA_CONTEXT: 'Context: manage model context (unbounded vs buffered) to bound what the selector/agent sees',
}

IDIOMS: Dict[str, str] = {
    AREA_TERMINATION: 'Compose termination conditions with AND/OR and always reset them before reuse',
    AREA_TOPOLOGY: 'Pick the group-chat topology that matches the coordination pattern, and validate the graph',
    AREA_HANDOFF: 'Handoff by explicit target with a description and a handoff tool, and validate the target',
    AREA_SPEAKER: 'Select the next speaker from the conversation state, never from an empty candidate set',
    AREA_TEAM: 'Keep team state saveable and resumable; reset before each run',
    AREA_CONTEXT: 'Bound model context with a buffered policy when the transcript grows',
}

TERMINATION_TYPES: Dict[str, str] = {
    "max_message": 'Terminate after a maximum number of messages exchanged',
    "text_mention": 'Terminate when a specific text is mentioned',
    "handoff": 'Terminate when a handoff to a given target occurs',
    "token_usage": 'Terminate when a token-usage limit (total, prompt, completion) is reached',
    "stop_message": 'Terminate when a StopMessage is received',
    "timeout": 'Terminate after a specified duration has passed',
    "external": 'Terminate on an external signal (a set() call)',
    "source_match": 'Terminate after a specific agent responds',
    "function_call": 'Terminate when a specific function is executed',
    "functional": 'Terminate when a custom predicate over the messages is met',
}

SPEAKER_STRATEGIES: Dict[str, str] = {
    "round_robin": 'Select the next speaker in turn-robin order (deterministic, no model)',
    "selector": 'Select the next speaker with a model over roles and history',
    "handoff": 'Select the next speaker from the last handoff message (swarm)',
    "digraph": 'Route the next speaker along a directed graph with conditional edges',
    "magentic": 'Select the next speaker via an orchestrator that plans, tracks facts, and assigns steps',
}

# The anti-patterns: name -> (affirmation that fires it, guard that suppresses it).
_ANTI_DEFS: Dict[str, Tuple[Tuple[str, ...], Tuple[str, ...]]] = {
    "termination_missing": (
        ("running a team without a termination condition",
         "team with no termination condition",
         "termination condition not set",
         "without termination"),
        ("termination condition set",
         "termination configured",
         "with a termination condition",
         "stopping condition defined"),
    ),
    "termination_not_reset": (
        ("reusing a termination condition without resetting it",
         "termination condition not reset",
         "without calling reset",
         "reused without reset"),
        ("termination condition reset",
         "reset before reuse",
         "condition is reset"),
    ),
    "handoff_unvalidated": (
        ("handoff to a target that is not one of the participants",
         "handoff target not in participants",
         "handoff to an unknown agent",
         "invalid handoff target"),
        ("handoff target validated",
         "target is a participant",
         "handoff target within participants"),
    ),
    "speaker_starved": (
        ("selector with an empty candidate set",
         "candidate list is empty",
         "no valid speaker to select",
         "selector returns no participant"),
        ("non-empty candidate set",
         "candidate set populated",
         "at least one speaker available"),
    ),
    "topology_unvalidated": (
        ("a cycle in the topology with no conditional edge",
         "cycle without a conditional edge",
         "unconditional cycle in the graph",
         "topology not validated",
         "cycle with no conditional edge",
         "cycle lacking a conditional edge"),
        ("conditional edge in the cycle",
         "cycle has a conditional edge",
         "topology validated"),
    ),
    "context_unbounded": (
        ("unbounded model context with no buffering",
         "model context never bounded",
         "context grows without a buffer policy",
         "unbounded context"),
        ("buffered context policy",
         "context is buffered",
         "bounded with a buffer"),
    ),
}

ANTI_PATTERNS: Dict[str, str] = {
    "termination_missing": 'Running a team with no termination condition, so the conversation never ends',
    "termination_not_reset": 'Reusing a termination condition without resetting its accumulated state',
    "handoff_unvalidated": 'Handing off to a target that is not one of the participants',
    "speaker_starved": 'A speaker selector with an empty candidate set, so no valid speaker exists',
    "topology_unvalidated": 'A topology cycle with no conditional edge, so the loop never breaks',
    "context_unbounded": 'Unbounded model context with no buffering, so context grows without limit',
}


def classify_pattern_area(text: str) -> str:
    """Classify a concern into one of the six AutoGen orchestration areas."""
    t = text.lower()
    # Ordered, most specific first.
    if any(k in t for k in ("handoff", "delegate control", "transfer to")):
        return AREA_HANDOFF
    if any(k in t for k in ("termination", "stopping condition", "stop the conversation", "max message", "token limit")):
        return AREA_TERMINATION
    if any(k in t for k in ("topology", "group chat", "round robin", "selector group", "swarm", "digraph", "magentic")):
        return AREA_TOPOLOGY
    if any(k in t for k in ("next speaker", "speaker selection", "select the speaker", "who speaks next")):
        return AREA_SPEAKER
    if any(k in t for k in ("save state", "load state", "pause", "resume", "team state", "reset the team")):
        return AREA_TEAM
    if any(k in t for k in ("context", "buffer", "model context", "conversation window", "memory window")):
        return AREA_CONTEXT
    return AREA_TEAM


def select_idiom(area: str) -> str:
    """Return the recommended technique idiom for an area."""
    return IDIOMS.get(area, IDIOMS[AREA_TEAM])


def detect_anti_pattern(text: str) -> List[str]:
    """Return the anti-patterns affirmed by text (empty when none or guarded)."""
    t = text.lower()
    found: List[str] = []
    for name, (fires, guards) in _ANTI_DEFS.items():
        if any(f in t for f in fires) and not any(g in t for g in guards):
            found.append(name)
    return found


def termination_type(semantics: str) -> str:
    """Return the termination condition a stopping-rule description implies."""
    t = semantics.lower()
    if any(k in t for k in ("max message", "maximum number of messages", "message count", "max_messages")):
        return "max_message"
    if any(k in t for k in ("text mention", "specific text", "mentioned", "termination text", "text is mentioned")):
        return "text_mention"
    if any(k in t for k in ("handoff", "hand off", "transfer to")):
        return "handoff"
    if any(k in t for k in ("token", "token usage", "prompt token", "completion token")):
        return "token_usage"
    if any(k in t for k in ("stop message", "stopmessage")):
        return "stop_message"
    if any(k in t for k in ("timeout", "duration", "seconds passed", "time limit")):
        return "timeout"
    if any(k in t for k in ("external signal", "external termination", "externally controlled", "external set")):
        return "external"
    if any(k in t for k in ("source match", "specific agent responds", "agent responds", "source responds")):
        return "source_match"
    if any(k in t for k in ("function call", "function is executed", "tool call executed", "function executed")):
        return "function_call"
    if any(k in t for k in ("custom predicate", "functional", "expression is met", "functional expression")):
        return "functional"
    return "max_message"


def compose_termination(kinds: List[str], op: str = "or") -> Dict[str, object]:
    """Compose termination conditions with AND/OR semantics.

    Mirrors AutoGen's ``cond1 & cond2`` / ``cond1 | cond2`` combinators and the
    ``reset()`` requirement that makes a condition reusable.

    Args:
        kinds: the termination condition kinds to combine.
        op: ``"and"`` (all must be met) or ``"or"`` (any one suffices).

    Returns:
        A dict: ``{"op", "conditions", "combined", "reset_required"}`` where
        ``combined`` is the resulting semantics string.
    """
    valid = {"and", "or"}
    if op not in valid:
        raise ValueError(f"op must be one of {sorted(valid)}, got {op!r}")
    if not kinds:
        raise ValueError("at least one termination kind is required")
    # Normalize any unknown kind to the conservative max_message default.
    norm = [k if k in TERMINATION_TYPES else "max_message" for k in kinds]
    if op == "and":
        combined = "all conditions must be met before termination"
    else:
        combined = "any single condition met triggers termination"
    return {
        "op": op,
        "conditions": norm,
        "combined": combined,
        "reset_required": True,
    }


def speaker_strategy(semantics: str) -> str:
    """Return the next-speaker topology a coordination pattern implies."""
    t = semantics.lower()
    if any(k in t for k in ("round robin", "round-robin", "take turns", "turn-robin", "in turn")):
        return "round_robin"
    if any(k in t for k in ("model selects", "selector", "choose the next role", "select the next speaker with a model")):
        return "selector"
    if any(k in t for k in ("handoff", "swarm", "hand off control", "transfer to another agent")):
        return "handoff"
    if any(k in t for k in ("directed graph", "digraph", "conditional edge", "graph routing", "graph flow")):
        return "digraph"
    if any(k in t for k in ("orchestrator", "magentic", "plan the steps", "task breakdown", "facts and plan")):
        return "magentic"
    return "round_robin"


def handoff_target(text: str, participants: Optional[List[str]] = None) -> Dict[str, object]:
    """Resolve and validate a handoff target from a handoff statement.

    Mirrors AutoGen's ``Handoff`` (target + description + message) and the
    Swarm requirement that a handoff target be a valid participant.

    Args:
        text: the handoff statement, e.g. "handoff to Flight_Agent" or
            "transfer control to Bob".
        participants: the participant names; when given, the target is
            validated against them.

    Returns:
        A dict: ``{"target", "description", "valid", "reason"}``.
    """
    t = text.lower()
    m = re.search(r"(?:handoff|hand off|transfer (?:control|to)|delegate to)\s+(?:to\s+)?([a-z0-9_]+)", t)
    if not m:
        # Try a bare "to <Name>" form.
        m = re.search(r"\bto\s+([a-z0-9_]+)", t)
    target = m.group(1) if m else ""
    if not target:
        return {"target": "", "description": "", "valid": False, "reason": "no target found in statement"}
    # Normalize: the matched token may be lower-cased; map to a participant if present.
    description = f"Handoff to {target}."
    if participants:
        if target in participants:
            return {"target": target, "description": description, "valid": True, "reason": "target is a participant"}
        # Try a case-insensitive participant match.
        for p in participants:
            if p.lower() == target:
                return {"target": p, "description": description, "valid": True, "reason": "target is a participant"}
        return {"target": target, "description": description, "valid": False,
                "reason": f"target {target!r} is not one of the participants"}
    return {"target": target, "description": description, "valid": True, "reason": "no participant set to validate against"}


def team_topology(participants: List[str], edges: List[Tuple[str, str]]) -> Dict[str, object]:
    """Analyze a DiGraph team topology.

    Mirrors AutoGen's ``DiGraph``: entry points (no incoming edges), final
    nodes (no outgoing edges), and the requirement that any cycle contain at
    least one conditional edge (otherwise the loop never breaks).

    Args:
        participants: the agent names (nodes).
        edges: the directed edges as ``(source, target)`` pairs.

    Returns:
        A dict: ``{"entry", "final", "has_cycle", "unconditional_cycle",
        "valid"}``.
    """
    node_set = set(participants)
    adj: Dict[str, List[str]] = {n: [] for n in participants}
    indeg: Dict[str, int] = {n: 0 for n in participants}
    for src, tgt in edges:
        if src not in adj or tgt not in adj:
            continue
        adj[src].append(tgt)
        indeg[tgt] += 1

    # Entry points: no incoming edges and at least one outgoing edge.
    entry = [n for n in participants if indeg[n] == 0 and adj[n]]
    # Final nodes: no outgoing edges.
    final = [n for n in participants if not adj[n]]

    # Cycle detection via DFS with a recursion stack.
    WHITE, GRAY, BLACK = 0, 1, 2
    color = {n: WHITE for n in participants}
    has_cycle = False

    def _dfs(node: str) -> None:
        nonlocal has_cycle
        color[node] = GRAY
        for nb in adj[node]:
            if color[nb] == GRAY:
                has_cycle = True
                return
            if color[nb] == WHITE:
                _dfs(nb)
                if has_cycle:
                    return
        color[node] = BLACK

    for n in participants:
        if color[n] == WHITE:
            _dfs(n)
            if has_cycle:
                break

    # An unconditional cycle (no conditional edge) is a topology anti-pattern.
    # Without edge-condition info we conservatively flag any cycle as needing
    # a conditional edge; ``valid`` is True when there is no cycle.
    unconditional_cycle = has_cycle
    valid = not has_cycle
    return {
        "entry": entry,
        "final": final,
        "has_cycle": has_cycle,
        "unconditional_cycle": unconditional_cycle,
        "valid": valid,
    }


def message_type(text: str) -> str:
    """Classify the message kind a payload implies."""
    t = text.lower()
    if any(k in t for k in ("handoff", "transfer", "delegating", "delegates")):
        return "handoff"
    if any(k in t for k in ("stop", "terminate", "ending the conversation")):
        return "stop_message"
    if any(k in t for k in ("tool call", "function call", "executed a function", "ran the tool")):
        return "tool_call"
    if any(k in t for k in ("tool summary", "tool result", "function result")):
        return "tool_summary"
    if any(k in t for k in ("structured", "json", "structured output")):
        return "structured"
    if any(k in t for k in ("image", "multi-modal", "multimodal", "file")):
        return "multi_modal"
    return "text"


def context_policy(buffer_size: Optional[int] = None) -> Dict[str, object]:
    """Return the model-context management policy.

    Mirrors AutoGen's ``UnboundedChatCompletionContext`` vs
    ``BufferedChatCompletionContext``: an unbounded policy keeps the whole
    transcript, a buffered policy keeps only the last ``buffer_size`` messages.

    Args:
        buffer_size: when given (> 0), the policy is buffered to that size;
            when None or <= 0, the policy is unbounded.

    Returns:
        A dict: ``{"policy", "buffer_size", "bounded"}``.
    """
    if buffer_size is not None and buffer_size > 0:
        return {"policy": "buffered", "buffer_size": buffer_size, "bounded": True}
    return {"policy": "unbounded", "buffer_size": None, "bounded": False}


# --- S764 deepening: routing & reuse distillations -------------------------
# Deterministic decision functions grounded in AutoGen's DiGraph activation
# groups, the selector fallback, and the stateful termination-condition reset
# contract. These make the routing and reuse disciplines executable guards.


def activation_group_decision(satisfied_edges, activation_condition="all"):
    """Decide whether a target node can execute from its activation group.

    Mirrors AutoGen's DiGraph: when multiple conditional edges point to the
    same target, they form an activation group evaluated with ``activation_condition``
    - ``"all"`` (every edge must be satisfied) or ``"any"`` (any one edge
    suffices). This controls how a node is activated in cyclic graphs where
    multiple paths lead to the same target.

    Args:
        satisfied_edges: list of booleans, whether each edge in the group is
            currently satisfied.
        activation_condition: ``"all"`` or ``"any"``.

    Returns:
        A dict: ``{"can_execute", "reason", "activation_condition"}``.
    """
    if activation_condition not in ("all", "any"):
        raise ValueError(f"activation_condition must be 'all' or 'any', got {activation_condition!r}")
    if not satisfied_edges:
        return {"can_execute": False, "reason": "no edges in the activation group",
                "activation_condition": activation_condition}
    if activation_condition == "all":
        can = all(satisfied_edges)
        reason = "all edges satisfied" if can else "not all edges satisfied"
    else:
        can = any(satisfied_edges)
        reason = "at least one edge satisfied" if can else "no edge satisfied"
    return {"can_execute": can, "reason": reason, "activation_condition": activation_condition}


def selector_fallback(attempts, max_attempts=3, previous_speaker=None, participants=None):
    """Decide the speaker-selection fallback when the model fails to pick.

    Mirrors AutoGen's SelectorGroupChat: if the model fails to select a valid
    speaker after ``max_attempts``, it falls back to the previous speaker if
    available, otherwise the first participant.

    Args:
        attempts: the number of selector attempts already made.
        max_attempts: the maximum attempts before falling back (default 3).
        previous_speaker: the last valid speaker, if any.
        participants: the participant names (for the first-participant fallback).

    Returns:
        A dict: ``{"fallback", "reason"}`` where fallback is the speaker name
        or None.
    """
    participants = list(participants or [])
    if attempts < max_attempts:
        return {"fallback": None, "reason": "still within max selector attempts"}
    if previous_speaker is not None:
        return {"fallback": previous_speaker,
                "reason": "model failed after max attempts; using previous speaker"}
    if participants:
        return {"fallback": participants[0],
                "reason": "model failed after max attempts with no previous speaker; using first participant"}
    return {"fallback": None, "reason": "model failed after max attempts with no fallback available"}


def termination_reuse_safe(terminated, reset=False):
    """Decide whether a stateful termination condition can be safely reused.

    Mirrors AutoGen's TerminationCondition contract: a condition that has
    already been reached must be reset before it can be used again, otherwise
    calling it raises TerminatedException.

    Args:
        terminated: whether the condition has already been reached.
        reset: whether the condition has been reset since.

    Returns:
        A dict: ``{"safe", "reason"}``.
    """
    if terminated and not reset:
        return {"safe": False,
                "reason": "condition already reached and not reset; raises TerminatedException"}
    if terminated and reset:
        return {"safe": True, "reason": "condition reached but reset; safe to reuse"}
    return {"safe": True, "reason": "condition not yet reached; safe to reuse"}


def stop_message_termination_decision(stop: bool) -> Dict[str, object]:
    """Decide the AutoGen stop-message-termination decision.

    Mirrors AutoGen's ``StopMessageTermination``: the conversation
    terminates if a StopMessage is received.

    Args:
        stop: whether a StopMessage was received.

    Returns:
        A dict: ``{"terminated", "reason"}``.
    """
    if stop:
        return {"terminated": True,
                "reason": "StopMessage received; the conversation terminates"}
    return {"terminated": False,
            "reason": "no StopMessage; the conversation continues"}


def handoff_target_decision(target: str) -> Dict[str, object]:
    """Decide the AutoGen handoff-target decision.

    Mirrors AutoGen's Handoff: a handoff specifies the target agent to
    hand control to.

    Args:
        target: the target agent name.

    Returns:
        A dict: ``{"target", "reason"}``.
    """
    t = str(target or "").strip()
    if not t:
        return {"target": "",
                "reason": "no handoff target; the handoff is not configured"}
    return {"target": t,
            "reason": f"handoff targets the {t!r} agent; control is transferred to it"}


def handoff_description_decision(has_desc: bool) -> Dict[str, object]:
    """Decide the AutoGen handoff-description decision.

    Mirrors AutoGen's Handoff: the description states the condition
    under which the handoff happens and the target agent's ability; if
    not provided, it is generated from the target agent's name.

    Args:
        has_desc: whether the handoff has a description.

    Returns:
        A dict: ``{"description", "reason"}``.
    """
    if has_desc:
        return {"description": True,
                "reason": "handoff has a description; it states the condition and target ability"}
    return {"description": False,
            "reason": "handoff lacks a description; it is generated from the target agent's name"}


def handoff_message_decision(has_message: bool) -> Dict[str, object]:
    """Decide the AutoGen handoff-message decision.

    Mirrors AutoGen's Handoff: the message is sent to the target agent
    and, by default, is the result for the handoff tool.

    Args:
        has_message: whether the handoff carries a message.

    Returns:
        A dict: ``{"message", "reason"}``.
    """
    if has_message:
        return {"message": True,
                "reason": "handoff carries a message; it is sent to the target agent"}
    return {"message": False,
            "reason": "handoff has no message; the result is generated from the target name"}


def swarm_speaker_decision(by_handoff: bool) -> Dict[str, object]:
    """Decide the AutoGen swarm-speaker decision.

    Mirrors AutoGen's SwarmGroupChatManager: it selects the next
    speaker based on the handoff message only.

    Args:
        by_handoff: whether the speaker is selected by handoff message.

    Returns:
        A dict: ``{"by_handoff", "reason"}``.
    """
    if by_handoff:
        return {"by_handoff": True,
                "reason": "speaker selected by handoff message; the swarm routes by handoff"}
    return {"by_handoff": False,
            "reason": "speaker not selected by handoff; a different selection rule is used"}


def message_type_decision(mtype: str) -> str:
    """Decide the AutoGen message type.

    Mirrors AutoGen's messages: a message is a TextMessage,
    HandoffMessage, or StopMessage.

    Args:
        mtype: the message type description.

    Returns:
        One of ``text``, ``handoff``, or ``stop``.
    """
    t = str(mtype or "").strip().lower()
    if "handoff" in t or "transfer" in t:
        return "handoff"
    if "stop" in t:
        return "stop"
    return "text"


def group_chat_termination_decision(terminated: bool) -> Dict[str, object]:
    """Decide the AutoGen group-chat-termination decision.

    Mirrors AutoGen's group chat: the manager can emit a
    GroupChatTermination when the group chat should end.

    Args:
        terminated: whether the group chat is terminating.

    Returns:
        A dict: ``{"terminated", "reason"}``.
    """
    if terminated:
        return {"terminated": True,
                "reason": "group chat terminating; the manager emits a GroupChatTermination"}
    return {"terminated": False,
            "reason": "group chat not terminating; the manager keeps routing speakers"}


def handoff_tool_decision(tool: bool) -> Dict[str, object]:
    """Decide the AutoGen handoff-tool decision.

    Mirrors AutoGen's Handoff: the handoff is exposed as a tool whose
    result is the message sent to the target agent.

    Args:
        tool: whether the handoff is exposed as a tool.

    Returns:
        A dict: ``{"tool", "reason"}``.
    """
    if tool:
        return {"tool": True,
                "reason": "handoff exposed as a tool; its result is the message to the target"}
    return {"tool": False,
            "reason": "handoff not exposed as a tool; control is transferred without a tool call"}


def team_runtime_decision(runtime: bool) -> Dict[str, object]:
    """Decide the AutoGen team-runtime decision.

    Mirrors AutoGen's teams: a team runs on an AgentRuntime that
    dispatches messages and manages agent lifecycles.

    Args:
        runtime: whether the team runs on an AgentRuntime.

    Returns:
        A dict: ``{"runtime", "reason"}``.
    """
    if runtime:
        return {"runtime": True,
                "reason": "team runs on an AgentRuntime; it dispatches messages and lifecycles"}
    return {"runtime": False,
            "reason": "team does not run on an AgentRuntime; dispatch is not managed"}


def group_chat_state_decision(stateful: bool) -> Dict[str, object]:
    """Decide the AutoGen group-chat-state decision.

    Mirrors AutoGen's group chat: the manager persists a
    BaseGroupChatManagerState so a group chat can resume.

    Args:
        stateful: whether the group chat persists manager state.

    Returns:
        A dict: ``{"stateful", "reason"}``.
    """
    if stateful:
        return {"stateful": True,
                "reason": "group chat persists manager state; it can resume"}
    return {"stateful": False,
            "reason": "group chat does not persist state; it cannot resume"}


def agent_event_decision(event: bool) -> Dict[str, object]:
    """Decide the AutoGen agent-event decision.

    Mirrors AutoGen's messages: an agent emits a BaseAgentEvent (an
    intermediate event) alongside its final chat message.

    Args:
        event: whether the agent emits an agent event.

    Returns:
        A dict: ``{"event", "reason"}``.
    """
    if event:
        return {"event": True,
                "reason": "agent emits an agent event; an intermediate event is produced"}
    return {"event": False,
            "reason": "agent emits no agent event; only the final message is produced"}


def termination_combine_decision(op: str) -> Dict[str, object]:
    """Decide the termination_combine_decision decision.

Mirrors AutoGen's termination conditions: two conditions combine with
AND or OR.

    Args:
        op: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    choices = {
        "and": "conditions combined with AND; both must fire",
        "or": "conditions combined with OR; either may fire",
    }
    key = op.strip().lower()
    return {"op": key,
            "reason": choices.get(key, "unrecognised combine operator; OR default")}



def max_message_decision(count: int) -> Dict[str, object]:
    """Decide the max_message_decision decision.

Mirrors AutoGen's MaxMessageTermination: it terminates after a maximum
number of messages.

    Args:
        count: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if count <= 0:
        return {"max_messages": count,
                "reason": "non-positive message cap; no termination by count"}
    return {"max_messages": count,
            "reason": "MaxMessageTermination terminates after " + str(count) + " messages"}



def handoff_tool_config_decision(tool: bool) -> Dict[str, object]:
    """Decide the handoff_tool_config_decision decision.

Mirrors AutoGen's Handoff: it exposes a handoff tool for the target
agent.

    Args:
        tool: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if tool:
        return {"tool": True,
                "reason": "Handoff exposes a handoff_tool for the target agent"}
    return {"tool": False,
            "reason": "Handoff configured without an exposed handoff tool"}



def swarm_config_decision(configured: bool) -> Dict[str, object]:
    """Decide the swarm_config_decision decision.

Mirrors AutoGen's swarm: a SwarmConfig configures the swarm group
chat.

    Args:
        configured: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if configured:
        return {"configured": True,
                "reason": "SwarmConfig configures the swarm group chat"}
    return {"configured": False,
            "reason": "swarm not configured; no SwarmConfig"}



def digraph_edge_decision(directed: bool) -> Dict[str, object]:
    """Decide the digraph_edge_decision decision.

Mirrors AutoGen's digraph: a DiGraphEdge declares a directed edge
between agents.

    Args:
        directed: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if directed:
        return {"directed": True,
                "reason": "DiGraphEdge declares a directed edge between agents"}
    return {"directed": False,
            "reason": "no directed edge; digraph edge not declared"}



def graph_flow_decision(driven: bool) -> Dict[str, object]:
    """Decide the graph_flow_decision decision.

Mirrors AutoGen's digraph: a GraphFlow drives the digraph group
chat.

    Args:
        driven: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if driven:
        return {"driven": True,
                "reason": "GraphFlow drives the digraph group chat"}
    return {"driven": False,
            "reason": "no graph flow; digraph not driven"}



@dataclass(frozen=True)
class AutoGenReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_autogen_code(text: str) -> AutoGenReview:
    """Produce a deterministic review of an AutoGen orchestration concern."""
    return AutoGenReview(
        area=classify_pattern_area(text),
        anti_patterns=tuple(detect_anti_pattern(text)),
        idiom=select_idiom(classify_pattern_area(text)),
    )


def format_review(review: AutoGenReview) -> str:
    """Render an AutoGen review as a human-readable string."""
    lines = [
        "AutoGen Review",
        f"  area: {review.area}",
        f"  idiom: {review.idiom}",
    ]
    if review.anti_patterns:
        lines.append(f"  anti-patterns: {', '.join(review.anti_patterns)}")
    else:
        lines.append("  anti-patterns: none")
    return "\n".join(lines)
