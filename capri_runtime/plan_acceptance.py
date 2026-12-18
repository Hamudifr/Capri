"""Deterministic plan acceptance — verification-gated plan acceptance.

The goal planner (:mod:`.goal_planner`) decomposes a goal into a bounded,
dependency-ordered plan and validates its *structure* (dependency graph,
provenance chain). But structural validity is not *goal compatibility*: a
plan can be well-formed yet violate the goal's hard constraints - it may
lack required resources, fail to satisfy required predicates, miss a
required capability, or exceed the time budget.

Plan-acceptance frameworks (arXiv 2601.20014, SQ-BCP) make acceptance a
**verification gate**: a plan is accepted only when deterministic
hard-constraint checks pass and a compatibility certificate holds.
Similarity or plausibility is used only for ranking/pruning, never as a
correctness condition. A chain that fails a hard check is rejected even
when it looks close to a reference.

This module provides that gate. Each check is an **exact predicate
evaluation** with a deterministic pass/fail, independent of any heuristic
score:

* **structural** - the plan is non-empty and its dependency graph is valid
  (re-checked for defense in depth).
* **resource** - the plan's resources are a superset of the required
  resources (set containment: ``required <= plan``).
* **logical** - the plan satisfies every required predicate (the required
  predicate set is contained in the plan's satisfied set).
* **capability** - the plan's capabilities cover every required capability.
* **temporal** - the plan's estimated completion time is within the budget
  (threshold comparison: ``estimated_time <= time_budget``).

A plan is **accepted** only when every check passes. The checks are folded
into a provenance chain (:mod:`.provenance`) so the acceptance certificate
is auditable and tamper-evident; ``certified`` re-verifies that chain.

Deterministic, offline, stdlib-only.
"""
from __future__ import annotations

from dataclasses import dataclass

from capri_core.validation import contains_surrogate
from .provenance import ProvenanceChain, build_chain, verify_chain


class PlanAcceptanceError(ValueError):
    """Plan-acceptance input violates the bounded contract."""


# Deterministic hard-constraint names.
STRUCTURAL = "structural"
RESOURCE = "resource"
LOGICAL = "logical"
CAPABILITY = "capability"
TEMPORAL = "temporal"
CONSTRAINTS = frozenset({STRUCTURAL, RESOURCE, LOGICAL, CAPABILITY, TEMPORAL})

_MAX_ITEMS = 64
_MAX_NAME = 128
_MAX_DETAIL = 400


def _text(value: object, field_name: str, maximum: int, *, empty: bool = False) -> str:
    if type(value) is not str or len(value) > maximum or (
        not empty and not value.strip()
    ):
        raise PlanAcceptanceError(f"{field_name} is invalid")
    if contains_surrogate(value):
        raise PlanAcceptanceError(f"{field_name} contains invalid Unicode")
    return value


def _name_set(value: object, field_name: str) -> frozenset[str]:
    """Normalize an iterable of names into a bounded, deduped frozenset."""
    if value is None:
        return frozenset()
    if isinstance(value, str):
        value = (value,)
    if not isinstance(value, (tuple, list, set, frozenset)):
        raise PlanAcceptanceError(f"{field_name} must be an iterable of names")
    names: set[str] = set()
    for item in value:
        names.add(_text(item, field_name, _MAX_NAME))
    if len(names) > _MAX_ITEMS:
        raise PlanAcceptanceError(f"{field_name} exceeds the limit")
    return frozenset(names)


def _non_negative(value: object, field_name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or value < 0:
        raise PlanAcceptanceError(f"{field_name} must be a non-negative number")
    return float(value)


@dataclass(frozen=True, slots=True)
class PlanRequirements:
    """What a goal demands of an accepting plan."""

    goal_id: str
    required_resources: frozenset[str] = frozenset()
    required_predicates: frozenset[str] = frozenset()
    required_capabilities: frozenset[str] = frozenset()
    time_budget: float = 0.0

    def __post_init__(self) -> None:
        _text(self.goal_id, "goal_id", _MAX_NAME)
        object.__setattr__(self, "required_resources",
                           _name_set(self.required_resources, "required_resources"))
        object.__setattr__(self, "required_predicates",
                           _name_set(self.required_predicates, "required_predicates"))
        object.__setattr__(self, "required_capabilities",
                           _name_set(self.required_capabilities, "required_capabilities"))
        object.__setattr__(self, "time_budget",
                           _non_negative(self.time_budget, "time_budget"))


@dataclass(frozen=True, slots=True)
class PlanProfile:
    """What a plan declares it needs, satisfies, uses, and how long it takes."""

    resources: frozenset[str] = frozenset()
    predicates: frozenset[str] = frozenset()
    capabilities: frozenset[str] = frozenset()
    estimated_time: float = 0.0

    def __post_init__(self) -> None:
        object.__setattr__(self, "resources", _name_set(self.resources, "resources"))
        object.__setattr__(self, "predicates", _name_set(self.predicates, "predicates"))
        object.__setattr__(self, "capabilities", _name_set(self.capabilities, "capabilities"))
        object.__setattr__(self, "estimated_time",
                           _non_negative(self.estimated_time, "estimated_time"))


@dataclass(frozen=True, slots=True)
class ConstraintCheck:
    """One deterministic hard-constraint check and its pass/fail outcome."""

    constraint: str
    passed: bool
    detail: str

    def __post_init__(self) -> None:
        if self.constraint not in CONSTRAINTS:
            raise PlanAcceptanceError("constraint is unsupported")
        if not isinstance(self.passed, bool):
            raise PlanAcceptanceError("passed must be a boolean")
        _text(self.detail, "detail", _MAX_DETAIL, empty=True)


@dataclass(frozen=True, slots=True)
class AcceptanceReport:
    """The deterministic acceptance verdict and its auditable certificate."""

    goal_id: str
    checks: tuple[ConstraintCheck, ...]
    chain: ProvenanceChain
    accepted: bool

    def __post_init__(self) -> None:
        _text(self.goal_id, "goal_id", _MAX_NAME)
        if type(self.checks) is not tuple:
            raise PlanAcceptanceError("checks must be a tuple")
        for c in self.checks:
            if type(c) is not ConstraintCheck:
                raise PlanAcceptanceError("each check must be a ConstraintCheck")
        if type(self.chain) is not ProvenanceChain:
            raise PlanAcceptanceError("chain must be a ProvenanceChain")
        if not isinstance(self.accepted, bool):
            raise PlanAcceptanceError("accepted must be a boolean")

    @property
    def certified(self) -> bool:
        """Whether the acceptance certificate's provenance chain verifies."""
        return verify_chain(self.chain)

    @property
    def failed_constraints(self) -> tuple[str, ...]:
        return tuple(c.constraint for c in self.checks if not c.passed)


def verify_plan_acceptance(plan, profile, requirements) -> AcceptanceReport:
    """Gate a plan's acceptance on deterministic hard-constraint checks.

    ``plan`` is a :class:`.goal_planner.GoalPlan` (structurally validated by
    the planner; re-checked here for defense in depth). ``profile`` is the
    :class:`PlanProfile` the plan declares. ``requirements`` is the
    :class:`PlanRequirements` the goal demands.

    Each check is an exact predicate evaluation. The plan is **accepted**
    only when every check passes. The checks are folded into a provenance
    chain so the acceptance certificate is auditable and tamper-evident.
    """
    from .goal_planner import GoalPlan, GoalPlannerError
    if not isinstance(plan, GoalPlan):
        raise PlanAcceptanceError("plan must be a GoalPlan")
    if not isinstance(profile, PlanProfile):
        raise PlanAcceptanceError("profile must be a PlanProfile")
    if not isinstance(requirements, PlanRequirements):
        raise PlanAcceptanceError("requirements must be PlanRequirements")

    checks: list[ConstraintCheck] = []

    # 1. Structural integrity (defense in depth over the planner's validation).
    structural_ok = _check_structural(plan)
    checks.append(ConstraintCheck(
        constraint=STRUCTURAL, passed=structural_ok,
        detail="plan structure valid" if structural_ok
        else "plan structure invalid (empty or bad dependency graph)"))

    # 2. Resource sufficiency: required_resources <= plan.resources.
    missing_res = requirements.required_resources - profile.resources
    checks.append(ConstraintCheck(
        constraint=RESOURCE, passed=not missing_res,
        detail="resources sufficient" if not missing_res
        else f"missing resources: {', '.join(sorted(missing_res))}"))

    # 3. Logical satisfaction: required_predicates <= plan.predicates.
    missing_pred = requirements.required_predicates - profile.predicates
    checks.append(ConstraintCheck(
        constraint=LOGICAL, passed=not missing_pred,
        detail="predicates satisfied" if not missing_pred
        else f"missing predicates: {', '.join(sorted(missing_pred))}"))

    # 4. Capability coverage: required_capabilities <= plan.capabilities.
    missing_cap = requirements.required_capabilities - profile.capabilities
    checks.append(ConstraintCheck(
        constraint=CAPABILITY, passed=not missing_cap,
        detail="capabilities covered" if not missing_cap
        else f"missing capabilities: {', '.join(sorted(missing_cap))}"))

    # 5. Temporal feasibility: estimated_time <= time_budget.
    temporal_ok = profile.estimated_time <= requirements.time_budget
    checks.append(ConstraintCheck(
        constraint=TEMPORAL, passed=temporal_ok,
        detail=f"estimated_time {profile.estimated_time:.3f} <= budget "
        f"{requirements.time_budget:.3f}" if temporal_ok
        else f"estimated_time {profile.estimated_time:.3f} exceeds budget "
        f"{requirements.time_budget:.3f}"))

    accepted = all(c.passed for c in checks)
    chain = build_chain([
        {
            "step_type": "plan-acceptance-check",
            "actor": "plan-acceptance",
            "payload": {
                "constraint": c.constraint,
                "passed": c.passed,
                "detail": c.detail,
            },
        }
        for c in checks
    ])
    return AcceptanceReport(
        goal_id=requirements.goal_id,
        checks=tuple(checks),
        chain=chain,
        accepted=accepted,
    )


def _check_structural(plan) -> bool:
    try:
        if not plan.steps:
            return False
        earlier: set[str] = set()
        for step in plan.steps:
            for dep in step.dependencies:
                if dep == step.step_id or dep not in earlier:
                    return False
            earlier.add(step.step_id)
        return True
    except (GoalPlannerError, AttributeError):
        return False


__all__ = [
    "PlanAcceptanceError",
    "PlanRequirements",
    "PlanProfile",
    "ConstraintCheck",
    "AcceptanceReport",
    "verify_plan_acceptance",
    "STRUCTURAL",
    "RESOURCE",
    "LOGICAL",
    "CAPABILITY",
    "TEMPORAL",
    "CONSTRAINTS",
]
