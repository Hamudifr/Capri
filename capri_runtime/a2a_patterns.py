"""A2A patterns core (S780).

Deterministic, stdlib-only model of the Agent2Agent (A2A) Protocol — an
open protocol enabling communication and interoperability between opaque
agentic applications. Agents communicate via **tasks** and **messages**,
advertise their **capabilities** through an **agent card**, and secure
the connection with **security schemes**. The adoptable deterministic
core is the **classification, idiom selection, anti-pattern detection,
review, and executable distillation** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(text)`` -> documented
  anti-patterns (task_untracked, message_ungrounded, card_unadvertised,
  capability_undeclared, security_unhosted, trust_unbounded);
* ``task_state_decision(status)`` -> the A2A task state;
* ``message_role_decision(sender)`` -> the A2A message role;
* ``agent_card_decision(card_present, capabilities)`` -> the agent-card
  decision;
* ``capability_decision(needs)`` -> the capability declaration;
* ``security_scheme_decision(secured)`` -> the security decision;
* ``trust_decision(trusted)`` -> the host-trust decision;
* ``A2AReview`` / ``review_a2a_code(text)`` -> a deterministic review;
  ``format_review(review)`` renders it.

Note: A2A standardizes communication but does **not** provide
authorization, revocation or trust guarantees — those remain
host-enforced.

Grounded in the preserved source (``skills/a2a/``): README (spec),
types (Task, Message, AgentCard, AgentCapabilities, TaskState, Role),
auth user. Deterministic, offline, stdlib-only.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_TASKS", "AREA_MESSAGES", "AREA_CARDS", "AREA_CAPABILITIES",
    "AREA_SECURITY", "AREA_TRUST",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "TASK_STATES", "ROLES",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "task_state_decision", "message_role_decision", "agent_card_decision",
    "capability_decision", "security_scheme_decision", "trust_decision",
    "artifact_decision", "streaming_mode_decision", "opacity_decision",
    "input_required_decision", "discovery_decision", "auth_required_decision",
    "auth_user_decision", "task_working_decision", "task_canceled_decision",
    "task_submitted_decision", "task_completed_decision", "task_failed_decision",
    "A2AReview", "review_a2a_code", "format_review",
    "auth_status_decision",
    "user_name_decision",
    "unauth_user_decision",
    "task_rejected_decision",
    "message_part_decision",
    "agent_skill_decision",
]

AREA_TASKS = "tasks"
AREA_MESSAGES = "messages"
AREA_CARDS = "cards"
AREA_CAPABILITIES = "capabilities"
AREA_SECURITY = "security"
AREA_TRUST = "trust"

PATTERN_AREAS: Dict[str, str] = {
    AREA_TASKS: 'Tasks: the unit of work agents collaborate on, with a lifecycle state (submitted/working/completed/failed)',
    AREA_MESSAGES: 'Messages: the user/agent exchanges that carry the content of a task',
    AREA_CARDS: "Cards: the agent card that advertises an agent's identity, provider and capabilities",
    AREA_CAPABILITIES: 'Capabilities: the skills and interfaces an agent declares it can perform',
    AREA_SECURITY: 'Security: the security schemes that authenticate the agent-to-agent connection',
    AREA_TRUST: 'Trust: the host-enforced authorization, revocation and trust guarantees A2A does not provide',
}

IDIOMS: Dict[str, str] = {
    AREA_TASKS: "Model collaboration as a task with a tracked lifecycle state from submission to completion.",
    AREA_MESSAGES: "Carry task content as user/agent messages with well-defined parts.",
    AREA_CARDS: "Advertise each agent through an agent card so peers know its identity and capabilities.",
    AREA_CAPABILITIES: "Declare the capabilities an agent can perform so peers can route work to it.",
    AREA_SECURITY: "Secure the connection with a security scheme (authentication) between the agents.",
    AREA_TRUST: "Keep authorization, revocation and trust host-enforced; A2A standardizes communication, not trust.",
}

_ANTI_DEFS: Dict[str, Dict[str, str]] = {
    "task_untracked": {
        "description": "A collaboration with no tracked task state, so progress is not observable",
        "affirm": r"collaboration with no task state|task without a state|untracked task",
        "guard": r"task with a state|task state tracked|tracked task state",
    },
    "message_ungrounded": {
        "description": "A message with no role or content, so the exchange is ungrounded",
        "affirm": r"message with no role|message without content|ungrounded message",
        "guard": r"message with a role|message with content|grounded message",
    },
    "card_unadvertised": {
        "description": "An agent with no agent card, so peers cannot discover its identity",
        "affirm": r"agent with no card|no agent card|agent not advertised",
        "guard": r"agent card present|agent advertised|card advertised",
    },
    "capability_undeclared": {
        "description": "An agent that does not declare its capabilities, so peers cannot route work to it",
        "affirm": r"agent with no declared capabilities|capabilities undeclared|no capability declaration",
        "guard": r"capabilities declared|capability declared|declared capabilities",
    },
    "security_unhosted": {
        "description": "An agent-to-agent connection with no security scheme, so the connection is unauthenticated",
        "affirm": r"connection with no security scheme|no security scheme|unsecured agent connection",
        "guard": r"security scheme present|secured connection|security scheme applied",
    },
    "trust_unbounded": {
        "description": "Trusting A2A to provide authorization, revocation or trust, which it does not",
        "affirm": r"trusting a2a to authorize|trusting a2a for revocation|a2a provides trust|a2a authorizes the agent",
        "guard": r"trust host-enforced|authorization host-enforced|host-enforced trust",
    },
}

ANTI_PATTERNS: Dict[str, str] = {k: v["description"] for k, v in _ANTI_DEFS.items()}

TASK_STATES = (
    "submitted", "working", "input_required", "completed",
    "failed", "canceled", "rejected", "auth_required",
)
ROLES = ("user", "agent")

_AREA_KEYWORDS: List[Tuple[str, Tuple[str, ...]]] = [
    (AREA_TRUST, ("trust", "authorization", "revocation", "host-enforced", "trust guarantee")),
    (AREA_SECURITY, ("security scheme", "authenticate", "authentication", "secure the connection", "security requirements")),
    (AREA_CAPABILITIES, ("capability", "capabilities", "skill", "skills", "interface", "declare")),
    (AREA_CARDS, ("agent card", "advertise", "discover", "identity", "provider")),
    (AREA_MESSAGES, ("message", "messages", "parts", "role", "exchange")),
    (AREA_TASKS, ("task", "tasks", "lifecycle", "state", "collaboration", "work")),
]


def _check_anti(defs: Dict[str, str], text: str) -> bool:
    if not re.search(defs["affirm"], text, re.IGNORECASE):
        return False
    return not re.search(defs["guard"], text, re.IGNORECASE)


def classify_pattern_area(concern: str) -> str:
    """Classify a concern into an A2A pattern area, most-specific first.

    Defaults to ``tasks`` — the central unit of collaboration — when no
    keyword matches.
    """
    s = concern.strip().lower()
    for area, keywords in _AREA_KEYWORDS:
        if any(kw in s for kw in keywords):
            return area
    return AREA_TASKS


def select_idiom(area: str) -> str:
    """Return the recommended technique for a pattern area."""
    return IDIOMS.get(area, IDIOMS[AREA_TASKS])


def detect_anti_pattern(text: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, defs in _ANTI_DEFS.items():
        if _check_anti(defs, text):
            hits.append(name)
    return sorted(hits)


# --- executable distillations --------------------------------------------

def task_state_decision(status: str) -> Dict[str, object]:
    """Decide the A2A task state.

    Mirrors A2A's task lifecycle: submitted, working, input_required,
    completed, failed, canceled, rejected, auth_required.

    Args:
        status: a task status description.

    Returns:
        A dict: ``{"state", "terminal", "reason"}``.
    """
    s = str(status or "").strip().lower()
    for state in TASK_STATES:
        if state in s:
            return {"state": state,
                    "terminal": state in ("completed", "failed", "canceled", "rejected"),
                    "reason": f"task state: {state}"}
    return {"state": "submitted", "terminal": False,
            "reason": f"unrecognized status {status!r}; defaulting to submitted"}


def message_role_decision(sender: str) -> str:
    """Decide the A2A message role.

    Mirrors A2A's message roles: ``user`` or ``agent``.

    Args:
        sender: the message sender.

    Returns:
        ``"user"`` or ``"agent"``.
    """
    s = str(sender or "").strip().lower()
    if "agent" in s:
        return {"message_role": "agent", "reason": "Decide the A2A message role."}
    return {"message_role": "user", "reason": "Decide the A2A message role."}


def agent_card_decision(card_present: bool, capabilities: bool) -> Dict[str, object]:
    """Decide the A2A agent-card decision.

    Mirrors A2A's agent card: it advertises the agent's identity,
    provider and capabilities.

    Args:
        card_present: whether an agent card is present.
        capabilities: whether capabilities are declared.

    Returns:
        A dict: ``{"advertised", "reason"}``.
    """
    if not card_present:
        return {"advertised": False,
                "reason": "no agent card; the agent is not advertised to peers"}
    if not capabilities:
        return {"advertised": False,
                "reason": "agent card present but capabilities are undeclared"}
    return {"advertised": True,
            "reason": "agent card present with declared capabilities"}


def capability_decision(needs: str) -> Dict[str, object]:
    """Decide the A2A capability declaration.

    Mirrors A2A's capabilities: an agent declares the skills and
    interfaces it can perform so peers can route work to it.

    Args:
        needs: the capability needed.

    Returns:
        A dict: ``{"declared", "kind", "reason"}``.
    """
    n = str(needs or "").strip().lower()
    if not n:
        return {"declared": False, "kind": None,
                "reason": "no capability specified; nothing to declare"}
    if "stream" in n:
        kind = "streaming"
    elif "push" in n or "notification" in n:
        kind = "push_notification"
    elif "state" in n:
        kind = "stateful"
    else:
        kind = "skill"
    return {"declared": True, "kind": kind,
            "reason": f"capability {kind!r} declared for {needs!r}"}


def security_scheme_decision(secured: bool, scheme: str = "") -> Dict[str, object]:
    """Decide the A2A security-scheme decision.

    Mirrors A2A's security schemes: the connection is authenticated with
    a security scheme.

    Args:
        secured: whether a security scheme is applied.
        scheme: the security scheme name.

    Returns:
        A dict: ``{"secured", "scheme", "reason"}``.
    """
    if not secured:
        return {"secured": False, "scheme": None,
                "reason": "no security scheme; the connection is unauthenticated"}
    return {"secured": True, "scheme": scheme or "default",
            "reason": f"connection secured with the {scheme or 'default'} security scheme"}


def trust_decision(trusted: bool) -> Dict[str, object]:
    """Decide the A2A host-trust decision.

    A2A standardizes communication but does **not** provide
    authorization, revocation or trust — those remain host-enforced.

    Args:
        trusted: whether the trust is host-enforced.

    Returns:
        A dict: ``{"host_enforced", "reason"}``.
    """
    if trusted:
        return {"host_enforced": True,
                "reason": "trust, authorization and revocation are host-enforced; A2A is not trusted for them"}
    return {"host_enforced": False,
            "reason": "trust not host-enforced; A2A does not provide authorization or revocation"}


def artifact_decision(has_artifact: bool) -> Dict[str, object]:
    """Decide the A2A artifact decision.

    Mirrors A2A's artifacts: structured task outputs are delivered as
    artifacts that carry their own metadata and are durable across the
    task lifecycle.

    Args:
        has_artifact: whether the task produces an artifact.

    Returns:
        A dict: ``{"artifact", "reason"}``.
    """
    if has_artifact:
        return {"artifact": True,
                "reason": "task output delivered as a structured artifact with its metadata"}
    return {"artifact": False,
            "reason": "task output not delivered as an artifact; the result is unstructured"}


def streaming_mode_decision(mode: str) -> Dict[str, object]:
    """Decide the A2A streaming-mode decision.

    Mirrors A2A's flexible interaction: synchronous request/response,
    streaming (SSE), or asynchronous push notifications.

    Args:
        mode: the interaction mode description.

    Returns:
        A dict: ``{"mode", "reason"}``.
    """
    m = str(mode or "").strip().lower()
    if "push" in m or "notification" in m:
        return {"mode": "push",
                "reason": "asynchronous push notifications; results are delivered out-of-band"}
    if "stream" in m or "sse" in m:
        return {"mode": "streaming",
                "reason": "streaming (SSE); results are delivered incrementally"}
    if "sync" in m or "request" in m:
        return {"mode": "synchronous",
                "reason": "synchronous request/response; results are returned in one reply"}
    return {"mode": "synchronous",
            "reason": f"unspecified mode {mode!r}; defaulting to synchronous"}


def opacity_decision(shares_internals: bool) -> Dict[str, object]:
    """Decide the A2A opacity decision.

    Mirrors A2A's opacity: agents collaborate without sharing internal
    memory, proprietary logic, or specific tool implementations.

    Args:
        shares_internals: whether the agent shares its internals.

    Returns:
        A dict: ``{"opaque", "reason"}``.
    """
    if shares_internals:
        return {"opaque": False,
                "reason": "agent shares internal memory/logic; the collaboration is not opaque"}
    return {"opaque": True,
            "reason": "agent keeps internal memory and logic private; the collaboration is opaque"}


def input_required_decision(input_required: bool) -> Dict[str, object]:
    """Decide the A2A input-required decision.

    Mirrors A2A's task lifecycle: a task in the INPUT_REQUIRED state
    is paused until the client supplies the needed input.

    Args:
        input_required: whether the task needs client input.

    Returns:
        A dict: ``{"input_required", "reason"}``.
    """
    if input_required:
        return {"input_required": True,
                "reason": "task in input_required state; paused until client input arrives"}
    return {"input_required": False,
            "reason": "task does not need client input; it can proceed autonomously"}


def discovery_decision(discoverable: bool) -> Dict[str, object]:
    """Decide the A2A discovery decision.

    Mirrors A2A's agent discovery: agents are discoverable to peers via
    their agent cards advertising capabilities and connection info.

    Args:
        discoverable: whether the agent is discoverable.

    Returns:
        A dict: ``{"discoverable", "reason"}``.
    """
    if discoverable:
        return {"discoverable": True,
                "reason": "agent discoverable via its agent card; peers can find and route to it"}
    return {"discoverable": False,
            "reason": "agent not discoverable; peers cannot find or route to it"}


def auth_required_decision(auth_required: bool) -> Dict[str, object]:
    """Decide the A2A auth-required decision.

    Mirrors A2A's task lifecycle: an auth_required task state means the
    client must authenticate before the task can proceed.

    Args:
        auth_required: whether the task requires authentication.

    Returns:
        A dict: ``{"auth_required", "reason"}``.
    """
    if auth_required:
        return {"auth_required": True,
                "reason": "task in auth_required state; the client must authenticate first"}
    return {"auth_required": False,
            "reason": "task does not require authentication; it can proceed"}


def auth_user_decision(authenticated: bool) -> Dict[str, object]:
    """Decide the A2A auth-user decision.

    Mirrors A2A's auth: the request carries an authenticated user (or
    an UnauthenticatedUser) whose identity gates the request.

    Args:
        authenticated: whether the request user is authenticated.

    Returns:
        A dict: ``{"authenticated", "reason"}``.
    """
    if authenticated:
        return {"authenticated": True,
                "reason": "request user authenticated; the request identity is known"}
    return {"authenticated": False,
            "reason": "request user unauthenticated; the request identity is unknown"}


def task_working_decision(working: bool) -> Dict[str, object]:
    """Decide the A2A task-working decision.

    Mirrors A2A's task lifecycle: a task in the WORKING state is
    actively being processed by the agent.

    Args:
        working: whether the task is in the working state.

    Returns:
        A dict: ``{"working", "reason"}``.
    """
    if working:
        return {"working": True,
                "reason": "task in working state; the agent is actively processing it"}
    return {"working": False,
            "reason": "task not in working state; it is not actively being processed"}


def task_canceled_decision(canceled: bool) -> Dict[str, object]:
    """Decide the A2A task-canceled decision.

    Mirrors A2A's task lifecycle: a task in a terminal canceled or
    rejected state is closed and will not proceed.

    Args:
        canceled: whether the task is canceled or rejected.

    Returns:
        A dict: ``{"canceled", "reason"}``.
    """
    if canceled:
        return {"canceled": True,
                "reason": "task in a terminal canceled/rejected state; it is closed"}
    return {"canceled": False,
            "reason": "task not canceled; it is still open and can proceed"}


def task_submitted_decision(submitted: bool) -> Dict[str, object]:
    """Decide the A2A task-submitted decision.

    Mirrors A2A's task lifecycle: a task in the SUBMITTED state has
    just been received and is queued for processing.

    Args:
        submitted: whether the task is in the submitted state.

    Returns:
        A dict: ``{"submitted", "reason"}``.
    """
    if submitted:
        return {"submitted": True,
                "reason": "task in submitted state; it is received and queued for processing"}
    return {"submitted": False,
            "reason": "task not in submitted state; it is not freshly received"}


def task_completed_decision(completed: bool) -> Dict[str, object]:
    """Decide the A2A task-completed decision.

    Mirrors A2A's task lifecycle: a task in the COMPLETED state has
    finished successfully with its result ready.

    Args:
        completed: whether the task is in the completed state.

    Returns:
        A dict: ``{"completed", "reason"}``.
    """
    if completed:
        return {"completed": True,
                "reason": "task in completed state; it finished successfully with its result"}
    return {"completed": False,
            "reason": "task not completed; its result is not ready"}


def task_failed_decision(failed: bool) -> Dict[str, object]:
    """Decide the A2A task-failed decision.

    Mirrors A2A's task lifecycle: a task in the FAILED state finished
    with an error and its result is not available.

    Args:
        failed: whether the task is in the failed state.

    Returns:
        A dict: ``{"failed", "reason"}``.
    """
    if failed:
        return {"failed": True,
                "reason": "task in failed state; it finished with an error"}
    return {"failed": False,
            "reason": "task not failed; it did not finish with an error"}


def auth_status_decision(authenticated: bool) -> Dict[str, object]:
    """Decide the auth_status_decision decision.

Mirrors A2A's authenticated user: the User reports whether it is
authenticated.

    Args:
        authenticated: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if authenticated:
        return {"authenticated": True,
                "reason": "User reports authenticated"}
    return {"authenticated": False,
            "reason": "User reports not authenticated"}



def user_name_decision(named: bool) -> Dict[str, object]:
    """Decide the user_name_decision decision.

Mirrors A2A's authenticated user: the User exposes a user name.

    Args:
        named: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if named:
        return {"named": True,
                "reason": "User exposes a non-empty user_name"}
    return {"named": False,
            "reason": "User exposes an empty user_name"}



def unauth_user_decision(fallback: bool) -> Dict[str, object]:
    """Decide the unauth_user_decision decision.

Mirrors A2A's UnauthenticatedUser: used when no user is authenticated
in the request.

    Args:
        fallback: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if fallback:
        return {"fallback": True,
                "reason": "UnauthenticatedUser used when no user is authenticated"}
    return {"fallback": False,
            "reason": "an authenticated User is supplied"}


def task_rejected_decision(rejected: bool) -> Dict[str, object]:
    """Decide the task_rejected_decision decision.

Mirrors A2A's task states: a task can reach the REJECTED state.

    Args:
        rejected: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if rejected:
        return {"rejected": True,
                "reason": "TaskState.REJECTED marks the task as rejected"}
    return {"rejected": False,
            "reason": "task not in the REJECTED state"}



def message_part_decision(kind: str) -> Dict[str, object]:
    """Decide the message_part_decision decision.

Mirrors A2A's messages: a Part carries text, raw bytes, a URL or
data.

    Args:
        kind: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    choices = {
        "text": "Part carries text",
        "raw": "Part carries raw bytes",
        "url": "Part carries a URL",
        "data": "Part carries structured data",
    }
    key = kind.strip().lower()
    return {"kind": key,
            "reason": choices.get(key, "unrecognised part kind; no part type matched")}



def agent_skill_decision(offered: bool) -> Dict[str, object]:
    """Decide the agent_skill_decision decision.

Mirrors A2A's agent card: an AgentSkill describes a skill the agent
offers.

    Args:
        offered: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if offered:
        return {"offered": True,
                "reason": "AgentSkill describes a skill the agent offers"}
    return {"offered": False,
            "reason": "no agent skill offered on the agent card"}


# --- review -------------------------------------------------------------

@dataclass(frozen=True)
class A2AReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_a2a_code(text: str) -> A2AReview:
    """Review an A2A concern or snippet deterministically."""
    area = classify_pattern_area(text)
    anti = tuple(detect_anti_pattern(text))
    return A2AReview(area=area, anti_patterns=anti, idiom=select_idiom(area))


def format_review(review: A2AReview) -> str:
    """Render an A2AReview as a short deterministic report."""
    lines = [f"A2A review — area: {review.area}"]
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
