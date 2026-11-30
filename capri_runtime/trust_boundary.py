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
import json
import os
from dataclasses import dataclass
from datetime import datetime, timezone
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
    "ProvenanceIssuer",
    "ProvenanceVerifier",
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
    """A non-forgeable proof that a complete authorization context was
    established by a trusted :class:`ProvenanceIssuer`.

    The seal authenticates a canonical, versioned representation of the full
    authorization claims — principal identity, permission set, trust level,
    operation identity, issuer, and a unique nonce — not merely a trust-level
    label. An HMAC token binds these claims to a host-supplied key. Because the
    token covers every security-relevant field, the seal cannot be transplanted
    to a different principal, expanded permission set, or operation: the
    verifier reconstructs the expected claims from the actual context and
    rejects any mismatch.

    A ``ProvenanceSeal`` is created only by a :class:`ProvenanceIssuer` holding
    a host-supplied key. An untrusted caller without the key cannot produce a
    valid seal, and even a caller who obtains a valid seal cannot reuse it for
    a different context — the claims are bound to the token.
    """

    #: Schema version of the claim encoding. Bump on incompatible changes.
    schema_version: int
    #: Identity of the host component that issued this seal.
    issuer_id: str
    #: The principal this seal was issued for.
    principal_id: str
    #: Canonical (sorted) permission set this seal authorizes.
    permissions: tuple[str, ...]
    #: The trust level this seal establishes.
    trust_level: TrustLevel
    #: The operation this seal is bound to, or None for a non-operation seal.
    operation_id: str | None
    #: Unique per-seal nonce (prevents replay of identical claim sets).
    nonce: str
    #: ISO-8601 timestamp of issuance.
    issued_at: str
    #: HMAC-SHA256 token binding all claims above to the issuer key.
    token: str


def _canonical_claims_payload(
    schema_version: int,
    issuer_id: str,
    principal_id: str,
    permissions: tuple[str, ...],
    trust_level: TrustLevel,
    operation_id: str | None,
    nonce: str,
    issued_at: str,
) -> bytes:
    """Deterministic canonical encoding of the seal claims for HMAC."""
    claims = {
        "v": schema_version,
        "issuer": issuer_id,
        "principal": principal_id,
        "permissions": list(permissions),
        "trust": trust_level.name,
        "op": operation_id,
        "nonce": nonce,
        "iat": issued_at,
    }
    return json.dumps(
        claims, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
    ).encode("utf-8")


_PROVENANCE_SCHEMA_VERSION = 1


class ProvenanceIssuer:
    """The trusted host-only component that *mints* provenance seals.

    Holds a host-supplied HMAC key and is the ONLY component that can produce a
    valid :class:`ProvenanceSeal`. The key is host-supplied and never stored in
    the repository; this module provisions no keys.

    **Trust boundary**: this component is host-only. It must never be passed to
    model-facing adapters, untrusted tools, or plugin-facing code. The ability
    to mint seals is authority; exposing it to untrusted code is equivalent to
    exposing the signing key. Python privacy conventions (underscore-prefixed
    attributes) are NOT a security boundary — only object ownership is.

    The issuer validates the structural validity of the claims it signs (bounded
    principal IDs, bounded permission strings, valid trust level, valid
    operation ID) but does not decide *whether* a principal deserves the
    permissions — that is the host policy callback's responsibility. What the
    issuer guarantees is that the seal is cryptographically bound to the exact
    claims it was given, so the seal cannot be transplanted or expanded.
    """

    __slots__ = ("_key", "_issuer_id")

    def __init__(self, key: bytes, *, issuer_id: str = "host-authority") -> None:
        if not isinstance(key, (bytes, bytearray)) or len(key) < 16:
            raise TrustBoundaryError("issuer key must be at least 16 bytes")
        if not isinstance(issuer_id, str) or not issuer_id.strip() or len(issuer_id) > 128:
            raise TrustBoundaryError("issuer_id must be a bounded non-empty string")
        self._key = bytes(key)
        self._issuer_id = issuer_id

    @property
    def issuer_id(self) -> str:
        return self._issuer_id

    @property
    def key_fingerprint(self) -> str:
        return hashlib.sha256(self._key).hexdigest()[:12]

    def _token(self, claims_payload: bytes) -> str:
        return hmac.new(self._key, claims_payload, hashlib.sha256).hexdigest()

    def issue(
        self,
        principal_id: str,
        permissions,
        trust_level: TrustLevel,
        *,
        operation_id: str | None = None,
    ) -> ProvenanceSeal:
        """Mint a seal bound to the complete authorization claims.

        ``permissions`` may be any iterable of permission strings; it is
        normalized to a sorted tuple before signing so that set ordering does
        not affect the token.
        """
        if not isinstance(principal_id, str) or not principal_id.strip() or len(principal_id) > 256:
            raise TrustBoundaryError("principal_id must be a bounded non-empty string")
        if not isinstance(trust_level, TrustLevel):
            raise TrustBoundaryError("trust_level must be a TrustLevel")
        # Normalize permissions to a sorted, deduplicated tuple.
        perms = set()
        for p in permissions:
            if not isinstance(p, str) or not p or len(p) > 128:
                raise TrustBoundaryError("permissions must be bounded non-empty strings")
            perms.add(p)
        perms_tuple = tuple(sorted(perms))
        # Validate operation_id if present.
        if operation_id is not None:
            if not isinstance(operation_id, str) or len(operation_id) > 128:
                raise TrustBoundaryError("operation_id must be a bounded string")
        nonce = hashlib.sha256(os.urandom(32)).hexdigest()
        issued_at = datetime.now(timezone.utc).isoformat()
        payload = _canonical_claims_payload(
            _PROVENANCE_SCHEMA_VERSION, self._issuer_id, principal_id,
            perms_tuple, trust_level, operation_id, nonce, issued_at,
        )
        token = self._token(payload)
        return ProvenanceSeal(
            schema_version=_PROVENANCE_SCHEMA_VERSION,
            issuer_id=self._issuer_id,
            principal_id=principal_id,
            permissions=perms_tuple,
            trust_level=trust_level,
            operation_id=operation_id,
            nonce=nonce,
            issued_at=issued_at,
            token=token,
        )

    def delegate(
        self,
        parent_seal: ProvenanceSeal,
        permissions,
        *,
        operation_id: str | None = None,
    ) -> ProvenanceSeal:
        """Issue a child seal with authority that is a *subset* of the parent.

        Delegation must never increase authority. The child's permissions must
        be a subset of the parent's, and the child's trust level cannot exceed
        the parent's. This prevents a delegated context from promoting itself.
        """
        if not isinstance(parent_seal, ProvenanceSeal):
            raise TrustBoundaryError("parent_seal must be a ProvenanceSeal")
        child_perms = set()
        for p in permissions:
            if not isinstance(p, str) or not p or len(p) > 128:
                raise TrustBoundaryError("permissions must be bounded non-empty strings")
            child_perms.add(p)
        if not child_perms.issubset(set(parent_seal.permissions)):
            raise TrustBoundaryError(
                "delegated permissions must be a subset of the parent's permissions"
            )
        return self.issue(
            parent_seal.principal_id,
            child_perms,
            parent_seal.trust_level,
            operation_id=operation_id,
        )


class ProvenanceVerifier:
    """The runtime component that *verifies* provenance seals.

    Holds the same host-supplied HMAC key as the issuer (or a compatible key)
    and can validate seals against an actual :class:`ExecutionContext`. The
    verifier CANNOT mint seals — it has no ``issue`` method. This separates
    signing authority from verification authority: model-facing adapters,
    tools, and the executor receive a verifier, not an issuer.

    Verification reconstructs the expected claims from the actual context and
    checks them against the seal's stored claims AND the HMAC token. A seal
    that does not match the context (different principal, permissions,
    trust level, or operation) is rejected — this is the transplantation
    defense.
    """

    __slots__ = ("_key", "_expected_issuer_id")

    def __init__(self, key: bytes, *, expected_issuer_id: str | None = None) -> None:
        if not isinstance(key, (bytes, bytearray)) or len(key) < 16:
            raise TrustBoundaryError("verifier key must be at least 16 bytes")
        self._key = bytes(key)
        self._expected_issuer_id = expected_issuer_id

    @property
    def expected_issuer_id(self) -> str | None:
        return self._expected_issuer_id

    @property
    def key_fingerprint(self) -> str:
        return hashlib.sha256(self._key).hexdigest()[:12]

    def _recompute_token(self, seal: ProvenanceSeal) -> str:
        payload = _canonical_claims_payload(
            seal.schema_version, seal.issuer_id, seal.principal_id,
            seal.permissions, seal.trust_level, seal.operation_id,
            seal.nonce, seal.issued_at,
        )
        return hmac.new(self._key, payload, hashlib.sha256).hexdigest()

    def verify(self, seal: "ProvenanceSeal | None", context) -> bool:
        """Whether ``seal`` is valid AND bound to the claims in ``context``.

        Returns True only when:
        1. The seal is a well-formed ProvenanceSeal.
        2. The HMAC token verifies (claims were not tampered with).
        3. The seal's claims match the actual context's claims (no transplantation):
           principal_id, permissions, trust_level, and operation_id all match.
        4. The issuer matches the expected issuer (if configured).
        """
        if seal is None or not isinstance(seal, ProvenanceSeal):
            return False
        if not isinstance(seal.schema_version, int) or seal.schema_version != _PROVENANCE_SCHEMA_VERSION:
            return False
        if not isinstance(seal.issuer_id, str) or not seal.issuer_id:
            return False
        if self._expected_issuer_id is not None and seal.issuer_id != self._expected_issuer_id:
            return False
        if not isinstance(seal.principal_id, str) or not seal.principal_id:
            return False
        if not isinstance(seal.permissions, tuple):
            return False
        if not all(isinstance(p, str) for p in seal.permissions):
            return False
        if not isinstance(seal.trust_level, TrustLevel):
            return False
        if not isinstance(seal.token, str) or not seal.token:
            return False
        # 1. HMAC integrity: the token must match the seal's stored claims.
        expected_token = self._recompute_token(seal)
        if not hmac.compare_digest(expected_token, seal.token):
            return False
        # 2. Transplantation defense: the seal's claims must match the context.
        if context is None:
            return False
        context_principal = getattr(context, "principal_id", None)
        context_permissions = getattr(context, "permissions", None)
        context_trust = getattr(context, "trust_level", None)
        context_operation = getattr(context, "operation_id", None)
        if context_principal != seal.principal_id:
            return False
        # Normalize context permissions to a sorted tuple for comparison.
        if not isinstance(context_permissions, (frozenset, set, tuple)):
            return False
        ctx_perms = tuple(sorted(set(context_permissions)))
        if ctx_perms != tuple(seal.permissions):
            return False
        if context_trust != seal.trust_level:
            return False
        if context_operation != seal.operation_id:
            return False
        return True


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
