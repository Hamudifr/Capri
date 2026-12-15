"""Goal planner — decompose a goal into a bounded, provenance-tagged plan.

The swarm (:mod:`.swarm`) dispatches a goal's sub-tasks, and the pipeline
(:mod:`.agent_pipeline`) runs the whole stack — but neither *plans* a goal:
given a high-level goal, how do you break it into the right bounded sub-tasks
with the right capabilities, in a defensible order? This module does that.

A :class:`GoalPlan` is an ordered, bounded sequence of :class:`PlanStep`
entries, each carrying:

* a **description** of the work,
* the **capability** required to do it (used to route to swarm agents),
* a **dependencies** list (which prior step ids must complete first),
* a **provenance** note recording how the step was derived.

:class:`GoalPlanner.plan()` decomposes a goal using a **host-supplied
strategy** — a callable ``(goal, context) -> list[step-dict]`` — so the
*planning logic* stays with the host (the same trust model as the swarm and
pipeline), while the planner owns the **bounded contract, validation, and
provenance**:

* steps are bounded (count and description length),
* capabilities are normalized and bounded,
* dependency references must reference earlier steps (no forward references,
  no self-references, no dangling references) — a plan that violates this is
  rejected, never silently repaired,
* a provenance chain is built over the plan steps (using
  :mod:`.provenance`), so the plan's derivation is auditable and
  tamper-evident.

Deterministic, offline, stdlib-only. It plans and validates; it does not
execute the plan (execution is the swarm/pipeline's job).
"""
from __future__ import annotations

from dataclasses import dataclass

from capri_core.validation import contains_surrogate
from .provenance import ProvenanceChain, build_chain, verify_chain


class GoalPlannerError(ValueError):
    """Plan input or structure violates the bounded contract."""


_MAX_STEPS = 50
_MAX_DEPENDENCIES = 10
_MAX_DESCRIPTION = 2000
_MAX_CAPABILITY = 64
_MAX_NOTES = 500


def _text(value: object, field_name: str, maximum: int, *, empty: bool = False) -> str:
    if type(value) is not str or len(value) > maximum or (
        not empty and not value.strip()
    ):
        raise GoalPlannerError(f"{field_name} is invalid")
    if contains_surrogate(value):
        raise GoalPlannerError(f"{field_name} contains invalid Unicode")
    return value


def _capability(value: object) -> str:
    if type(value) is not str or not value.strip() or len(value) > _MAX_CAPABILITY:
        raise GoalPlannerError("capability is invalid")
    if contains_surrogate(value):
        raise GoalPlannerError("capability contains invalid Unicode")
    return value.strip()


@dataclass(frozen=True, slots=True)
class PlanStep:
    """One step in a goal plan."""

    step_id: str
    description: str
    capability: str
    dependencies: tuple[str, ...]
    notes: str

    def __post_init__(self) -> None:
        _text(self.step_id, "step_id", 128)
        _text(self.description, "description", _MAX_DESCRIPTION)
        _capability(self.capability)
        if type(self.dependencies) is not tuple:
            raise GoalPlannerError("dependencies must be a tuple")
        if len(self.dependencies) > _MAX_DEPENDENCIES:
            raise GoalPlannerError("dependencies exceed the limit")
        for dep in self.dependencies:
            _text(dep, "dependency", 128)
        _text(self.notes, "notes", _MAX_NOTES, empty=True)


@dataclass(frozen=True, slots=True)
class GoalPlan:
    """An ordered, validated, provenance-tagged decomposition of a goal."""

    goal_id: str
    steps: tuple[PlanStep, ...]
    chain: ProvenanceChain

    def __post_init__(self) -> None:
        _text(self.goal_id, "goal_id", 128)
        if type(self.steps) is not tuple or not self.steps:
            raise GoalPlannerError("plan must have at least one step")
        if len(self.steps) > _MAX_STEPS:
            raise GoalPlannerError("plan exceeds the step limit")
        if any(type(s) is not PlanStep for s in self.steps):
            raise GoalPlannerError("plan contains an invalid step")
        if type(self.chain) is not ProvenanceChain:
            raise GoalPlannerError("chain must be a ProvenanceChain")

    @property
    def step_ids(self) -> tuple[str, ...]:
        return tuple(s.step_id for s in self.steps)

    @property
    def capabilities(self) -> tuple[str, ...]:
        return tuple(dict.fromkeys(s.capability for s in self.steps))

    def verified(self) -> bool:
        return verify_chain(self.chain)


class GoalDecomposer:
    """Decompose a goal into a bounded, validated, provenance-tagged plan.

    The ``strategy`` is host-supplied planning logic: a callable
    ``(goal_id, context) -> list[step-dict]`` where each step-dict has
    ``description``, ``capability`` and optional ``dependencies`` and
    ``notes``. The planner validates the structure, checks dependency
    graphs, and builds the provenance chain — it does not invent planning
    logic itself.
    """

    def __init__(self, strategy) -> None:
        if not callable(strategy):
            raise GoalPlannerError("strategy must be callable")
        self._strategy = strategy

    def plan(self, goal_id: str, *, context: dict | None = None) -> GoalPlan:
        """Plan ``goal_id`` using the host strategy and validate the result."""
        _text(goal_id, "goal_id", 128)
        context = context or {}
        if type(context) is not dict:
            raise GoalPlannerError("context must be a mapping")

        raw = self._strategy(goal_id, context)
        if type(raw) not in (tuple, list) or not raw:
            raise GoalPlannerError("strategy must return a non-empty sequence")
        if len(raw) > _MAX_STEPS:
            raise GoalPlannerError("plan exceeds the step limit")

        steps: list[PlanStep] = []
        seen_ids: set[str] = set()
        for index, item in enumerate(raw):
            if type(item) is not dict:
                raise GoalPlannerError("each step must be a mapping")
            description = item.get("description")
            capability = item.get("capability")
            if not isinstance(description, str) or not description.strip():
                raise GoalPlannerError(f"step {index} missing description")
            # Step id defaults to a deterministic positional id.
            step_id = item.get("step_id") or f"step-{index}"
            step_id = _text(step_id, "step_id", 128)
            if step_id in seen_ids:
                raise GoalPlannerError(f"duplicate step id: {step_id}")
            seen_ids.add(step_id)

            deps = item.get("dependencies", ())
            if type(deps) is str:
                deps = (deps,)
            if type(deps) is not tuple and type(deps) is not list:
                raise GoalPlannerError("dependencies must be a sequence")
            deps = tuple(_text(d, "dependency", 128) for d in deps)
            if len(deps) > _MAX_DEPENDENCIES:
                raise GoalPlannerError("dependencies exceed the limit")

            steps.append(PlanStep(
                step_id=step_id,
                description=description.strip(),
                capability=_capability(capability),
                dependencies=deps,
                notes=item.get("notes", "") if isinstance(item.get("notes", ""), str) else "",
            ))

        # Validate the dependency graph: every dependency must reference an
        # EARLIER step (no forward/self/dangling references).
        earlier: set[str] = set()
        for step in steps:
            for dep in step.dependencies:
                if dep == step.step_id:
                    raise GoalPlannerError(
                        f"step '{step.step_id}' depends on itself")
                if dep not in earlier:
                    raise GoalPlannerError(
                        f"step '{step.step_id}' has an invalid dependency "
                        f"'{dep}' (must reference an earlier step)")
            earlier.add(step.step_id)

        # Build the provenance chain over the plan steps.
        chain = build_chain([
            {
                "step_type": "plan-step",
                "actor": "goal-planner",
                "payload": {
                    "step_id": s.step_id,
                    "capability": s.capability,
                    "dependencies": list(s.dependencies),
                },
            }
            for s in steps
        ])
        return GoalPlan(goal_id=goal_id, steps=tuple(steps), chain=chain)
