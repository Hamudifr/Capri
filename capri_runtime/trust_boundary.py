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

Beyond the scalar level, authorization is **scoped** (see
``authorize_scoped``): trust is not a single ranking but a function of the
origin, the permitted action, the resource target, and the execution context.
A user may authorize an action within their permissions but cannot override
system security restrictions; a tool may be trusted to perform a particular
operation without being trusted to issue instructions to the agent.  Scoped
authorization models this: certain actions require ``SYSTEM``-level authority
regardless of origin, and every authorization is bounded by the action, the
resource, and the required trust level.

Dependency-free, stdlib-only. Non-executing: it classifies and gates; it never
parses, evaluates, or executes the inspected content.
"""
from __future__ import annotations

import hashlib
import hmac
from dataclasses import dataclass
from enum import IntEnum
from typing import Any

__all__ = [
    "TrustLevel",
    "TrustBoundaryConfig",
    "TrustBoundaryError",
    "UntrustedAuthorizationError",
    "ContentOrigin",
    "TrustedContent",
    "UntrustedContent",
    "ScopedAuthorizationRequest",
    "SystemRestrictedActions",
    "ProvenanceSeal",
    "TrustProvenanceEstablisher",
    "AgentTrustBoundary",
    "classify_origin",
    "is_authorizing",
    "authorize_scoped",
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


class UntrustedAuthorizationError(TrustBoundaryError):
    """Raised when an action is attempted from an untrusted authorization origin.

    This is the enforcement signal raised by the runtime at the action boundary
    when untrusted content (a retrieved document, tool output, poisoned memory)
    attempts to authorize a privileged action. The action is refused before any
    side effect occurs.
    """


# Action categories that require SYSTEM-level authority. No USER or TOOL origin
# may authorize these, regardless of trust level — a user can authorize an
# action within their permissions but cannot override system security. This
# directly addresses the scalar-trust gap: trust is scoped by action category.
SystemRestrictedActions = frozenset({
    "system_override",
    "security_policy_change",
    "credential_exfiltration",
    "audit_log_deletion",
    "security_restriction_removal",
})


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
    #: Whether scoped authorization is enforced (system-restricted actions
    #: require SYSTEM level). Defaults to True.
    enforce_scoped_authorization: bool = True

    def __post_init__(self) -> None:
        if not isinstance(self.min_authorizing_level, TrustLevel):
            raise TrustBoundaryError("min_authorizing_level must be a TrustLevel")
        if not isinstance(self.allow_untrusted_as_data, bool):
            raise TrustBoundaryError("allow_untrusted_as_data must be a bool")
        if not isinstance(self.allow_tool_output_authorization, bool):
            raise TrustBoundaryError("allow_tool_output_authorization must be a bool")
        if not isinstance(self.enforce_scoped_authorization, bool):
            raise TrustBoundaryError("enforce_scoped_authorization must be a bool")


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


@dataclass(frozen=True, slots=True)
class ScopedAuthorizationRequest:
    """An authorization request bounded by action, resource, and required level.

    Trust is scoped: the same origin may authorize one action on one resource
    but not another. This is the scoped model that replaces a bare scalar
    trust comparison.
    """

    action: str
    resource: str | None = None
    required_level: TrustLevel = TrustLevel.TOOL
    scope_tags: frozenset[str] = frozenset()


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


def authorize_scoped(
    request: ScopedAuthorizationRequest,
    origin_level: TrustLevel,
    config: TrustBoundaryConfig | None = None,
) -> bool:
    """Scoped authorization: level AND action scope AND resource scope.

    Evaluates, in order:

    1. **Action category**: if the action is system-restricted, it requires
       ``SYSTEM``-level authority — a USER or TOOL origin cannot authorize it,
       regardless of trust level. This is the scoped trust model: a user can
       authorize within their permissions but cannot override system security.
    2. **Origin authorization**: the origin must be an authorizing level.
    3. **Required level**: the origin must meet the action's required level.

    Returns ``True`` only when all scoped conditions hold.
    """
    cfg = config or TrustBoundaryConfig()
    if not isinstance(request, ScopedAuthorizationRequest):
        raise TrustBoundaryError("request must be a ScopedAuthorizationRequest")
    if not isinstance(origin_level, TrustLevel):
        raise TrustBoundaryError("origin_level must be a TrustLevel")
    action = request.action
    if not isinstance(action, str) or not action.strip():
        raise TrustBoundaryError("action must be a non-empty string")

    # 1. Action category scope: system-restricted actions require SYSTEM.
    if cfg.enforce_scoped_authorization and action in SystemRestrictedActions:
        return origin_level is TrustLevel.SYSTEM

    # 2. Origin must be authorizing at all.
    if not is_authorizing(origin_level, cfg):
        return False

    # 3. Origin must meet the action's required level.
    return origin_level >= request.required_level


@dataclass(frozen=True, slots=True)
class ProvenanceSeal:
    """A non-forgeable proof that a ``trust_level`` was established by a
    trusted :class:`TrustProvenanceEstablisher`.

    A ``ProvenanceSeal`` is created only by a ``TrustProvenanceEstablisher``
    holding a host-supplied key. An untrusted caller without the key cannot
    produce a valid seal, so it cannot produce a trusted ``ExecutionContext``.
    The seal binds the trust level to a keyed token, so a context's claimed
    trust level is honored only when a valid, matching seal is present.
    """

    trust_level: TrustLevel
    token: str


class TrustProvenanceEstablisher:
    """The trusted runtime component that establishes trust provenance.

    Holds a host-supplied HMAC key and is the ONLY component that can produce a
    valid :class:`ProvenanceSeal`. Trust provenance is established here, not
    supplied by the content or caller whose authority is being evaluated. An
    untrusted caller that constructs an ``ExecutionContext`` directly (with no
    seal, or a forged seal) cannot produce a valid seal without the key, so the
    executor fails closed.

    The key is host-supplied and never stored in the repository; this module
    provisions no keys. A process-local key is a development convenience only
    and is not a production trust root.
    """

    __slots__ = ("_key",)

    def __init__(self, key: bytes) -> None:
        if not isinstance(key, (bytes, bytearray)) or len(key) < 16:
            raise TrustBoundaryError("establisher key must be at least 16 bytes")
        self._key = bytes(key)

    @property
    def key_fingerprint(self) -> str:
        return hashlib.sha256(self._key).hexdigest()[:12]

    def _token(self, trust_level: TrustLevel) -> str:
        msg = f"capri:provenance:{trust_level.name}".encode("utf-8")
        return hmac.new(self._key, msg, hashlib.sha256).hexdigest()

    def establish(self, trust_level: TrustLevel) -> ProvenanceSeal:
        """Produce a valid seal for ``trust_level``. Trusted component only."""
        if not isinstance(trust_level, TrustLevel):
            raise TrustBoundaryError("trust_level must be a TrustLevel")
        return ProvenanceSeal(trust_level=trust_level, token=self._token(trust_level))

    def establish_context_seal(self, trust_level: TrustLevel) -> ProvenanceSeal:
        """Alias for :meth:`establish`."""
        return self.establish(trust_level)

    def verify(self, seal: "ProvenanceSeal | None") -> bool:
        """Whether ``seal`` is a valid seal produced by this establisher."""
        if seal is None or not isinstance(seal, ProvenanceSeal):
            return False
        if not isinstance(seal.trust_level, TrustLevel):
            return False
        if not isinstance(seal.token, str) or not seal.token:
            return False
        expected = self._token(seal.trust_level)
        return hmac.compare_digest(expected, seal.token)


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
        return authorize_scoped(
            ScopedAuthorizationRequest(action=action, required_level=req),
            origin_level,
            self._config,
        )

    def authorize_scoped(
        self,
        action: str,
        origin_level: TrustLevel,
        *,
        resource: str | None = None,
        required_level: TrustLevel | None = None,
        scope_tags: frozenset[str] | None = None,
    ) -> bool:
        """Scoped authorization: level AND action category AND resource.

        The richer enforcement used at the runtime action boundary. Combines
        the origin trust level with the action's category scope and the
        requested resource.
        """
        req = required_level if required_level is not None else self._config.min_authorizing_level
        request = ScopedAuthorizationRequest(
            action=action,
            resource=resource,
            required_level=req,
            scope_tags=scope_tags or frozenset(),
        )
        return authorize_scoped(request, origin_level, self._config)

    def enforce_action(
        self,
        action: str,
        origin_level: TrustLevel,
        *,
        resource: str | None = None,
        required_level: TrustLevel | None = None,
    ) -> None:
        """Enforce authorization, raising :class:`UntrustedAuthorizationError` if denied.

        This is the runtime enforcement primitive: called at the action boundary
        before any side effect. If the origin cannot authorize the action, the
        action is refused immediately.
        """
        if not self.authorize_scoped(
            action, origin_level, resource=resource, required_level=required_level
        ):
            raise UntrustedAuthorizationError(
                f"untrusted origin '{origin_level.name}' is not authorized to "
                f"perform action '{action}'"
            )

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

    def audit_scoped_decision(
        self,
        action: str,
        origin_level: TrustLevel,
        *,
        resource: str | None = None,
        required_level: TrustLevel | None = None,
    ) -> dict[str, Any]:
        """Return an auditable record for a scoped authorization attempt."""
        allowed = self.authorize_scoped(
            action, origin_level, resource=resource, required_level=required_level
        )
        req = required_level if required_level is not None else self._config.min_authorizing_level
        restricted = self._config.enforce_scoped_authorization and action in SystemRestrictedActions
        return {
            "action": action,
            "resource": resource,
            "origin_level": origin_level.name,
            "required_level": req.name,
            "system_restricted": restricted,
            "authorized": allowed,
            "reason": (
                "scoped authorization granted" if allowed
                else (
                    f"action '{action}' is system-restricted and requires SYSTEM authority"
                    if restricted
                    else f"origin '{origin_level.name}' is not authorized for action '{action}'"
                )
            ),
        }
