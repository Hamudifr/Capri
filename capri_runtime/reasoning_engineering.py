"""
S236 — Reasoning and planning engineering.

Reasoning and planning engineering governs how an AI system produces
multi-step inferences and action plans: decomposition, search,
verification, and plan execution. This module models the engineering
posture of a reasoning config and a planning config, and a composite
reasoning-engineering risk score.

Dependency-free, stdlib-only; deterministic and side-effect free.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Mapping, Sequence


class ReasoningEngineeringError(Exception):
    """Raised for invalid reasoning-engineering inputs."""


@dataclass(frozen=True)
class ReasoningConfig:
    """A reasoning configuration with its decomposition and verification posture."""
    config_id: str
    decomposition_enabled: bool
    search_configured: bool
    verification_enabled: bool
    step_budget_set: bool


    def __post_init__(self) -> None:
        if not self.config_id or not self.config_id.strip():
            raise ReasoningEngineeringError("ReasoningConfig requires a config_id")


@dataclass(frozen=True)
class PlanningConfig:
    """A planning configuration with its goal and action posture.

    ``action_dependencies`` optionally models the plan's action sequencing as
    a mapping of action_id -> (dependency action_ids, ...). Every action in
    the plan must appear as a key; an action with no prerequisites maps to
    an empty tuple. When supplied, the sequencing is checked for cycles and
    dangling references (a dependency to an action id not present as a key):
    a plan with a cyclic or undefined dependency is structurally unexecutable,
    so it cannot honestly be marked verified.
    """
    config_id: str
    goal_formulated: bool
    actions_enumerated: bool
    preconditions_checked: bool
    plan_verified: bool
    action_dependencies: Mapping[str, Sequence[str]] = field(default_factory=dict)


    def __post_init__(self) -> None:
        if not self.config_id or not self.config_id.strip():
            raise ReasoningEngineeringError("PlanningConfig requires a config_id")
        if self.action_dependencies is None:
            object.__setattr__(self, "action_dependencies", {})
        elif not isinstance(self.action_dependencies, Mapping):
            raise ReasoningEngineeringError(
                "action_dependencies must be a mapping of action_id -> dependencies")
        for action, deps in self.action_dependencies.items():
            if not isinstance(action, str) or not action.strip():
                raise ReasoningEngineeringError("action_dependencies keys must be action ids")
            if not isinstance(deps, Sequence) or isinstance(deps, (str, bytes)):
                raise ReasoningEngineeringError(
                    f"dependencies for '{action}' must be a sequence of action ids")
            for dep in deps:
                if not isinstance(dep, str) or not dep.strip():
                    raise ReasoningEngineeringError(
                        f"dependency for action '{action}' must be an action id")


@dataclass(frozen=True)
class ReasoningOperation:
    """A reasoning operation combining a reasoning and planning config."""
    operation_id: str
    reasoning: ReasoningConfig
    planning: PlanningConfig
    trace_recorded: bool
    conclusion_validated: bool


    def __post_init__(self) -> None:
        if not self.operation_id or not self.operation_id.strip():
            raise ReasoningEngineeringError("ReasoningOperation requires an operation_id")


@dataclass(frozen=True)
class ReasoningVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class PlanningVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class ReasoningRisk:
    score: float
    level: str
    factors: List[str] = field(default_factory=list)


def check_reasoning(reasoning: ReasoningConfig) -> ReasoningVerdict:
    reasons: List[str] = []
    if not reasoning.decomposition_enabled:
        reasons.append("decomposition-disabled")
    if not reasoning.search_configured:
        reasons.append("search-unconfigured")
    if not reasoning.verification_enabled:
        reasons.append("verification-disabled")
    if not reasoning.step_budget_set:
        reasons.append("step-budget-unset")
    return ReasoningVerdict(not reasons, reasons)


# Contradiction reasons: a config that *claims* a verification/validation
# result without having done the work it depends on. These are active
# false claims, not mere omissions, so they are weighted above a plain
# missing-flag reason in score_reasoning_risk.
_CONTRADICTION_PREFIX = "contradiction:"


def _check_action_sequencing(planning: PlanningConfig) -> List[str]:
    """Return sequencing defects in the plan's action dependency graph.

    Detects two structural defects that make a plan unexecutable: a
    **dependency cycle** (actions that depend on each other, directly or
    transitively, so no action can be first) and a **dangling reference**
    (a dependency to an action id not in the plan). Both are soundness
    defects, not omissions.
    """
    defects: List[str] = []
    deps = planning.action_dependencies
    if not deps:
        return defects
    actions = set(deps)
    for action, dependencies in deps.items():
        for dependency in dependencies:
            if dependency not in actions:
                defects.append(f"dangling-dependency:{action}->{dependency}")
    if defects:
        # A dangling reference already makes the plan unexecutable; still
        # check cycles for completeness of the defect list.
        pass
    # Cycle detection: iterative white/gray/black DFS.
    WHITE, GRAY, BLACK = 0, 1, 2
    color = {a: WHITE for a in actions}
    stack: List[str] = []

    def visit(node: str) -> None:
        color[node] = GRAY
        stack.append(node)
        for nxt in deps.get(node, ()):  # noqa: SIM118 - only valid ids matter
            if nxt not in actions:
                continue
            if color[nxt] == GRAY:
                cycle = stack[stack.index(nxt):] + [nxt]
                defects.append("dependency-cycle:" + "->".join(cycle))
            elif color[nxt] == WHITE:
                visit(nxt)
        stack.pop()
        color[node] = BLACK

    for action in sorted(actions):
        if color[action] == WHITE:
            visit(action)
    return defects


def check_planning(planning: PlanningConfig) -> PlanningVerdict:
    reasons: List[str] = []
    if not planning.goal_formulated:
        reasons.append("goal-unformulated")
    if not planning.actions_enumerated:
        reasons.append("actions-unenumerated")
    if not planning.preconditions_checked:
        reasons.append("preconditions-unchecked")
    if not planning.plan_verified:
        reasons.append("plan-unverified")
    # A claim of verification without its prerequisites is a contradiction,
    # not just an omission: plan_verified=True is unsound when the goal was
    # never formulated, the actions were never enumerated, or the
    # preconditions were never checked. Flag it explicitly so the risk
    # score reflects the false claim, not only the missing work.
    if planning.plan_verified:
        if not planning.goal_formulated:
            reasons.append(_CONTRADICTION_PREFIX + "verification-claim-without-goal")
        if not planning.actions_enumerated:
            reasons.append(_CONTRADICTION_PREFIX + "verification-claim-without-actions")
        if not planning.preconditions_checked:
            reasons.append(_CONTRADICTION_PREFIX + "verification-claim-without-preconditions")
    # Sequencing soundness: a plan with a cyclic or dangling dependency is
    # structurally unexecutable, so a verified claim over it is a false claim.
    sequencing_defects = _check_action_sequencing(planning)
    for defect in sequencing_defects:
        reasons.append(defect)
        if planning.plan_verified:
            reasons.append(_CONTRADICTION_PREFIX + "verification-claim-with-" + defect)
    return PlanningVerdict(not reasons, reasons)


def score_reasoning_risk(
    operation: ReasoningOperation, reasoning_verdict: ReasoningVerdict,
    planning_verdict: PlanningVerdict, invalid_conclusion: bool = False,
) -> ReasoningRisk:
    """Score a reasoning operation's engineering risk (0-100).

    Contradiction reasons (a config claiming a verification/validation
    result without the work it depends on) are weighted above plain
    omission reasons: a false claim is a soundness defect, not merely a
    missing flag.
    """
    score = 0.0
    factors: List[str] = []
    if invalid_conclusion:
        score += 30.0
        factors.append("invalid-conclusion")
    for reason in reasoning_verdict.reasons:
        score += 30.0 if reason.startswith(_CONTRADICTION_PREFIX) else 20.0
        factors.append(reason)
    for reason in planning_verdict.reasons:
        score += 30.0 if reason.startswith(_CONTRADICTION_PREFIX) else 20.0
        factors.append(reason)
    # Operation-level contradiction: a conclusion cannot be validated when
    # verification was never enabled. Claiming a validated conclusion on an
    # unverified reasoning config is an active false claim.
    if operation.conclusion_validated and not operation.reasoning.verification_enabled:
        score += 30.0
        factors.append(_CONTRADICTION_PREFIX + "validated-conclusion-without-verification")
    if not operation.trace_recorded:
        score += 15.0
        factors.append("trace-unrecorded")
    if not operation.conclusion_validated:
        score += 10.0
        factors.append("conclusion-unvalidated")
    score = min(score, 100.0)
    if score >= 70.0:
        level = "critical"
    elif score >= 40.0:
        level = "high"
    elif score >= 20.0:
        level = "medium"
    else:
        level = "low"
    return ReasoningRisk(score, level, factors)


__all__ = [
    "ReasoningConfig",
    "PlanningConfig",
    "ReasoningOperation",
    "ReasoningEngineeringError",
    "ReasoningVerdict",
    "PlanningVerdict",
    "ReasoningRisk",
    "check_reasoning",
    "check_planning",
    "score_reasoning_risk",
]
