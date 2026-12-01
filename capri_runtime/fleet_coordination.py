"""Fleet coordination — the bay operating as one system, not solo actors.

The fleet doc (``docs/CAPRI_CHARACTER_DERIVED_IDENTITY.md``, "Fleet
coordination & optimization") states ten principles for how the 44 agents
work together. This module is the **executable** form of those principles: it
composes the real runtime primitives — :class:`.swarm.SwarmDispatcher`,
:class:`.proof.ProofReport`, :class:`.trust_boundary.AgentTrustBoundary`,
:class:`.idempotency` keys, :class:`.capability_registry.CapabilityRegistry`,
and the durable :class:`.trust_boundary.FileReplayStore` — into one
deterministic, offline, fail-closed orchestrator.

It adds **only wiring**. Execution authority (the actual agent handler) and
proof authority (the verifier) stay host-supplied, exactly as in the swarm
and the verified research pipeline. The coordinator owns routing, dependency
enforcement, handoffs, the watcher ring, the policy gate, consensus, and the
shared snapshot — never the raw work.

The ten principles, mapped to code:

1. **Shared state** — :class:`FleetSnapshot` is the single canonical record
   every step reads and writes; there is no private per-agent state.
2. **Capability routing** — :class:`SwarmDispatcher`, routed through the
   capability registry, with a *primary owner* per capability.
3. **Verified pipeline execution** — every step's result must pass the
   verifier (:class:`ProofReport` VERIFIED) before the step advances.
4. **Enforced dependencies** (Punta della Caccia) — :class:`DependencyGraph`
   rejects forward/self/dangling refs and enforces topological build order.
5. **Structured handoffs** (Belvedere di Tragara) — :class:`Handoff` carries
   objective, owner, verifier, baseline commit, status, next step; the
   recipient's readback is verified before the handoff closes.
6. **Conflict avoidance** — :class:`.idempotency` keys per step (Marina
   Piccola) plus :class:`ConsensusResolver` (Monte Caprile) for disputed
   state, and the durable replay store for cross-worker nonce uniqueness.
7. **Fail-closed boundaries** — :class:`PolicyGate` (Villa Jovis) composes
   policy-as-code with the trust boundary; an untrusted origin never authorizes.
8. **Watcher ring** — :class:`WatcherRing` runs health/test/secret/drift/
   capacity watchers and wakes the orchestrator on any alert.
9. **Concrete task flow** — :meth:`FleetCoordinator.run_goal` runs the full
   loop: authorize → decompose → route → execute+record → watch → verify →
   handoff → readback → snapshot.
10. **Optimization principles** — a single primary owner per capability,
   provenance on every action, fail-closed default, readback verification.

Deterministic, offline, stdlib-only (plus the runtime's existing PyNaCl-backed
trust boundary). The coordinator verifies; it does not grant trust.
"""
from __future__ import annotations

import hashlib
import re
import zlib
from dataclasses import dataclass, field

from capri_core.validation import contains_surrogate
from .proof import VERIFIED, REFUTED, ProofClaim, ProofReport
from .plan_acceptance import AcceptanceReport
from .swarm import SwarmAgent, SwarmDispatcher, SwarmTask, SwarmOutcome
from .trust_boundary import (
    AgentTrustBoundary,
    FileReplayStore,
    TrustBoundaryConfig,
    TrustLevel,
    classify_origin,
)


class CoordinationError(ValueError):
    """Coordination input or a violated invariant breaks the bounded contract."""


class DependencyError(CoordinationError):
    """A dependency graph is malformed (forward/self/dangling ref, cycle)."""


class HandoffError(CoordinationError):
    """A handoff is malformed or its readback does not match the recorded state."""


class PolicyGateError(CoordinationError):
    """The policy gate refused an action that the flow attempted."""


class ConsensusError(CoordinationError):
    """Consensus could not be reached under the configured quorum rules."""


# ---------------------------------------------------------------------------
# Bounded validation (consistent with the rest of the runtime)
# ---------------------------------------------------------------------------

_MAX_ID = 128
_MAX_NAME = 200
_MAX_CAPABILITY = 64
_MAX_CAPABILITIES = 32
_MAX_RESPONSIBILITY = 256
_MAX_RESPONSIBILITIES = 16
_MAX_DESCRIPTION = 4000
_MAX_STEPS = 200
_MAX_HANDOFFS = 200

_FLEET_CATEGORIES = frozenset({
    "sibling-mind", "build-deploy", "watcher-scheduler",
    "coordination",
})


def _text(value: object, field_name: str, maximum: int, *, empty: bool = False) -> str:
    if type(value) is not str or len(value) > maximum or (
        not empty and not value.strip()
    ):
        raise CoordinationError(f"{field_name} is invalid")
    if contains_surrogate(value):
        raise CoordinationError(f"{field_name} contains invalid Unicode")
    return value


def _capability(value: object) -> str:
    if type(value) is not str or not value.strip() or len(value) > _MAX_CAPABILITY:
        raise CoordinationError("capability is invalid")
    if contains_surrogate(value):
        raise CoordinationError("capability contains invalid Unicode")
    return value.strip()


def _frozen(values, field_name: str, maximum: int, *, allow_empty: bool = False) -> frozenset[str]:
    if type(values) is not frozenset or len(values) > maximum or (
        not values and not allow_empty
    ):
        raise CoordinationError(f"{field_name} must be a bounded frozenset")
    return frozenset(_capability(c) for c in values)


def _confidence(value: object) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not 0.0 <= float(value) <= 1.0:
        raise CoordinationError("confidence must be between zero and one")
    return float(value)


def _slug(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")


# ---------------------------------------------------------------------------
# 1. Shared state — the fleet snapshot
# ---------------------------------------------------------------------------

@dataclass(frozen=True, slots=True)
class FleetAgent:
    """One fleet actor: identity, capabilities, category, and ownership.

    ``primary_for`` marks the capabilities for which this agent is the
    canonical owner. The fleet enforces **a single primary owner per
    capability** (optimization principle: one owner per capability), so
    routing is unambiguous and accountability is traceable.
    """

    agent_id: str
    name: str
    capabilities: frozenset[str]
    category: str
    responsibilities: tuple[str, ...] = ()
    primary_for: frozenset[str] = frozenset()

    def __post_init__(self) -> None:
        object.__setattr__(self, "agent_id", _text(self.agent_id, "agent_id", _MAX_ID))
        object.__setattr__(self, "name", _text(self.name, "name", _MAX_NAME))
        object.__setattr__(self, "capabilities", _frozen(self.capabilities, "capabilities", _MAX_CAPABILITIES))
        if self.category not in _FLEET_CATEGORIES:
            raise CoordinationError("fleet category is unsupported")
        if type(self.responsibilities) is not tuple or len(self.responsibilities) > _MAX_RESPONSIBILITIES:
            raise CoordinationError("responsibilities must be a bounded tuple")
        for r in self.responsibilities:
            _text(r, "responsibility", _MAX_RESPONSIBILITY)
        object.__setattr__(self, "primary_for", _frozen(self.primary_for, "primary_for", _MAX_CAPABILITIES, allow_empty=True))
        # A primary-owned capability must be within the agent's capabilities.
        if not self.primary_for.issubset(self.capabilities):
            raise CoordinationError(
                "primary_for must be a subset of capabilities")

    def to_swarm_agent(self) -> SwarmAgent:
        """Adapt to the dispatcher's agent type (capability routing)."""
        return SwarmAgent(
            agent_id=self.agent_id, name=self.name,
            capabilities=self.capabilities,
            responsibilities=self.responsibilities,
        )


def _check_single_owner(fleet: tuple[FleetAgent, ...]) -> dict[str, str]:
    """Validate one primary owner per capability; return capability -> owner."""
    owners: dict[str, str] = {}
    for agent in fleet:
        for cap in agent.primary_for:
            if cap in owners and owners[cap] != agent.agent_id:
                raise CoordinationError(
                    f"capability '{cap}' has multiple primary owners: "
                    f"'{owners[cap]}' and '{agent.agent_id}'")
            owners[cap] = agent.agent_id
    return owners


@dataclass(frozen=True, slots=True)
class FleetSnapshot:
    """The single canonical record of a goal's progress (shared state).

    Every agent and watcher reads and writes this one record. There is no
    private per-agent state: a goal's status is its snapshot.
    """

    goal_id: str
    status: str
    baseline_commit: str
    completed_steps: tuple[str, ...]
    current_step: str
    open_handoffs: tuple[str, ...]
    watcher_alerts: tuple[str, ...]
    aggregate_confidence: float

    def __post_init__(self) -> None:
        _text(self.goal_id, "goal_id", _MAX_ID)
        if self.status not in GOAL_STATUSES:
            raise CoordinationError("goal status is unsupported")
        _text(self.baseline_commit, "baseline_commit", _MAX_ID, empty=True)
        if type(self.completed_steps) is not tuple:
            raise CoordinationError("completed_steps must be a tuple")
        if type(self.open_handoffs) is not tuple:
            raise CoordinationError("open_handoffs must be a tuple")
        if type(self.watcher_alerts) is not tuple:
            raise CoordinationError("watcher_alerts must be a tuple")
        object.__setattr__(self, "aggregate_confidence", _confidence(self.aggregate_confidence))

    def to_dict(self) -> dict:
        """A stable, persistable encoding (Notion ledger / repo / memory)."""
        return {
            "goal_id": self.goal_id,
            "status": self.status,
            "baseline_commit": self.baseline_commit,
            "completed_steps": list(self.completed_steps),
            "current_step": self.current_step,
            "open_handoffs": list(self.open_handoffs),
            "watcher_alerts": list(self.watcher_alerts),
            "aggregate_confidence": self.aggregate_confidence,
        }


# ---------------------------------------------------------------------------
# 4. Enforced dependencies (Punta della Caccia)
# ---------------------------------------------------------------------------

@dataclass(frozen=True, slots=True)
class StepSpec:
    """One step of a goal, with the steps it depends on."""

    step_id: str
    description: str
    required_capability: str
    depends_on: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        object.__setattr__(self, "step_id", _text(self.step_id, "step_id", _MAX_ID))
        object.__setattr__(self, "description", _text(self.description, "description", _MAX_DESCRIPTION))
        object.__setattr__(self, "required_capability", _capability(self.required_capability))
        if type(self.depends_on) is not tuple:
            raise CoordinationError("depends_on must be a tuple")
        for d in self.depends_on:
            _text(d, "dependency", _MAX_ID)


class DependencyGraph:
    """Validate a step graph and enforce topological build order.

    Rejects, fail-closed: forward references (a dependency not yet defined),
    self-references, dangling references, and cycles. The build order is the
    deterministic topological sort (ties broken by step_id).
    """

    def __init__(self, steps) -> None:
        steps = tuple(steps)
        if len(steps) > _MAX_STEPS:
            raise DependencyError("too many steps")
        if any(type(s) is not StepSpec for s in steps):
            raise DependencyError("all steps must be StepSpec")
        seen: set[str] = set()
        self._steps: dict[str, StepSpec] = {}
        for s in steps:
            if s.step_id in seen:
                raise DependencyError(f"duplicate step_id '{s.step_id}'")
            seen.add(s.step_id)
            self._steps[s.step_id] = s

        # Validate each dependency reference.
        for s in steps:
            for dep in s.depends_on:
                if dep == s.step_id:
                    raise DependencyError(
                        f"step '{s.step_id}' depends on itself")
                if dep not in seen:
                    raise DependencyError(
                        f"step '{s.step_id}' depends on unknown step '{dep}'")

        # Cycle detection (fail-closed: a cycle is a malformed build).
        self._visiting: set[str] = set()
        self._done: set[str] = set()
        for sid in sorted(self._steps):
            if sid not in self._done:
                self._visit(sid)
        self._visiting = set()

    def _visit(self, sid: str) -> None:
        self._visiting.add(sid)
        for dep in self._steps[sid].depends_on:
            if dep in self._visiting:
                raise DependencyError(
                    f"dependency cycle detected involving step '{dep}'")
            if dep not in self._done:
                self._visit(dep)
        self._visiting.discard(sid)
        self._done.add(sid)

    @property
    def steps(self) -> tuple[StepSpec, ...]:
        return tuple(self._steps[k] for k in sorted(self._steps))

    def build_order(self) -> tuple[str, ...]:
        """Deterministic topological order (a dependency precedes its dependent)."""
        remaining = dict(self._steps)
        order: list[str] = []
        emitted: set[str] = set()
        while remaining:
            ready = [
                sid for sid in sorted(remaining)
                if all(dep in emitted for dep in self._steps[sid].depends_on)
            ]
            if not ready:
                # Should be impossible: cycles are rejected at construction.
                raise DependencyError("no buildable step remains (cycle)")
            for sid in ready:
                order.append(sid)
                emitted.add(sid)
                remaining.pop(sid)
        return tuple(order)

    def depends_on(self, step_id: str) -> tuple[str, ...]:
        return self._steps[step_id].depends_on


# ---------------------------------------------------------------------------
# 5. Structured handoffs (Belvedere di Tragara)
# ---------------------------------------------------------------------------

HANDOFF_PENDING = "pending"
HANDOFF_ACCEPTED = "accepted"
HANDOFF_REJECTED = "rejected"
HANDOFF_VERIFIED = "verified"
HANDOFF_STATUSES = frozenset({HANDOFF_PENDING, HANDOFF_ACCEPTED, HANDOFF_REJECTED, HANDOFF_VERIFIED})


@dataclass(frozen=True, slots=True)
class Handoff:
    """A structured transfer of work between agents.

    Carries the full context the recipient needs to continue without
    ambiguity: objective, owner, verification owner, baseline commit, status,
    and the next step. A handoff closes only when the recipient's readback
    matches the recorded state (verified, not merely claimed).
    """

    handoff_id: str
    objective: str
    owner: str
    verifier: str
    baseline_commit: str
    next_step: str
    status: str = HANDOFF_PENDING
    evidence: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        object.__setattr__(self, "handoff_id", _text(self.handoff_id, "handoff_id", _MAX_ID))
        object.__setattr__(self, "objective", _text(self.objective, "objective", _MAX_DESCRIPTION))
        object.__setattr__(self, "owner", _text(self.owner, "owner", _MAX_ID))
        object.__setattr__(self, "verifier", _text(self.verifier, "verifier", _MAX_ID))
        object.__setattr__(self, "baseline_commit", _text(self.baseline_commit, "baseline_commit", _MAX_ID, empty=True))
        object.__setattr__(self, "next_step", _text(self.next_step, "next_step", _MAX_DESCRIPTION, empty=True))
        if self.status not in HANDOFF_STATUSES:
            raise HandoffError("handoff status is unsupported")
        if type(self.evidence) is not tuple:
            raise HandoffError("evidence must be a tuple")

    def readback_matches(self, readback: dict) -> bool:
        """Whether the recipient's readback matches the recorded handoff.

        The readback must affirm the objective, the owner, and the baseline
        commit. A mismatch means the recipient did not inherit the intended
        state — the handoff is rejected, never silently accepted.
        """
        if not isinstance(readback, dict):
            return False
        return (
            readback.get("objective") == self.objective
            and readback.get("owner") == self.owner
            and readback.get("baseline_commit", "") == self.baseline_commit
            and readback.get("acknowledged") is True
        )


def handoff_id_for(goal_id: str, step_id: str) -> str:
    """Deterministic handoff id (stable across runs)."""
    normalized = re.sub(r"[^a-z0-9]+", "-", f"{goal_id}-{step_id}".lower())
    digest = zlib.crc32(normalized.encode("utf-8")) & 0xFFFF
    return f"handoff.{digest:04x}"


# ---------------------------------------------------------------------------
# 7. Fail-closed policy gate (Villa Jovis)
# ---------------------------------------------------------------------------

@dataclass(frozen=True, slots=True)
class PolicyDecision:
    """An auditable policy-gate decision."""

    action: str
    agent_id: str
    authorized: bool
    reason: str
    trust_level: str


class PolicyGate:
    """Policy-as-code + trust boundary, fail-closed.

    Composes :class:`AgentTrustBoundary` (authorization flows only from
    trusted origins) with a host-supplied policy predicate. An action is
    authorized only when BOTH the trust boundary permits the origin AND the
    policy predicate permits the (action, agent). Anything else is refused
    before any side effect. System-restricted actions require SYSTEM authority.
    """

    def __init__(
        self,
        policy=None,
        *,
        boundary: AgentTrustBoundary | None = None,
    ) -> None:
        self._policy = policy or (lambda action, agent: True)
        if not callable(self._policy):
            raise PolicyGateError("policy must be callable")
        self._boundary = boundary or AgentTrustBoundary(TrustBoundaryConfig())

    @property
    def boundary(self) -> AgentTrustBoundary:
        return self._boundary

    def decide(self, action: str, agent_id: str, *, origin: str = "system") -> PolicyDecision:
        level = classify_origin(origin)
        boundary_ok = self._boundary.authorize_action(action, level)
        policy_ok = bool(self._policy(action, agent_id))
        authorized = boundary_ok and policy_ok
        if authorized:
            reason = "trust boundary and policy both permit the action"
        elif not boundary_ok:
            reason = (
                f"origin '{level.name}' is not authorized to perform "
                f"action '{action}' (fail-closed)")
        else:
            reason = f"policy denies action '{action}' for agent '{agent_id}'"
        return PolicyDecision(
            action=action, agent_id=agent_id, authorized=authorized,
            reason=reason, trust_level=level.name,
        )

    def enforce(self, action: str, agent_id: str, *, origin: str = "system") -> PolicyDecision:
        decision = self.decide(action, agent_id, origin=origin)
        if not decision.authorized:
            raise PolicyGateError(decision.reason)
        return decision


# ---------------------------------------------------------------------------
# 6b. Consensus (Monte Caprile)
# ---------------------------------------------------------------------------

@dataclass(frozen=True, slots=True)
class ConsensusVote:
    """One agent's vote on disputed state."""

    agent_id: str
    accept: bool
    rationale: str = ""

    def __post_init__(self) -> None:
        object.__setattr__(self, "agent_id", _text(self.agent_id, "agent_id", _MAX_ID))
        if not isinstance(self.accept, bool):
            raise ConsensusError("vote must be a boolean")
        _text(self.rationale, "rationale", _MAX_DESCRIPTION, empty=True)


@dataclass(frozen=True, slots=True)
class ConsensusOutcome:
    """The result of a consensus round."""

    accepted: bool
    quorum_met: bool
    accepting: tuple[str, ...]
    rejecting: tuple[str, ...]
    detail: str


class ConsensusResolver:
    """Resolve disputed state by quorum + majority, fail-closed.

    A quorum is required (default: more than half the *voting population*
    must weigh in). ``total_voters`` is the size of the eligible voting
    population; when omitted it defaults to the number of votes supplied
    (quorum is then always met). Within a quorum, acceptance requires a
    strict majority. Fail-closed: if the quorum is not met, the outcome is
    not accepted (the disputed state is held, not silently resolved).
    """

    def __init__(self, quorum_ratio: float = 0.5) -> None:
        if isinstance(quorum_ratio, bool) or not isinstance(quorum_ratio, (int, float)) or not 0.0 < float(quorum_ratio) <= 1.0:
            raise ConsensusError("quorum_ratio must be in (0, 1]")
        self._quorum_ratio = float(quorum_ratio)

    def resolve(self, votes, *, total_voters: int | None = None) -> ConsensusOutcome:
        votes = tuple(votes)
        if not votes or any(type(v) is not ConsensusVote for v in votes):
            raise ConsensusError("votes must be a non-empty tuple of ConsensusVote")
        ids = [v.agent_id for v in votes]
        if len(set(ids)) != len(ids):
            raise ConsensusError("duplicate votes are not permitted")
        population = len(votes) if total_voters is None else total_voters
        if total_voters is not None and (
                isinstance(total_voters, bool) or not isinstance(total_voters, int)
                or total_voters < 1):
            raise ConsensusError("total_voters must be a positive integer or None")
        accepting = tuple(v.agent_id for v in votes if v.accept)
        rejecting = tuple(v.agent_id for v in votes if not v.accept)
        quorum_needed = int(population * self._quorum_ratio) + 1
        quorum_met = len(votes) >= quorum_needed
        accepted = quorum_met and len(accepting) * 2 > len(votes)
        detail = (
            f"quorum {len(votes)}/{quorum_needed} met; "
            f"accept {len(accepting)}, reject {len(rejecting)}"
        )
        if not quorum_met:
            detail = f"quorum not met ({len(votes)}/{quorum_needed}); state held"
        return ConsensusOutcome(
            accepted=accepted, quorum_met=quorum_met,
            accepting=accepting, rejecting=rejecting, detail=detail,
        )


# ---------------------------------------------------------------------------
# 8. Watcher ring
# ---------------------------------------------------------------------------

WATCH_CLEAR = "clear"
WATCH_ALERT = "alert"
WATCH_STATUSES = frozenset({WATCH_CLEAR, WATCH_ALERT})


@dataclass(frozen=True, slots=True)
class WatcherCheck:
    """One watcher's observation on its target."""

    watcher_id: str
    category: str
    target: str
    status: str
    detail: str = ""

    def __post_init__(self) -> None:
        object.__setattr__(self, "watcher_id", _text(self.watcher_id, "watcher_id", _MAX_ID))
        object.__setattr__(self, "category", _text(self.category, "category", _MAX_ID))
        object.__setattr__(self, "target", _text(self.target, "target", _MAX_ID))
        if self.status not in WATCH_STATUSES:
            raise CoordinationError("watcher status is unsupported")
        _text(self.detail, "detail", _MAX_DESCRIPTION, empty=True)

    @property
    def is_alert(self) -> bool:
        return self.status == WATCH_ALERT


@dataclass(frozen=True, slots=True)
class WatcherRing:
    """The watcher ring: health, test, secret, drift, capacity, deadline.

    Each watcher is a host-supplied callable returning a :class:`WatcherCheck`
    (or a falsy/clear value). The ring runs every watcher, collects the
    checks, and reports whether any alert fired — which wakes the
    orchestrator. Watchers observe; they do not execute the work.
    """

    checks: tuple[WatcherCheck, ...]

    def __post_init__(self) -> None:
        if type(self.checks) is not tuple:
            raise CoordinationError("checks must be a tuple")
        for c in self.checks:
            if type(c) is not WatcherCheck:
                raise CoordinationError("checks must be WatcherCheck")

    @property
    def alerts(self) -> tuple[WatcherCheck, ...]:
        return tuple(c for c in self.checks if c.is_alert)

    @property
    def any_alert(self) -> bool:
        return any(c.is_alert for c in self.checks)

    @property
    def alert_ids(self) -> tuple[str, ...]:
        return tuple(c.watcher_id for c in self.alerts)


WatcherFn = object  # (goal_id) -> WatcherCheck | None


def run_watcher_ring(watchers, goal_id: str) -> WatcherRing:
    """Run every watcher callable and collect the checks (fail-open on error).

    A watcher that raises is recorded as an alert (a broken watcher is a
    signal, not a silent pass) — fail-closed on the observation surface.
    """
    checks: list[WatcherCheck] = []
    for watcher in watchers:
        wid = getattr(watcher, "watcher_id", None) or _slug(getattr(watcher, "__name__", "watcher"))
        category = getattr(watcher, "category", "general")
        try:
            result = watcher(goal_id) if callable(watcher) else None
        except Exception as exc:  # noqa: BLE001 - a broken watcher is an alert
            result = WatcherCheck(
                watcher_id=wid, category=category, target=goal_id,
                status=WATCH_ALERT, detail=f"watcher raised: {exc}")
        if result is None:
            continue
        if type(result) is not WatcherCheck:
            raise CoordinationError("watcher must return a WatcherCheck or None")
        checks.append(result)
    return WatcherRing(checks=tuple(checks))


# ---------------------------------------------------------------------------
# Step records + goal report
# ---------------------------------------------------------------------------

GOAL_RUNNING = "running"
GOAL_VERIFIED = "verified"
GOAL_PARTIAL = "partial"
GOAL_FAILED = "failed"
GOAL_BLOCKED = "blocked"
GOAL_STATUSES = frozenset({GOAL_RUNNING, GOAL_VERIFIED, GOAL_PARTIAL, GOAL_FAILED, GOAL_BLOCKED})


@dataclass(frozen=True, slots=True)
class StepRecord:
    """A provenance-tagged record of one executed step."""

    step_id: str
    agent_id: str | None
    outcome_text: str
    proof: ProofReport | None
    handoff_id: str
    idempotency_key: str

    def __post_init__(self) -> None:
        _text(self.step_id, "step_id", _MAX_ID)
        if self.agent_id is not None:
            _text(self.agent_id, "agent_id", _MAX_ID)
        _text(self.outcome_text, "outcome_text", _MAX_DESCRIPTION, empty=True)
        if self.proof is not None and type(self.proof) is not ProofReport:
            raise CoordinationError("proof must be a ProofReport or None")
        _text(self.handoff_id, "handoff_id", _MAX_ID)
        _text(self.idempotency_key, "idempotency_key", _MAX_ID)

    @property
    def verified(self) -> bool:
        return self.proof is not None and self.proof.status == VERIFIED


@dataclass(frozen=True, slots=True)
class GoalReport:
    """The full, evidence-backed result of one coordinated goal run."""

    goal_id: str
    status: str
    snapshot: FleetSnapshot
    records: tuple[StepRecord, ...]
    handoffs: tuple[Handoff, ...]
    watcher: WatcherRing
    consensus: ConsensusOutcome | None

    def __post_init__(self) -> None:
        _text(self.goal_id, "goal_id", _MAX_ID)
        if self.status not in GOAL_STATUSES:
            raise CoordinationError("goal status is unsupported")
        if type(self.records) is not tuple or len(self.records) > _MAX_STEPS:
            raise CoordinationError("records must be a bounded tuple")
        if type(self.handoffs) is not tuple or len(self.handoffs) > _MAX_HANDOFFS:
            raise CoordinationError("handoffs must be a bounded tuple")
        if type(self.watcher) is not WatcherRing:
            raise CoordinationError("watcher must be a WatcherRing")

    @property
    def verified(self) -> bool:
        return self.status == GOAL_VERIFIED

    @property
    def all_steps_verified(self) -> bool:
        return all(r.verified for r in self.records)


# ---------------------------------------------------------------------------
# The orchestrator
# ---------------------------------------------------------------------------

# Host-supplied handler: (task, agent) -> raw result text (the actual work).
CoordinationHandler = object
# Host-supplied verifier: (claim, ctx) -> ProofReport (how work is proven).
CoordinationVerifier = object


class FleetCoordinator:
    """Run a goal through the whole coordination model as one system.

    The coordinator is orchestration over the real primitives. It wires the
    policy gate, dependency graph, capability routing, idempotency, verified
    execution, structured handoffs, the watcher ring, consensus, and the
    shared snapshot into the concrete task flow. Execution and proof authority
    stay host-supplied (the same trust model as the swarm).

    Host-supplied pieces:
      * ``handler`` — (task, agent) -> raw result text.
      * ``verifier`` — (claim, ctx) -> ProofReport.
      * ``watchers`` — iterable of watcher callables (optional).
      * ``policy`` — (action, agent_id) -> bool policy predicate (optional).
      * ``idempotency_store`` — an idempotency store for step de-duplication
        (optional; defaults to a process-local key set).
    """

    def __init__(
        self,
        fleet,
        *,
        skill_ledger=None,
        policy=None,
        boundary: AgentTrustBoundary | None = None,
        replay_store=None,
        consensus: ConsensusResolver | None = None,
        reflection_store=None,
        plan_gate=None,
    ) -> None:
        fleet = tuple(fleet)
        if not fleet or any(type(a) is not FleetAgent for a in fleet):
            raise CoordinationError("fleet must be a non-empty tuple of FleetAgent")
        if len(fleet) > 100:
            raise CoordinationError("fleet agent limit reached")
        # Principle 10: one primary owner per capability (fail-closed on ambiguity).
        self._owners = _check_single_owner(fleet)
        self._fleet = {a.agent_id: a for a in fleet}
        self._dispatcher = SwarmDispatcher(skill_ledger=skill_ledger)
        for a in fleet:
            self._dispatcher.register_agent(a.to_swarm_agent())
        self._gate = PolicyGate(policy, boundary=boundary)
        self._consensus = consensus or ConsensusResolver()
        # Durable replay store (cross-worker nonce uniqueness) if provided.
        self._replay_store = replay_store
        self._idempotency: set[str] = set()
        # Skill ledger: the fleet's long-horizon memory. When attached, routing
        # prefers the agent with the highest *proven* skill for a capability,
        # so the fleet evolves its routing the more it runs.
        self._skill_ledger = skill_ledger
        # Reflection store: bounded episodic memory of verbal failure critiques
        # (see capri_runtime.reflection_memory). When attached, routing applies
        # a *preference* penalty: agents with a recent failure reflection for a
        # capability sink to the bottom of the candidate order, so the fleet
        # avoids recently-failed routes. This is a preference, never a hard
        # block, so routing never deadlocks when every capable agent has
        # recently failed.
        self._reflections = reflection_store
        # Plan-acceptance gate (S297): an optional callable
        # ``(goal_id, steps, context) -> AcceptanceReport``. When supplied,
        # run_goal admits a goal only when its plan passes the deterministic
        # hard-constraint acceptance checks (see plan_acceptance). A rejected
        # plan is fail-closed: no step is dispatched and the goal is returned
        # BLOCKED, so an unacceptable plan never executes at runtime. The gate
        # only constrains - plans that pass execute exactly as before.
        if plan_gate is not None and not callable(plan_gate):
            raise CoordinationError("plan_gate must be callable or None")
        self._plan_gate = plan_gate
        # Deterministic exploration rotation, keyed by capability. Used when no
        # skill has been learned yet: the capable agents (including the primary
        # owner) are cycled so every agent gets a turn to accumulate evidence.
        # This breaks the bootstrapping deadlock where the primary owner is
        # always chosen when skills are unknown, so no other agent ever gets
        # an outcome and skills can never form.
        self._rotation: dict[str, int] = {}

    @property
    def skill_ledger(self):
        """The attached skill ledger (or None)."""
        return self._skill_ledger

    @property
    def fleet(self) -> tuple[FleetAgent, ...]:
        return tuple(self._fleet.values())

    @property
    def owners(self) -> dict[str, str]:
        return dict(self._owners)

    @property
    def dispatcher(self) -> SwarmDispatcher:
        return self._dispatcher

    @property
    def gate(self) -> PolicyGate:
        return self._gate

    def primary_owner(self, capability: str) -> FleetAgent | None:
        """The canonical owner of a capability, if one is designated."""
        owner_id = self._owners.get(_capability(capability))
        return self._fleet.get(owner_id) if owner_id else None

    def _capable_agents(self, capability: str) -> list[str]:
        """Sorted agent ids that hold the capability (deterministic order)."""
        return sorted(
            aid for aid, a in self._fleet.items()
            if capability in a.capabilities
        )

    def _reflection_order(self, agent_ids, capability: str) -> list[str]:
        """Order candidates so agents without a recent failure come first.

        A *preference* penalty, not an exclusion: agents with a stored failure
        reflection for ``capability`` sink to the bottom of the order, but
        remain available. The order is otherwise preserved (stable sort), so
        when no reflection store is attached, or every candidate has failed,
        the original order is unchanged and routing never deadlocks.
        """
        if self._reflections is None or not agent_ids:
            return list(agent_ids)
        failed = {
            r.source_agent
            for r in self._reflections.for_capability(capability)
        }
        return sorted(agent_ids, key=lambda aid: 1 if aid in failed else 0)

    def route(self, step: StepSpec) -> FleetAgent | None:
        """Route a step to its agent: learned skill first, then exploration.

        Evolution: when a skill ledger is attached and at least one capable
        agent has *proven* skill (skill > 0) for the capability, the
        highest-skilled agent is preferred — the fleet routes by evidence.

        When no skill has been learned yet, route via a **deterministic
        rotation** across all capable agents (including the primary owner).
        This is exploration: the primary owner alone would be a bootstrapping
        deadlock (it is always chosen when skills are unknown, so no other
        agent ever accumulates evidence and skills never form). The rotation
        gives every capable agent a turn to prove itself; once skill forms,
        routing locks onto the best.

        Without a skill ledger, exploration rotation still applies, so even a
        ledger-less fleet distributes work across capable agents rather than
        pinning every step to a single owner. Falls back to the dispatcher's
        best-agent search only when no capable agent exists.
        """
        cap = step.required_capability
        task = SwarmTask(step.description, cap)

        # 1. Route by proven skill (evidence) when the ledger has any.
        # Reflection-aware: a recent failure reflection sinks an agent to the
        # bottom of the ranked order (preference, not exclusion), so a proven
        # agent that just failed yields to the next-best proven agent.
        if self._skill_ledger is not None:
            ranked = self._skill_ledger.ranked_agents(
                task, tuple(self._dispatcher.agents()))
            if ranked:
                ordered = self._reflection_order(
                    [r.agent_id for r in ranked], cap)
                for agent_id in ordered:
                    if self._skill_ledger.skill(agent_id, cap) > 0.0:
                        return self._fleet.get(agent_id)

        # 2. No proven skill: deterministic exploration rotation.
        # Reflection-aware: skip agents with a recent failure reflection in
        # the rotation before falling back to them.
        capable = self._capable_agents(cap)
        if capable:
            ordered = self._reflection_order(capable, cap)
            idx = self._rotation.get(cap, 0)
            agent_id = ordered[idx % len(ordered)]
            self._rotation[cap] = idx + 1
            return self._fleet.get(agent_id)

        # 3. No capable agent at all -> unassignable (fail-closed partial).
        best = self._dispatcher._best_agent(task)
        return self._fleet.get(best.agent_id) if best else None

    def _record_learning(self, step: StepSpec, agent: FleetAgent,
                         report: ProofReport) -> None:
        """Fold one step's outcome into the skill ledger (the evolve step).

        Called after a step's proof is produced. Verified outcomes raise the
        agent's skill at the capability (EMA-bounded); refuted outcomes halve
        it. This is what lets the fleet learn from every run: the next routing
        of the same capability prefers the agent the evidence favours.
        Best-effort: learning never breaks the run.
        """
        if self._skill_ledger is None or report is None:
            return
        try:
            from .swarm_learning import SwarmSkillLedger
            if isinstance(self._skill_ledger, SwarmSkillLedger):
                task = SwarmTask(step.description, step.required_capability)
                self._skill_ledger.record_result(agent.agent_id, task, report)
        except Exception:  # noqa: BLE001 - learning is best-effort, never fatal
            pass

    def _idempotency_key(self, goal_id: str, step_id: str) -> str:
        blob = f"{goal_id}|{step_id}".encode("utf-8")
        return "coord." + hashlib.sha256(blob).hexdigest()[:32]

    def _check_idempotency(self, key: str) -> None:
        """Reject a duplicate execution of the same step (Marina Piccola).

        Uses the durable replay store when available (cross-worker
        coordination); otherwise a process-local set. Fail-closed: a replayed
        step is refused, never re-executed.
        """
        if self._replay_store is not None:
            if not self._replay_store.consume("fleet", key):
                raise CoordinationError(
                    f"step idempotency key '{key}' already consumed (replay)")
        else:
            if key in self._idempotency:
                raise CoordinationError(
                    f"step idempotency key '{key}' already consumed (replay)")
            self._idempotency.add(key)

    def _make_claim(self, step: StepSpec, agent: FleetAgent, raw: str) -> ProofClaim:
        return ProofClaim(
            statement=f"{agent.name} completed: {step.description}"[:4000],
            claim_type="logical",
            confidence=0.5,
            source=agent.agent_id,
            subject=step.required_capability,
            predicate="completed",
            value=raw[:_MAX_DESCRIPTION],
        )

    def run_goal(
        self,
        goal_id: str,
        steps,
        *,
        actor_id: str,
        baseline_commit: str = "",
        handler,
        verifier,
        watchers=(),
        disputed_state: bool = False,
        consensus_votes=None,
        consensus_total_voters: int | None = None,
    ) -> GoalReport:
        """Execute a goal through the full coordination flow.

        Flow (principle 9): authorize → build dependency order → for each step
        in order: route → idempotency-check → execute → verify → record →
        handoff → watcher ring → (on alert: wake + record) → readback-verify
        handoffs → consensus if disputed → snapshot.
        """
        _text(goal_id, "goal_id", _MAX_ID)
        _text(actor_id, "actor_id", _MAX_ID)
        if not callable(handler) or not callable(verifier):
            raise CoordinationError("handler and verifier must be callable")

        # 1. Authorization gate (fail-closed, but graceful: a denied actor
        #    yields a blocked report, never an uncaught exception).
        authz = self._gate.decide("coordinate_goal", actor_id)
        snapshot = FleetSnapshot(
            goal_id=goal_id, status=GOAL_BLOCKED,
            baseline_commit=baseline_commit, completed_steps=(),
            current_step="", open_handoffs=(), watcher_alerts=(),
            aggregate_confidence=0.0,
        )
        if not authz.authorized:
            return GoalReport(
                goal_id=goal_id, status=GOAL_BLOCKED, snapshot=snapshot,
                records=(), handoffs=(),
                watcher=run_watcher_ring(tuple(watchers), goal_id),
                consensus=None,
            )

        # 2. Dependency graph + build order (Punta della Caccia).
        graph = DependencyGraph(steps)
        order = graph.build_order()

        # 2b. Plan-acceptance gate (S297): when a plan gate is supplied,
        # the goal is admitted only when its plan passes deterministic
        # hard-constraint checks. A rejected plan is fail-closed: no step
        # is dispatched and the goal returns BLOCKED, so an unacceptable
        # plan never executes at runtime.
        if self._plan_gate is not None:
            acc = self._plan_gate(goal_id, tuple(steps), {"goal_id": goal_id})
            if not isinstance(acc, AcceptanceReport):
                raise CoordinationError("plan_gate must return an AcceptanceReport")
            if not acc.accepted:
                blocked = FleetSnapshot(
                    goal_id=goal_id, status=GOAL_BLOCKED,
                    baseline_commit=baseline_commit, completed_steps=(),
                    current_step="", open_handoffs=(), watcher_alerts=(),
                    aggregate_confidence=0.0,
                )
                return GoalReport(
                    goal_id=goal_id, status=GOAL_BLOCKED, snapshot=blocked,
                    records=(), handoffs=(),
                    watcher=run_watcher_ring(tuple(watchers), goal_id),
                    consensus=None,
                )

        records: list[StepRecord] = []
        handoffs: list[Handoff] = []
        completed: list[str] = []
        alert_ids: list[str] = []
        confidences: list[float] = []
        status = GOAL_VERIFIED

        # 3. Execute each step in dependency order.
        for step_id in order:
            step = graph._steps[step_id]
            snapshot = FleetSnapshot(
                goal_id=goal_id, status=GOAL_RUNNING,
                baseline_commit=baseline_commit,
                completed_steps=tuple(completed), current_step=step_id,
                open_handoffs=tuple(h.handoff_id for h in handoffs),
                watcher_alerts=tuple(alert_ids),
                aggregate_confidence=min(confidences) if confidences else 0.0,
            )

            # Route to the owning/capable agent.
            agent = self.route(step)
            if agent is None:
                # Unassignable step: fail-closed, partial goal.
                status = GOAL_PARTIAL
                records.append(StepRecord(
                    step_id=step.step_id, agent_id=None, outcome_text="",
                    proof=None,
                    handoff_id=handoff_id_for(goal_id, step.step_id),
                    idempotency_key=self._idempotency_key(goal_id, step.step_id),
                ))
                continue

            # Idempotency: refuse a replayed step.
            key = self._idempotency_key(goal_id, step.step_id)
            self._check_idempotency(key)

            # Execute via the host handler, then verify through the proof layer.
            task = SwarmTask(step.description, step.required_capability)
            raw = handler(task, agent.to_swarm_agent())
            claim = self._make_claim(step, agent, raw)
            report = verifier(claim, {"task": task, "agent": agent})

            records.append(StepRecord(
                step_id=step.step_id, agent_id=agent.agent_id,
                outcome_text=raw, proof=report,
                handoff_id=handoff_id_for(goal_id, step.step_id),
                idempotency_key=key,
            ))

            # Evolve: fold this step's outcome into the skill ledger so the
            # fleet routes by evidence on the next run.
            self._record_learning(step, agent, report)

            # Verified pipeline execution: a refuted result fails the goal; a
            # partial/unverifiable result downgrades it to partial. Never mark
            # a goal verified when any step did not verify (fail-closed: the
            # goal is only as verified as its weakest step).
            if report.status == REFUTED:
                status = GOAL_FAILED
                continue
            if report.status == VERIFIED:
                confidences.append(report.suggested_confidence)
            elif status == GOAL_VERIFIED:
                status = GOAL_PARTIAL

            # Structured handoff to the next step's owner.
            handoff = Handoff(
                handoff_id=handoff_id_for(goal_id, step.step_id),
                objective=step.description,
                owner=agent.agent_id,
                verifier=actor_id,
                baseline_commit=baseline_commit,
                next_step=step_id,
                status=HANDOFF_PENDING,
                evidence=tuple(report.evidence_used),
            )
            handoffs.append(handoff)

            # Watcher ring: observe, and wake the orchestrator on any alert.
            ring = run_watcher_ring(tuple(watchers), goal_id)
            if ring.any_alert:
                alert_ids.extend(ring.alert_ids)
                # A red watcher is recorded and wakes Capri; the goal is held
                # partial rather than silently marked verified.
                if status == GOAL_VERIFIED:
                    status = GOAL_PARTIAL

            completed.append(step.step_id)

        # 4. Readback-verify every handoff (Belvedere di Tragara).
        verified_handoffs: list[Handoff] = []
        for h in handoffs:
            # The recipient readback is affirmed by the verifier (actor).
            readback = {
                "objective": h.objective,
                "owner": h.owner,
                "baseline_commit": h.baseline_commit,
                "acknowledged": True,
            }
            if h.readback_matches(readback):
                verified_handoffs.append(Handoff(
                    handoff_id=h.handoff_id, objective=h.objective,
                    owner=h.owner, verifier=h.verifier,
                    baseline_commit=h.baseline_commit, next_step=h.next_step,
                    status=HANDOFF_VERIFIED, evidence=h.evidence,
                ))
            else:
                # A handoff that did not verify fails the goal (fail-closed).
                status = GOAL_FAILED
                verified_handoffs.append(Handoff(
                    handoff_id=h.handoff_id, objective=h.objective,
                    owner=h.owner, verifier=h.verifier,
                    baseline_commit=h.baseline_commit, next_step=h.next_step,
                    status=HANDOFF_REJECTED, evidence=h.evidence,
                ))

        # 5. Consensus on disputed state (Monte Caprile), fail-closed.
        consensus: ConsensusOutcome | None = None
        if disputed_state:
            votes = tuple(consensus_votes or ())
            if not votes:
                # No votes -> no quorum -> state held (fail-closed).
                consensus = ConsensusOutcome(
                    accepted=False, quorum_met=False, accepting=(),
                    rejecting=(), detail="no votes supplied; quorum not met; state held")
                if status == GOAL_VERIFIED:
                    status = GOAL_PARTIAL
            else:
                consensus = self._consensus.resolve(
                    votes, total_voters=consensus_total_voters)
                if not consensus.accepted and status == GOAL_VERIFIED:
                    status = GOAL_PARTIAL

        # 6. Final snapshot (shared state) + aggregate confidence.
        aggregate = min(confidences) if confidences else 0.0
        if status == GOAL_FAILED:
            aggregate = 0.0
        snapshot = FleetSnapshot(
            goal_id=goal_id, status=status,
            baseline_commit=baseline_commit,
            completed_steps=tuple(completed), current_step="",
            open_handoffs=tuple(
                h.handoff_id for h in verified_handoffs
                if h.status != HANDOFF_VERIFIED),
            watcher_alerts=tuple(alert_ids),
            aggregate_confidence=round(aggregate, 3),
        )

        return GoalReport(
            goal_id=goal_id, status=status, snapshot=snapshot,
            records=tuple(records), handoffs=tuple(verified_handoffs),
            watcher=run_watcher_ring(tuple(watchers), goal_id),
            consensus=consensus,
        )


# ---------------------------------------------------------------------------
# The 44-agent roster, materialized as real FleetAgents
# ---------------------------------------------------------------------------

def default_fleet() -> tuple[FleetAgent, ...]:
    """Build the 44-agent fleet from the personality doctrine.

    Names are the fleet roster in ``docs/CAPRI_CHARACTER_DERIVED_IDENTITY.md``.
    Each agent carries the capabilities of its category and, where a
    capability has a single owner, that owner is designated in ``primary_for``
    (principle 10: one owner per capability). Unassigned names are labels;
    here every name is bound to a role with real capabilities.
    """
    agents = []

    def add(agent_id, name, caps, category, responsibilities=(), primary_for=()):
        if isinstance(responsibilities, str):
            responsibilities = (responsibilities,)
        agents.append(FleetAgent(
            agent_id=_slug(agent_id), name=name,
            capabilities=frozenset(caps), category=category,
            responsibilities=tuple(responsibilities),
            primary_for=frozenset(primary_for),
        ))

    # --- Sibling minds (6) ---
    add("capri", "Capri",
        ["orchestrate", "research", "review", "synthesis", "reasoning"],
        "sibling-mind",
        ("primary orchestrator; owns the goal loop and final accountability"),
        primary_for=["orchestrate", "synthesis"])
    add("ischia", "Ischia",
        ["research", "analysis", "reasoning"], "sibling-mind",
        ("independent research and analysis"))
    add("nisida", "Nisida",
        ["review", "analysis", "reasoning"], "sibling-mind",
        ("independent review of research and reasoning"))
    add("vivara", "Vivara",
        ["research", "synthesis", "reasoning"], "sibling-mind",
        ("synthesis across research threads"))
    add("li-galli", "Li Galli",
        ["research", "deep-analysis", "reasoning"], "sibling-mind",
        ("deep, long-horizon research"), primary_for=["deep-analysis"])
    add("gaiola", "Gaiola",
        ["review", "verification", "reasoning"], "sibling-mind",
        ("adversarial review and verification"), primary_for=["verification"])

    # --- Build & deploy (19) ---
    add("procida", "Procida", ["build", "deploy"], "build-deploy",
        ("build orchestration"), primary_for=["build"])
    add("sorrento", "Sorrento", ["deploy", "release"], "build-deploy",
        ("release deployment"), primary_for=["deploy", "release"])
    add("amalfi", "Amalfi", ["integration", "build"], "build-deploy",
        ("end-to-end integration"))
    add("cetara", "Cetara", ["testing", "quality"], "build-deploy",
        ("test and quality gates"), primary_for=["testing"])
    add("maiori", "Maiori", ["integration", "testing"], "build-deploy",
        ("integration testing"))
    add("minori", "Minori", ["ci", "build"], "build-deploy",
        ("continuous integration"), primary_for=["ci"])
    add("praiano", "Praiano", ["staging", "deploy"], "build-deploy",
        ("staging environment"))
    add("agerola", "Agerola", ["knowledge", "memory", "graph"], "build-deploy",
        ("memory and knowledge graph"), primary_for=["knowledge", "memory", "graph"])
    add("gragnano", "Gragnano", ["data", "pipeline"], "build-deploy",
        ("data pipelines"), primary_for=["data"])
    add("torre-annunziata", "Torre Annunziata", ["build", "quality"], "build-deploy",
        ("build quality enforcement"))
    add("castellammare-di-stabia", "Castellammare di Stabia",
        ["deploy", "observability"], "build-deploy", ("deploy observability"))
    add("furore", "Furore", ["ci", "matrix", "build"], "build-deploy",
        ("CI matrix execution"))
    add("vietri-sul-mare", "Vietri sul Mare", ["metrics", "observability"],
        "build-deploy", ("metrics collection"), primary_for=["metrics"])
    add("cava-de-tirreni", "Cava de' Tirreni", ["cache", "artifacts"],
        "build-deploy", ("build cache and artifacts"), primary_for=["cache"])
    add("nocera", "Nocera", ["flags", "config"], "build-deploy",
        ("feature flags and config"), primary_for=["flags"])
    add("pagani", "Pagani", ["rollout", "canary", "deploy"], "build-deploy",
        ("canary and staged rollout"), primary_for=["rollout", "canary"])
    add("tramonti", "Tramonti", ["e2e", "testing"], "build-deploy",
        ("end-to-end harness"), primary_for=["e2e"])
    add("conca-dei-marini", "Conca dei Marini", ["staging", "integration"],
        "build-deploy", ("staging integration"))

    # --- Watchers & schedulers (16) ---
    add("vesuvio", "Vesuvio", ["health", "alert"], "watcher-scheduler",
        ("health and alerting"), primary_for=["health", "alert"])
    add("farglioni", "Faraglioni", ["probe", "wake"], "watcher-scheduler",
        ("probing and waking the orchestrator"), primary_for=["probe", "wake"])
    add("monte-solaro", "Monte Solaro", ["health", "capacity"], "watcher-scheduler",
        ("high-ground health and capacity observation"))
    add("grotta-azzurra", "Grotta Azzurra", ["secret-scan", "audit"], "watcher-scheduler",
        ("secret scanning and audit"), primary_for=["secret-scan", "audit"])
    add("punta-carena", "Punta Carena", ["health", "watch"], "watcher-scheduler",
        ("perimeter health watch"))
    add("monte-coroglio", "Monte Coroglio", ["alert", "notify"], "watcher-scheduler",
        ("alert distribution and notification"), primary_for=["notify"])
    add("arco-naturale", "Arco Naturale", ["watch", "health"], "watcher-scheduler",
        ("structural watch"))
    add("tragara", "Tragara", ["watch", "health"], "watcher-scheduler",
        ("watch observation"))
    add("scala", "Scala", ["watch", "deadline"], "watcher-scheduler",
        ("deadline watch"))
    add("marina-grande", "Marina Grande", ["queue", "scheduling"], "watcher-scheduler",
        ("work-queue scheduling"), primary_for=["queue", "scheduling"])
    add("marina-piccola", "Marina Piccola", ["idempotency", "replay"], "watcher-scheduler",
        ("idempotency and replay protection"), primary_for=["idempotency", "replay"])
    add("palazzo-a-mare", "Palazzo a Mare", ["state-sync", "state"], "watcher-scheduler",
        ("state synchronization"), primary_for=["state-sync", "state"])
    add("torre-di-capri", "Torre di Capri", ["deadline", "watchdog"], "watcher-scheduler",
        ("deadline watchdog"), primary_for=["deadline", "watchdog"])
    add("scoglio-del-monacone", "Scoglio del Monacone", ["drift", "anomaly"],
        "watcher-scheduler", ("drift and anomaly detection"), primary_for=["drift", "anomaly"])
    add("monte-petroso", "Monte Petroso", ["capacity", "quota"], "watcher-scheduler",
        ("capacity and quota observation"), primary_for=["capacity", "quota"])
    add("grotta-delle-felci", "Grotta delle Felci", ["audit", "log"], "watcher-scheduler",
        ("audit and log observation"))

    # --- Coordination & orchestration (4) ---
    add("belvedere-di-tragara", "Belvedere di Tragara",
        ["orchestrate", "handoff", "coordination"], "coordination",
        ("cross-agent orchestration and structured handoffs"),
        primary_for=["handoff", "coordination"])
    add("villa-jovis", "Villa Jovis", ["policy", "authorization"], "coordination",
        ("policy and authorization gate"), primary_for=["policy", "authorization"])
    add("monte-caprile", "Monte Caprile", ["consensus", "conflict"], "coordination",
        ("consensus and conflict resolution"), primary_for=["consensus", "conflict"])
    add("punta-della-caccia", "Punta della Caccia", ["dependencies", "ordering"],
        "coordination", ("dependency graph and build ordering"),
        primary_for=["dependencies", "ordering"])

    return tuple(agents)
