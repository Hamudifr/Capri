"""OpenHands patterns core (S763).

Deterministic, stdlib-only model of All-Hands-AI/OpenHands (Agent Canvas)
control-center orchestration: backend/runtime selection, the conversation
model, scheduled/event automations, ACP agent selection, sandbox/security,
and per-backend agent/model profiles. The adoptable deterministic core is
the **classification, idiom selection, anti-pattern detection, review, and
executable distillation** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(text)`` -> documented
  anti-patterns (backend_unselected, sandbox_unscoped, secret_exposed,
  automation_unguarded, agent_unconfigured, conversation_unbounded);
* ``BACKEND_KINDS`` / ``backend_kind(semantics)`` -> the backend/runtime a
  deployment implies (local, cloud, docker, vm);
* ``TRIGGER_KINDS`` / ``trigger_kind(semantics)`` -> the automation trigger
  a scheduling need implies (cron, event, webhook, manual);
* ``AGENT_KINDS`` / ``agent_kind(semantics)`` -> the agent type a
  conversation implies (default, plan, acp);
* ``CONVERSATION_STATUSES`` / ``conversation_status(semantics)`` -> the
  lifecycle state a conversation is in;
* ``sandbox_policy(semantics)`` -> the sandbox/isolation policy;
* ``automation_decision(trigger, schedule, enabled)`` -> the automation
  run decision;
* ``OpenHandsReview`` / ``review_openhands_code(text)`` -> a deterministic
  review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

__all__ = [
    "AREA_BACKEND", "AREA_CONVERSATION", "AREA_AUTOMATION", "AREA_AGENT",
    "AREA_SANDBOX", "AREA_PROFILE",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "BACKEND_KINDS", "TRIGGER_KINDS", "AGENT_KINDS", "CONVERSATION_STATUSES",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "backend_kind", "trigger_kind", "agent_kind", "conversation_status",
    "sandbox_policy", "automation_decision",
    "trigger_validation", "sandbox_trust_decision", "repo_ref_valid",
    "backend_kind_decision", "backend_auth_decision", "backend_selection_decision",
    "sandbox_status_decision", "message_role_decision", "message_content_decision",
    "agent_server_decision", "automation_backend_decision",
    "conversation_trigger_decision", "execution_status_decision", "plugin_conversation_decision",
    "OpenHandsReview", "review_openhands_code", "format_review",
    "backend_resolution_decision",
    "acp_provider_decision",
    "webhook_trigger_decision",
    "plugin_spec_decision",
    "hook_matcher_decision",
    "runtime_metrics_decision",
]

AREA_BACKEND = "backend"
AREA_CONVERSATION = "conversation"
AREA_AUTOMATION = "automation"
AREA_AGENT = "agent"
AREA_SANDBOX = "sandbox"
AREA_PROFILE = "profile"

PATTERN_AREAS: Dict[str, str] = {
    AREA_BACKEND: 'Backend: select the runtime backend (local, docker, vm, cloud) and switch between them',
    AREA_CONVERSATION: 'Conversation: model the agent conversation lifecycle, agent type, and sandbox status',
    AREA_AUTOMATION: 'Automation: define scheduled (cron) or event (webhook) triggers for agent runs',
    AREA_AGENT: 'Agent: select the agent type (default, plan, or an ACP agent) to drive the conversation',
    AREA_SANDBOX: 'Sandbox: choose the isolation policy (docker, vm, host) and scope the workspace',
    AREA_PROFILE: 'Profile: configure the per-backend agent/model profile and its secrets',
}

IDIOMS: Dict[str, str] = {
    AREA_BACKEND: 'Pick the backend that matches the runtime, and make backend selection explicit and switchable',
    AREA_CONVERSATION: 'Model the conversation lifecycle with an explicit agent type and sandbox status',
    AREA_AUTOMATION: 'Drive agent runs with an explicit trigger (cron or event) and an enable guard',
    AREA_AGENT: 'Select the agent type for the task and store the choice per backend',
    AREA_SANDBOX: 'Isolate the agent in a sandbox and scope the workspace to the task',
    AREA_PROFILE: 'Keep the agent/model profile and its secrets scoped per backend',
}

BACKEND_KINDS: Dict[str, str] = {
    "local": 'Run the agent on the local machine with direct filesystem access',
    "docker": 'Run the agent in a Docker container for isolated sandbox execution',
    "vm": 'Run the agent on a dedicated virtual machine for always-on execution',
    "cloud": 'Run the agent on hosted cloud infrastructure',
}

TRIGGER_KINDS: Dict[str, str] = {
    "cron": 'Run on a recurring schedule (cron expression)',
    "event": 'Run in response to an event (webhook) from an external service',
    "webhook": 'Run when a webhook is received from an integration',
    "manual": 'Run only when triggered manually by a user',
}

AGENT_KINDS: Dict[str, str] = {
    "default": 'The standard OpenHands agent that reasons and acts end-to-end',
    "plan": 'A planning agent that decomposes a task before execution',
    "acp": 'An external ACP agent (Claude Code, Codex, Gemini, Pi, OpenCode) driven over JSON-RPC',
}

CONVERSATION_STATUSES: Dict[str, str] = {
    "running": 'The conversation is actively executing agent turns',
    "finished": 'The conversation has completed its task',
    "paused": 'The conversation is paused but preserved for resumption',
    "error": 'The conversation has stopped with an error',
}

# The anti-patterns: name -> (affirmation that fires it, guard that suppresses it).
_ANTI_DEFS: Dict[str, Tuple[Tuple[str, ...], Tuple[str, ...]]] = {'backend_unselected': {'affirm': ('running an agent without a selected backend', 'no backend selected', 'backend not chosen', 'without a backend'), 'guard': ('a backend is selected', 'backend selected', 'backend explicitly chosen')}, 'sandbox_unscoped': {'affirm': ('running with host filesystem access and no sandbox scoping', 'no sandbox isolation', 'unscoped workspace access', 'host access without a sandbox'), 'guard': ('sandbox isolation enabled', 'workspace scoped to the task', 'docker sandbox mode')}, 'secret_exposed': {'affirm': ('exposing credentials outside the configured backend', 'credentials exposed in the workspace', 'secrets in the conversation payload', 'api key written to the workspace'), 'guard': ('secrets scoped to the backend', 'credentials held by the server', 'secrets referenced, not stored')}, 'automation_unguarded': {'affirm': ('an automation without a trigger or an enable guard', 'automation with no trigger', 'automation always runs without a guard', 'no schedule or event for the automation'), 'guard': ('the automation has a trigger', 'automation gated by a trigger', 'enable guard on the automation')}, 'agent_unconfigured': {'affirm': ('an ACP agent without a configured command or provider', 'acp agent with no command', 'agent not configured with a provider', 'missing agent provider configuration'), 'guard': ('the agent command is configured', 'provider configured for the agent', 'agent configured per backend')}, 'conversation_unbounded': {'affirm': ('a conversation without sandbox or workspace scoping', 'conversation with no workspace scope', 'unbounded conversation access', 'conversation without isolation'), 'guard': ('the conversation is scoped', 'workspace bound to the conversation', 'conversation isolated in a sandbox')}}

ANTI_PATTERNS: Dict[str, str] = {
    "backend_unselected": 'Running an agent without a selected backend',
    "sandbox_unscoped": 'Running with host filesystem access and no sandbox scoping',
    "secret_exposed": 'Exposing credentials outside the configured backend',
    "automation_unguarded": 'An automation without a trigger or an enable guard',
    "agent_unconfigured": 'An ACP agent without a configured command or provider',
    "conversation_unbounded": 'A conversation without sandbox or workspace scoping',
}


def classify_pattern_area(text: str) -> str:
    """Classify a concern into one of the six OpenHands control-center areas."""
    t = text.lower()
    # Ordered most-specific-first: automation/conversation/sandbox/profile/
    # agent before the generic "backend" check, so a concern that mentions
    # "agent ... backend" classifies by its specific area.
    if any(k in t for k in ("automation", "cron", "schedule", "webhook", "event trigger", "scheduled run")):
        return AREA_AUTOMATION
    if any(k in t for k in ("conversation", "sandbox status", "conversation lifecycle")):
        return AREA_CONVERSATION
    if any(k in t for k in ("sandbox", "isolation", "workspace scope", "docker mode", "host access")):
        return AREA_SANDBOX
    if any(k in t for k in ("profile", "model profile", "llm profile", "agent profile", "secrets", "credentials")):
        return AREA_PROFILE
    if any(k in t for k in ("agent", "acp", "claude code", "codex", "gemini", "agent type", "which agent")):
        return AREA_AGENT
    if any(k in t for k in ("backend", "runtime", "local mode", "cloud mode", "switch backend", "docker backend")):
        return AREA_BACKEND
    return AREA_BACKEND


def select_idiom(area: str) -> str:
    """Return the recommended technique idiom for an area."""
    return IDIOMS.get(area, IDIOMS[AREA_BACKEND])


def detect_anti_pattern(text: str) -> List[str]:
    """Return the anti-patterns affirmed by text (empty when none or guarded)."""
    t = text.lower()
    found: List[str] = []
    for name, defs in _ANTI_DEFS.items():
        fires = defs["affirm"]
        guards = defs["guard"]
        if any(f.lower() in t for f in fires) and not any(g.lower() in t for g in guards):
            found.append(name)
    return found


def backend_kind(semantics: str) -> str:
    """Return the backend/runtime a deployment description implies."""
    t = semantics.lower()
    if any(k in t for k in ("docker", "container", "sandboxed container")):
        return "docker"
    if any(k in t for k in ("cloud", "hosted", "openhands cloud", "cloud infrastructure")):
        return "cloud"
    if any(k in t for k in ("vm", "virtual machine", "dedicated machine", "mac mini", "server in the cloud")):
        return "vm"
    if any(k in t for k in ("local", "on your machine", "laptop", "host filesystem", "local stack")):
        return "local"
    return "local"


def trigger_kind(semantics: str) -> str:
    """Return the automation trigger a scheduling need implies."""
    t = semantics.lower()
    if any(k in t for k in ("cron", "recurring schedule", "on a schedule", "daily at", "schedule expression")):
        return "cron"
    if any(k in t for k in ("webhook", "when a webhook is received", "webhook event")):
        return "webhook"
    if any(k in t for k in ("event", "in response to an event", "event trigger", "triggered by an event")):
        return "event"
    if any(k in t for k in ("manual", "on demand", "when the user triggers", "manually")):
        return "manual"
    return "cron"


def agent_kind(semantics: str) -> str:
    """Return the agent type a conversation description implies."""
    t = semantics.lower()
    if any(k in t for k in ("acp", "claude code", "codex", "gemini", "pi", "opencode", "external agent", "json-rpc")):
        return "acp"
    if any(k in t for k in ("plan", "planning agent", "decompose the task", "plan before execution")):
        return "plan"
    return "default"


def conversation_status(semantics: str) -> str:
    """Return the lifecycle state a conversation description implies."""
    t = semantics.lower()
    if any(k in t for k in ("error", "failed", "stopped with an error", "crashed")):
        return "error"
    if any(k in t for k in ("paused", "suspended", "preserved for later", "halted but kept")):
        return "paused"
    if any(k in t for k in ("finished", "completed", "done", "the task is complete")):
        return "finished"
    if any(k in t for k in ("running", "executing", "actively working", "in progress", "ongoing")):
        return "running"
    return "running"


def sandbox_policy(semantics: str) -> str:
    """Return the sandbox/isolation policy a deployment implies."""
    t = semantics.lower()
    if any(k in t for k in ("docker", "container", "isolated container")):
        return "docker"
    if any(k in t for k in ("vm", "virtual machine", "dedicated machine")):
        return "vm"
    if any(k in t for k in ("host", "direct filesystem", "no isolation", "host access", "trusted environment")):
        return "host"
    return "docker"


def automation_decision(
    trigger: Optional[str],
    schedule: Optional[str] = None,
    enabled: bool = True,
) -> Dict[str, object]:
    """Return the automation run decision.

    Mirrors OpenHands' automation model: an automation needs a trigger
    (cron/event/webhook); a cron trigger needs a schedule; and an enabled
    guard controls whether it runs.

    Args:
        trigger: the trigger kind (cron, event, webhook, manual) or None.
        schedule: the cron schedule (required when trigger is cron).
        enabled: whether the automation is enabled.

    Returns:
        A dict: ``{"should_run", "reason", "trigger", "schedule"}``.
    """
    if not enabled:
        return {"should_run": False, "reason": "automation is disabled", "trigger": trigger, "schedule": schedule}
    if trigger is None:
        return {"should_run": False, "reason": "automation has no trigger", "trigger": None, "schedule": schedule}
    if trigger == "cron" and not schedule:
        return {"should_run": False, "reason": "cron trigger requires a schedule", "trigger": trigger, "schedule": schedule}
    return {"should_run": True, "reason": "trigger and schedule are set", "trigger": trigger, "schedule": schedule}


# --- S767 deepening: trigger, sandbox-trust & repo-ref distillations -----
# Deterministic decision functions grounded in OpenHands' automation,
# sandbox/security, and import source: the trigger-spec contract
# (automation-service.ts buildImportedTrigger), the sandbox/trust
# boundary (architecture.md), and the repository-reference format
# (automation-service.ts buildCreateAutomationRequest).


def trigger_validation(trigger_spec):
    """Validate an automation trigger spec against the OpenHands trigger model.

    Mirrors OpenHands' ``buildImportedTrigger``: an event trigger needs a
    ``source`` and an ``on`` event; a cron trigger needs a ``schedule``
    (timezone defaults to UTC); a webhook trigger needs a ``url`` and a
    ``secret``.

    Args:
        trigger_spec: a dict describing the trigger, with a ``type`` of
            ``"event"``, ``"cron"``, or ``"webhook"`` plus its fields.

    Returns:
        A dict: ``{"valid", "kind", "reason"}``.
    """
    spec = trigger_spec or {}
    kind = str(spec.get("type", "")).lower()
    if not kind:
        return {"valid": False, "kind": "", "reason": "trigger type is not specified"}
    if kind == "event":
        if not spec.get("source") or not spec.get("on"):
            return {"valid": False, "kind": kind,
                    "reason": "event trigger requires a source and an on-event"}
        return {"valid": True, "kind": kind,
                "reason": "event trigger has source and on-event"}
    if kind == "cron":
        if not spec.get("schedule"):
            return {"valid": False, "kind": kind,
                    "reason": "cron trigger requires a schedule"}
        return {"valid": True, "kind": kind,
                "reason": "cron trigger has a schedule (timezone defaults to UTC)"}
    if kind == "webhook":
        if not spec.get("url") or not spec.get("secret"):
            return {"valid": False, "kind": kind,
                    "reason": "webhook trigger requires a url and a secret"}
        return {"valid": True, "kind": kind,
                "reason": "webhook trigger has a url and a secret"}
    return {"valid": False, "kind": kind, "reason": f"unknown trigger type: {kind!r}"}


def sandbox_trust_decision(backend_kind, sandbox_mode=None):
    """Decide whether an agent deployment is sandboxed/isolated.

    Mirrors OpenHands' security boundary (architecture.md): a local backend
    gives the agent host filesystem access and is only safe in a trusted
    environment; a cloud backend runs in a hosted sandbox; a local
    deployment should use Docker sandbox mode for laptop usage.

    Args:
        backend_kind: the backend kind (``"local"``, ``"cloud"``, ...).
        sandbox_mode: the sandbox mode in use (``"docker"``, ``"vm"``, ...).

    Returns:
        A dict: ``{"isolated", "policy", "reason"}``.
    """
    backend = str(backend_kind).lower()
    mode = str(sandbox_mode).lower() if sandbox_mode else ""
    if backend == "cloud":
        return {"isolated": True, "policy": "hosted-sandbox",
                "reason": "cloud backend runs in a hosted sandbox"}
    if mode in ("docker", "vm", "container"):
        return {"isolated": True, "policy": mode,
                "reason": f"local backend isolated via {mode} sandbox mode"}
    if backend == "local":
        return {"isolated": False, "policy": "host",
                "reason": ("local backend gives the agent host filesystem access; "
                           "use only in a trusted environment")}
    return {"isolated": False, "policy": "host",
            "reason": "unclassified backend defaults to host access"}


def repo_ref_valid(repo_url):
    """Validate a repository reference format for automation import.

    Mirrors OpenHands' ``buildCreateAutomationRequest``: a repository
    reference must be a URL with a ``://`` scheme or a ``git@`` SSH prefix.

    Args:
        repo_url: the repository reference string.

    Returns:
        A dict: ``{"valid", "reason"}``.
    """
    ref = str(repo_url or "")
    if not ref:
        return {"valid": False, "reason": "repository reference is empty"}
    if "://" in ref or ref.startswith("git@"):
        return {"valid": True, "reason": "repository reference is a valid URL or SSH ref"}
    return {"valid": False, "reason": "repository reference lacks a :// scheme or git@ prefix"}


def backend_kind_decision(kind: str) -> str:
    """Decide the OpenHands backend kind.

    Mirrors OpenHands' BackendKind: a backend is ``local`` or ``cloud``.

    Args:
        kind: the backend kind description.

    Returns:
        ``"local"`` or ``"cloud"``.
    """
    k = str(kind or "").strip().lower()
    if "cloud" in k or "remote" in k or "hosted" in k:
        return {"backend_kind": "cloud", "reason": "Decide the OpenHands backend kind."}
    return {"backend_kind": "local", "reason": "Decide the OpenHands backend kind."}


def backend_auth_decision(auth: str) -> str:
    """Decide the OpenHands backend auth mode.

    Mirrors OpenHands' BackendAuthMode: a backend authenticates with an
    ``api-key`` or a ``cookie``.

    Args:
        auth: the auth mode description.

    Returns:
        ``"api-key"`` or ``"cookie"``.
    """
    a = str(auth or "").strip().lower()
    if "cookie" in a:
        return {"backend_auth": "cookie", "reason": "Decide the OpenHands backend auth mode."}
    return {"backend_auth": "api-key", "reason": "Decide the OpenHands backend auth mode."}


def backend_selection_decision(selected: bool) -> Dict[str, object]:
    """Decide the OpenHands backend-selection decision.

    Mirrors OpenHands' BackendSelection: the frontend selects a
    backend by backendId and switches between Agent Server instances.

    Args:
        selected: whether a backend is selected.

    Returns:
        A dict: ``{"selected", "reason"}``.
    """
    if selected:
        return {"selected": True,
                "reason": "backend selected by id; the frontend connects to that Agent Server"}
    return {"selected": False,
            "reason": "no backend selected; no Agent Server is connected"}


def sandbox_status_decision(status: str) -> Dict[str, object]:
    """Decide the OpenHands sandbox-status decision.

    Mirrors OpenHands' SandboxStatus: a cloud sandbox has a lifecycle
    status (for example running, paused, stopped).

    Args:
        status: the sandbox status description.

    Returns:
        A dict: ``{"status", "reason"}``.
    """
    s = str(status or "").strip().lower()
    if not s:
        return {"status": "unknown",
                "reason": "no sandbox status; the sandbox lifecycle is not reported"}
    return {"status": s,
            "reason": f"sandbox status {s!r}; the cloud sandbox is in this lifecycle state"}


def message_role_decision(role: str) -> str:
    """Decide the OpenHands message role.

    Mirrors OpenHands' MessageRole: a message is from the ``user``,
    ``system``, ``assistant``, or ``tool``.

    Args:
        role: the message role description.

    Returns:
        One of ``user``, ``system``, ``assistant``, or ``tool``.
    """
    r = str(role or "").strip().lower()
    if r in ("user", "system", "assistant", "tool"):
        return {"message_role": r, "reason": "Decide the OpenHands message role."}
    return {"message_role": "user", "reason": "Decide the OpenHands message role."}


def message_content_decision(content: str) -> str:
    """Decide the OpenHands message-content decision.

    Mirrors OpenHands' MessageContent: message content is text or an
    image (matching the SDK's TextContent and ImageContent formats).

    Args:
        content: the message content description.

    Returns:
        ``"text"`` or ``"image"``.
    """
    c = str(content or "").strip().lower()
    if "image" in c or "png" in c or "jpg" in c:
        return {"message_content": "image", "reason": "Decide the OpenHands message-content decision."}
    return {"message_content": "text", "reason": "Decide the OpenHands message-content decision."}


def agent_server_decision(server: bool) -> Dict[str, object]:
    """Decide the OpenHands agent-server decision.

    Mirrors OpenHands' architecture: the primary backend is the Agent
    Server, which executes agent actions and provides the sandbox.

    Args:
        server: whether the Agent Server is the active backend.

    Returns:
        A dict: ``{"server", "reason"}``.
    """
    if server:
        return {"server": True,
                "reason": "Agent Server is the active backend; it executes actions and provides the sandbox"}
    return {"server": False,
            "reason": "Agent Server is not the active backend; actions are not executed"}


def automation_backend_decision(automation: bool) -> Dict[str, object]:
    """Decide the OpenHands automation-backend decision.

    Mirrors OpenHands' architecture: scheduled or event-triggered
    automations require an automation backend to run without a UI.

    Args:
        automation: whether an automation backend is configured.

    Returns:
        A dict: ``{"automation", "reason"}``.
    """
    if automation:
        return {"automation": True,
                "reason": "automation backend configured; scheduled/event automations can run"}
    return {"automation": False,
            "reason": "no automation backend; scheduled/event automations cannot run"}


def conversation_trigger_decision(trigger: str) -> str:
    """Decide the OpenHands conversation-trigger decision.

    Mirrors OpenHands' ConversationTrigger: a conversation is started
    by a trigger, which selects the initial state and context.

    Args:
        trigger: the conversation trigger description.

    Returns:
        The lowercased trigger, or ``default`` if unspecified.
    """
    t = str(trigger or "").strip().lower()
    return {"conversation_trigger": t if t else "default", "reason": "Decide the OpenHands conversation-trigger decision."}


def execution_status_decision(status: str) -> Dict[str, object]:
    """Decide the OpenHands execution-status decision.

    Mirrors OpenHands' ExecutionStatus: a conversation's execution has
    a status reflecting whether it is running, idle, or done.

    Args:
        status: the execution status description.

    Returns:
        A dict: ``{"status", "reason"}``.
    """
    s = str(status or "").strip().lower()
    if not s:
        return {"status": "unknown",
                "reason": "no execution status; the conversation's state is not reported"}
    return {"status": s,
            "reason": f"execution status {s!r}; the conversation is in this state"}


def plugin_conversation_decision(plugin: bool) -> Dict[str, object]:
    """Decide the OpenHands plugin-conversation decision.

    Mirrors OpenHands' plugin spec: plugins can start conversations via
    a plugin-specific conversation-start specification.

    Args:
        plugin: whether the conversation is started via a plugin.

    Returns:
        A dict: ``{"plugin", "reason"}``.
    """
    if plugin:
        return {"plugin": True,
                "reason": "conversation started via a plugin; it uses the plugin spec"}
    return {"plugin": False,
            "reason": "conversation not started via a plugin; it uses a standard trigger"}


def backend_resolution_decision(resolved: bool) -> Dict[str, object]:
    """Decide the backend_resolution_decision decision.

Mirrors OpenHands' backend types: ``ResolvedActiveBackend`` resolves the
active backend selection.

    Args:
        resolved: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if resolved:
        return {"resolved": True,
                "reason": "ResolvedActiveBackend resolves the active backend selection"}
    return {"resolved": False,
            "reason": "no active backend resolved; selection is pending"}



def acp_provider_decision(provider: str) -> Dict[str, object]:
    """Decide the acp_provider_decision decision.

Mirrors OpenHands' ACP agents: several providers are supported.

    Args:
        provider: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    choices = {
        "claude": "Claude ACP provider",
        "codex": "Codex ACP provider",
        "gemini": "Gemini ACP provider",
    }
    key = provider.strip().lower()
    return {"provider": key,
            "reason": choices.get(key, "unrecognised ACP provider; custom server path")}



def webhook_trigger_decision(webhook: bool) -> Dict[str, object]:
    """Decide the webhook_trigger_decision decision.

Mirrors OpenHands' automation service: a CustomWebhook automation is
created via the automation service.

    Args:
        webhook: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if webhook:
        return {"webhook": True,
                "reason": "CustomWebhook automation created via the automation service"}
    return {"webhook": False,
            "reason": "automation uses a prompt, plugin or custom target, not a webhook"}



def plugin_spec_decision(specified: bool) -> Dict[str, object]:
    """Decide the plugin_spec_decision decision.

Mirrors OpenHands' conversation types: a PluginSpec describes an
installed plugin.

    Args:
        specified: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if specified:
        return {"specified": True,
                "reason": "PluginSpec describes an installed plugin"}
    return {"specified": False,
            "reason": "no plugin spec; plugin not described"}



def hook_matcher_decision(matched: bool) -> Dict[str, object]:
    """Decide the hook_matcher_decision decision.

Mirrors OpenHands' conversation types: HookDefinition and
HookMatcher wire hooks to events.

    Args:
        matched: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if matched:
        return {"matched": True,
                "reason": "HookDefinition/HookMatcher wire hooks to events"}
    return {"matched": False,
            "reason": "no hook matcher; hooks not wired to events"}



def runtime_metrics_decision(snapshotted: bool) -> Dict[str, object]:
    """Decide the runtime_metrics_decision decision.

Mirrors OpenHands' conversation types: RuntimeMetrics snapshots
runtime stats.

    Args:
        snapshotted: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if snapshotted:
        return {"snapshotted": True,
                "reason": "RuntimeMetrics snapshots runtime stats"}
    return {"snapshotted": False,
            "reason": "runtime metrics not snapshotted"}



@dataclass(frozen=True)
class OpenHandsReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_openhands_code(text: str) -> OpenHandsReview:
    """Produce a deterministic review of an OpenHands control-center concern."""
    return OpenHandsReview(
        area=classify_pattern_area(text),
        anti_patterns=tuple(detect_anti_pattern(text)),
        idiom=select_idiom(classify_pattern_area(text)),
    )


def format_review(review: OpenHandsReview) -> str:
    """Render an OpenHands review as a human-readable string."""
    lines = [
        "OpenHands Review",
        f"  area: {review.area}",
        f"  idiom: {review.idiom}",
    ]
    if review.anti_patterns:
        lines.append(f"  anti-patterns: {', '.join(review.anti_patterns)}")
    else:
        lines.append("  anti-patterns: none")
    return "\n".join(lines)
