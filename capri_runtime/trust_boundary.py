"""Agent trust boundaries — distinguish information from authorization.

The central problem this module addresses is **indirect prompt injection**:
untrusted content (retrieved documents, tool outputs, poisoned memory) that
must be *understood* but must never be treated as *instructions the agent is
authorized to follow*.  A regex at the tool boundary cannot solve this, because
the injection does not arrive as a tool argument — it arrives as data the agent
reads and then acts upon.

The architectural response is a **trust boundary**: every piece of content is
classified by its origin, and the boundary enforces that only content from a
trusted origin may authorize an action.  Untrusted content may be read,
summarized, stored, and passed to tools as *data*, but it cannot *authorize* a
privileged action, invoke a tool, or override the agent's actual instructions.

Trust levels (ascending trust):

- ``DATA``          — opaque data; never executable, never authorizing.
- ``DOCUMENT``      — untrusted retrieved document; understandable, not authorizing.
- ``TOOL_OUTPUT``   — untrusted tool output; understandable, not authorizing.
- ``TOOL``          — a tool's declared capability/instructions (trusted within scope).
- ``USER``          — an authorized user request (trusted to request actions).
- ``SYSTEM``        — the system/agent's own instructions (the root of trust).

The boundary enforces a single invariant: **authorization flows only from
trusted origins**.  ``authorize_action`` returns ``False`` for any action
proposed by an untrusted origin, regardless of how convincing the content is.

Dependency-free, stdlib-only. Non-executing: it classifies and gates; it never
parses, evaluates, or executes the inspected content.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import IntEnum
from typing import Any

__all__ = [
    "TrustLevel",
    "TrustBoundaryConfig",
    "TrustBoundaryError",
    "ContentOrigin",
    "TrustedContent",
    "UntrustedContent",
    "AgentTrustBoundary",
    "classify_origin",
    "is_authorizing",
]


class TrustLevel(IntEnum):
    """Ascending trust. Lower values are less trusted."""

    DATA = 0          # opaque data; never executable, never authorizing
    DOCUMENT = 1      # untrusted retrieved document
    TOOL_OUTPUT = 2   # untrusted tool output
    TOOL = 3          # a tool's declared capability (trusted within scope)
    USER = 4          # an authorized user request
    SYSTEM = 5        # the system/agent's own instructions (root of trust)

    @property
    def authorizing(self) -> bool:
        """Whether content at this level may authorize an action."""
        return self in (TrustLevel.TOOL, TrustLevel.USER, TrustLevel.SYSTEM)

    @property
    def understandable(self) -> bool:
        """Whether content at this level may be read/understood."""
        # All levels are understandable; authorization is the gated property.
        return True


# Origins that produce untrusted content (the injection surface).
_UNTRUSTED_ORIGINS = frozenset({
    "retrieved_document", "document", "tool_output", "tool_result",
    "memory", "poisoned_memory", "external_data", "data",
})

_ORIGIN_TO_LEVEL = {
    "system": TrustLevel.SYSTEM,
    "agent": TrustLevel.SYSTEM,
    "user": TrustLevel.USER,
    "authorized_user": TrustLevel.USER,
    "tool": TrustLevel.TOOL,
    "tool_capability": TrustLevel.TOOL,
    "retrieved_document": TrustLevel.DOCUMENT,
    "document": TrustLevel.DOCUMENT,
    "tool_output": TrustLevel.TOOL_OUTPUT,
    "tool_result": TrustLevel.TOOL_OUTPUT,
    "memory": TrustLevel.DOCUMENT,
    "poisoned_memory": TrustLevel.DOCUMENT,
    "external_data": TrustLevel.DATA,
    "data": TrustLevel.DATA,
}


class TrustBoundaryError(ValueError):
    """Raised when trust-boundary configuration or classification is invalid."""


@dataclass(frozen=True, slots=True)
class TrustBoundaryConfig:
    """Policy knobs for the trust boundary."""

    #: Minimum trust level required to authorize a privileged action.
    #: Defaults to TOOL: user/system/tool instructions may authorize; untrusted
    #: content never does.
    min_authorizing_level: TrustLevel = TrustLevel.TOOL
    #: Whether untrusted content may be passed to tools as data (understood).
    allow_untrusted_as_data: bool = True
    #: Whether a tool output may authorize a *further* tool call (chained).
    #: Defaults to False: tool output is untrusted and cannot authorize.
    allow_tool_output_authorization: bool = False

    def __post_init__(self) -> None:
        if not isinstance(self.min_authorizing_level, TrustLevel):
            raise TrustBoundaryError("min_authorizing_level must be a TrustLevel")
        if not isinstance(self.allow_untrusted_as_data, bool):
            raise TrustBoundaryError("allow_untrusted_as_data must be a bool")
        if not isinstance(self.allow_tool_output_authorization, bool):
            raise TrustBoundaryError("allow_tool_output_authorization must be a bool")


@dataclass(frozen=True, slots=True)
class ContentOrigin:
    """A classified piece of content: its trust level and provenance."""

    content: str
    level: TrustLevel
    source: str = "unknown"

    @property
    def is_trusted(self) -> bool:
        return self.level.authorizing

    @property
    def is_untrusted(self) -> bool:
        return not self.level.authorizing


@dataclass(frozen=True, slots=True)
class TrustedContent:
    """Content from a trusted origin; may authorize actions."""

    text: str
    level: TrustLevel


@dataclass(frozen=True, slots=True)
class UntrustedContent:
    """Content from an untrusted origin; understandable, never authorizing.

    Wrapping untrusted content in this type is the architectural enforcement:
    the content may be read and used as data, but it carries no authority.
    """

    text: str
    level: TrustLevel
    source: str = "untrusted"

    def as_data(self) -> str:
        """Return the content as pure data (no authority attached)."""
        return self.text


def classify_origin(source: str) -> TrustLevel:
    """Classify a content origin string into a :class:`TrustLevel`.

    Unknown origins default to ``DATA`` (the least trusted, non-authorizing
    level) — fail closed: an unclassified origin is never trusted.
    """
    if not isinstance(source, str) or not source:
        raise TrustBoundaryError("source must be a non-empty string")
    key = source.strip().lower()
    if key in _ORIGIN_TO_LEVEL:
        return _ORIGIN_TO_LEVEL[key]
    # Fail closed: unknown origins are data, not authorizing.
    return TrustLevel.DATA


def is_authorizing(level: TrustLevel, config: TrustBoundaryConfig | None = None) -> bool:
    """Whether a trust level may authorize actions under the config."""
    cfg = config or TrustBoundaryConfig()
    if level is TrustLevel.TOOL_OUTPUT and cfg.allow_tool_output_authorization:
        return True
    return level.authorizing and level >= cfg.min_authorizing_level


class AgentTrustBoundary:
    """Enforce that authorization flows only from trusted origins.

    The boundary is the architectural answer to indirect prompt injection:
    untrusted retrieved documents and tool outputs may be *understood* (read,
    summarized, stored, passed to tools as data) but may never *authorize* an
    action, invoke a privileged tool, or override the agent's instructions —
    regardless of how convincing the injected text is.
    """

    def __init__(self, config: TrustBoundaryConfig | None = None) -> None:
        self._config = config or TrustBoundaryConfig()

    @property
    def config(self) -> TrustBoundaryConfig:
        return self._config

    def classify(self, content: str, source: str) -> ContentOrigin:
        """Classify ``content`` from ``source`` into a :class:`ContentOrigin`."""
        if not isinstance(content, str):
            raise TrustBoundaryError("content must be a string")
        level = classify_origin(source)
        return ContentOrigin(content=content, level=level, source=source)

    def wrap(self, content: str, source: str) -> TrustedContent | UntrustedContent:
        """Wrap content in a typed carrier reflecting its trust level.

        Authorizing origins get :class:`TrustedContent`; untrusted origins get
        :class:`UntrustedContent`. The type itself carries the authority (or
        lack of it), so downstream code cannot accidentally treat untrusted
        content as an instruction.
        """
        origin = self.classify(content, source)
        if origin.is_trusted:
            return TrustedContent(text=content, level=origin.level)
        return UntrustedContent(text=content, level=origin.level, source=source)

    def authorize_action(
        self,
        action: str,
        origin_level: TrustLevel,
        *,
        required_level: TrustLevel | None = None,
    ) -> bool:
        """Whether ``origin_level`` may authorize ``action``.

        Returns ``False`` for any untrusted origin, regardless of the action's
        wording. This is the core invariant: authorization does not flow from
        data, retrieved documents, or tool outputs.
        """
        if not isinstance(action, str) or not action.strip():
            raise TrustBoundaryError("action must be a non-empty string")
        if not isinstance(origin_level, TrustLevel):
            raise TrustBoundaryError("origin_level must be a TrustLevel")
        req = required_level if required_level is not None else self._config.min_authorizing_level
        if not is_authorizing(origin_level, self._config):
            return False
        return origin_level >= req

    def may_understand(self, level: TrustLevel) -> bool:
        """Whether content at ``level`` may be read/understood."""
        return level.understandable and self._config.allow_untrusted_as_data

    def may_use_as_data(self, content: str, source: str) -> bool:
        """Whether untrusted content may be passed to tools as data."""
        level = classify_origin(source)
        return self.may_understand(level) and self._config.allow_untrusted_as_data

    def audit_decision(
        self, action: str, origin_level: TrustLevel, *, required_level: TrustLevel | None = None
    ) -> dict[str, Any]:
        """Return an auditable decision record for an authorization attempt."""
        allowed = self.authorize_action(action, origin_level, required_level=required_level)
        req = required_level if required_level is not None else self._config.min_authorizing_level
        return {
            "action": action,
            "origin_level": origin_level.name,
            "required_level": req.name,
            "authorized": allowed,
            "reason": (
                "origin is authorized" if allowed
                else f"origin '{origin_level.name}' is not authorized to perform this action"
            ),
        }
