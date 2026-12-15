"""Agent swarm dispatch — routing work to specialized agents and verifying it.

The fleet (Vision §6) is the set of specialized agents that share the
foundation. The forum (:mod:`.agent_forum`) gives them a communication
substrate and the network (:mod:`.agent_network`) adds verified identity,
challenges, and host-ratified decisions. Neither layer *dispatches work*: this
module does.

``SwarmDispatcher`` takes a goal broken into sub-tasks, routes each sub-task to
the agent whose capabilities best cover what the task needs, runs the agent via
a host-supplied handler, and **verifies every result through the proof layer**
(:mod:`.proof`) before aggregating an evidence-backed outcome. The swarm is
data-only: the host supplies the actual agent-execution callable and the
verifier, so execution and authority stay with the host — the same trust model
the rest of the runtime uses.

A swarm outcome is only ``verified`` when every dispatched task's result passes
verification; any refuted result fails the swarm, and any unassigned task
leaves it partial. Aggregate confidence is the weakest verified task's — never
inflated past the evidence.
"""
from __future__ import annotations

import re
import zlib
from dataclasses import dataclass
from typing import Callable

from capri_core.validation import contains_surrogate
from .proof import (
    REFUTED,
    VERIFIED,
    ProofClaim,
    ProofReport,
)


class SwarmError(ValueError):
    """Swarm input or dispatch violates the bounded contract."""


# MAX-MODE CONTRACT. The swarm's bounds are the scale of the swarm itself:
# how many sub-agents a fleet may register, how many sub-tasks a single goal
# may fan out, how specialized an agent may be. Max mode raises every bound
# while keeping it a hard contract — over-limit input raises SwarmError,
# never truncates silently.
_MAX_AGENTS = 500
_MAX_TASKS = 1000
_MAX_CAPABILITIES = 64
_MAX_CAPABILITY = 128
_MAX_RESPONSIBILITIES = 32
_MAX_DESCRIPTION = 4000

# Public max-mode bounds, re-exported for the harness and callers.
SWARM_MAX_AGENTS = _MAX_AGENTS
SWARM_MAX_TASKS = _MAX_TASKS
SWARM_MAX_CAPABILITIES = _MAX_CAPABILITIES
SWARM_MAX_RESPONSIBILITIES = _MAX_RESPONSIBILITIES

SWARM_VERIFIED = "verified"
SWARM_PARTIAL = "partial"
SWARM_FAILED = "failed"
SWARM_STATUSES = frozenset({SWARM_VERIFIED, SWARM_PARTIAL, SWARM_FAILED})


def _text(value: object, field_name: str, maximum: int, *, empty: bool = False) -> str:
    if type(value) is not str or len(value) > maximum or (
        not empty and not value.strip()
    ):
        raise SwarmError(f"{field_name} is invalid")
    if contains_surrogate(value):
        raise SwarmError(f"{field_name} contains invalid Unicode")
    return value


def _capability(value: object) -> str:
    if type(value) is not str or not value.strip() or len(value) > _MAX_CAPABILITY:
        raise SwarmError("capability is invalid")
    if contains_surrogate(value):
        raise SwarmError("capability contains invalid Unicode")
    return value.strip()


def task_id_for(goal_id: str, index: int, required: str) -> str:
    """Deterministic swarm task id (stable across runs)."""
    normalized = re.sub(r"[^a-z0-9]+", "-", f"{goal_id}-{index}-{required}".lower())
    digest = zlib.crc32(normalized.encode("utf-8")) & 0xFFFF
    return f"swarm-task.{digest:04x}"


@dataclass(frozen=True, slots=True)
class SwarmAgent:
    """A specialized agent in the fleet, with its capabilities."""

    agent_id: str
    name: str
    capabilities: frozenset[str]
    responsibilities: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        object.__setattr__(self, "agent_id", _text(self.agent_id, "agent_id", 128))
        object.__setattr__(self, "name", _text(self.name, "name", 200))
        if type(self.capabilities) is not frozenset or not self.capabilities or len(self.capabilities) > _MAX_CAPABILITIES:
            raise SwarmError("capabilities must be a bounded, non-empty frozenset")
        object.__setattr__(self, "capabilities", frozenset(_capability(c) for c in self.capabilities))
        if type(self.responsibilities) is not tuple or len(self.responsibilities) > _MAX_RESPONSIBILITIES:
            raise SwarmError("responsibilities must be a bounded tuple")
        for r in self.responsibilities:
            _text(r, "responsibility", 256)


@dataclass(frozen=True, slots=True)
class SwarmTask:
    """A sub-task of a goal, requiring a specific capability."""

    description: str
    required_capability: str
    task_id: str = ""

    def __post_init__(self) -> None:
        object.__setattr__(self, "description", _text(self.description, "description", _MAX_DESCRIPTION))
        object.__setattr__(self, "required_capability", _capability(self.required_capability))
        if type(self.task_id) is not str or len(self.task_id) > 64:
            raise SwarmError("task_id must be a bounded string")


@dataclass(frozen=True, slots=True)
class SwarmResult:
    """One task's dispatch outcome: the agent, its raw result, and its proof."""

    task: SwarmTask
    agent_id: str | None
    outcome_text: str
    proof: ProofReport | None

    def __post_init__(self) -> None:
        if type(self.task) is not SwarmTask:
            raise SwarmError("result task must be a SwarmTask")
        if self.agent_id is not None:
            _text(self.agent_id, "agent_id", 128)
        object.__setattr__(self, "outcome_text", _text(self.outcome_text, "outcome_text", _MAX_DESCRIPTION, empty=True))
        if self.proof is not None and type(self.proof) is not ProofReport:
            raise SwarmError("proof must be a ProofReport or None")


@dataclass(frozen=True, slots=True)
class SwarmOutcome:
    """The aggregated, evidence-backed result of dispatching a swarm goal."""

    goal_id: str
    results: tuple[SwarmResult, ...]
    status: str
    aggregate_confidence: float

    def __post_init__(self) -> None:
        _text(self.goal_id, "goal_id", 128)
        if type(self.results) is not tuple or len(self.results) > _MAX_TASKS:
            raise SwarmError("results must be a bounded tuple")
        if any(type(r) is not SwarmResult for r in self.results):
            raise SwarmError("outcome contains an invalid result")
        if type(self.status) is not str or self.status not in SWARM_STATUSES:
            raise SwarmError("swarm status is unsupported")
        if isinstance(self.aggregate_confidence, bool) or not isinstance(self.aggregate_confidence, (int, float)) or not 0.0 <= float(self.aggregate_confidence) <= 1.0:
            raise SwarmError("aggregate_confidence must be between zero and one")

    @property
    def unassigned(self) -> tuple[SwarmResult, ...]:
        return tuple(r for r in self.results if r.agent_id is None)


# A host-supplied agent executor: (task, agent) -> raw result text.
AgentHandler = Callable[[SwarmTask, SwarmAgent], str]
# A host-supplied verifier: (claim, ctx) -> ProofReport.
Verifier = Callable[[ProofClaim, dict], ProofReport]


class SwarmDispatcher:
    """Route a goal's sub-tasks to specialized agents and verify the results.

    Data-only: the host supplies ``handler`` (how an agent actually does the
    work) and ``verifier`` (how a result is proven). The dispatcher owns
    routing, aggregation, and the evidence boundary — never execution authority.
    """

    def __init__(self, skill_ledger: object | None = None) -> None:
        self._agents: dict[str, SwarmAgent] = {}
        # Optional SwarmSkillLedger (from .swarm_learning). When present,
        # routing prefers the agent with the highest proven skill for the
        # required capability, so the swarm improves over time.
        self._skills = skill_ledger

    def register_agent(self, agent: SwarmAgent) -> SwarmAgent:
        if type(agent) is not SwarmAgent:
            raise SwarmError("agent must be a SwarmAgent")
        if len(self._agents) >= _MAX_AGENTS:
            raise SwarmError("swarm agent limit reached")
        self._agents[agent.agent_id] = agent
        return agent

    def agents(self) -> tuple[SwarmAgent, ...]:
        return tuple(self._agents.values())

    def _best_agent(self, task: SwarmTask) -> SwarmAgent | None:
        """Pick the agent whose capabilities best cover the required one.

        When a skill ledger is attached, prefer the capable agent with the
        highest proven skill for the required capability (long-horizon
        self-improvement). Otherwise prefer the most capable specialist, with
        ties broken by the smallest agent id for determinism.
        """
        candidates = [a for a in self._agents.values()
                      if task.required_capability in a.capabilities]
        if not candidates:
            return None
        if self._skills is not None and hasattr(self._skills, "ranked_agents"):
            return self._skills.ranked_agents(task, candidates)[0]
        max_caps = max(len(a.capabilities) for a in candidates)
        top = [a for a in candidates if len(a.capabilities) == max_caps]
        return min(top, key=lambda a: a.agent_id)

    def dispatch(
        self,
        goal_id: str,
        tasks,
        *,
        handler: AgentHandler,
        verifier: Verifier,
    ) -> SwarmOutcome:
        """Dispatch every task, verify each result, and aggregate an outcome."""
        if type(goal_id) is not str or not goal_id.strip() or len(goal_id) > 128:
            raise SwarmError("goal_id is invalid")
        if isinstance(tasks, SwarmTask):
            tasks = (tasks,)
        tasks = tuple(tasks)
        if len(tasks) > _MAX_TASKS:
            raise SwarmError("too many swarm tasks")
        if any(type(t) is not SwarmTask for t in tasks):
            raise SwarmError("all tasks must be SwarmTask")
        if not callable(handler) or not callable(verifier):
            raise SwarmError("handler and verifier must be callable")

        results: list[SwarmResult] = []
        verified_confidences: list[float] = []
        any_refuted = False
        any_unassigned = False
        any_non_verified = False

        for index, task in enumerate(tasks):
            task = SwarmTask(
                task.description, task.required_capability,
                task.task_id or task_id_for(goal_id, index, task.required_capability),
            )
            agent = self._best_agent(task)
            if agent is None:
                results.append(SwarmResult(task, None, "", None))
                any_unassigned = True
                continue

            raw = handler(task, agent)
            claim = ProofClaim(
                statement=f"{agent.name} completed: {task.description}"[:4000],
                claim_type="logical",
                confidence=0.5,
                source=agent.agent_id,
                subject=task.required_capability,
                predicate="completed",
                value=raw[:_MAX_DESCRIPTION],
            )
            report = verifier(claim, {"task": task, "agent": agent})
            results.append(SwarmResult(task, agent.agent_id, raw, report))

            if report.status == VERIFIED:
                verified_confidences.append(report.suggested_confidence)
            else:
                any_non_verified = True
                if report.status == REFUTED:
                    any_refuted = True

        # Aggregate: never inflate past the weakest verified evidence.
        if any_refuted:
            status = SWARM_FAILED
            aggregate = 0.0
        elif any_unassigned or any_non_verified:
            status = SWARM_PARTIAL
            aggregate = min(verified_confidences) if verified_confidences else 0.0
        else:
            status = SWARM_VERIFIED
            aggregate = min(verified_confidences) if verified_confidences else 0.0

        return SwarmOutcome(
            goal_id=goal_id,
            results=tuple(results),
            status=status,
            aggregate_confidence=round(aggregate, 3),
        )
