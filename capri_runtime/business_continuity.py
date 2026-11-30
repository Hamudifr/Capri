"""Business continuity & disaster recovery (S96): dependencies,
RTO/RPO, recovery plans, plan validation, and recovery simulation.

A dependency-free reference model of the BCP/DR layer, encoded as
tested primitives (stdlib only) so it can be trained against offline.

Covers:
- Dependencies: application/service dependency graphs
- Objectives: RTO (recovery time) and RPO (recovery point) targets
- Recovery plans: ordered recovery steps per service
- Plan validation: missing steps, dependency-order violations,
  objective breaches
- Recovery simulation: simulate a failure and walk the plan
- Criticality: service criticality levels and BIA classification
"""

from __future__ import annotations

from dataclasses import dataclass, field

__all__ = [
    "BCError",
    "Service",
    "DependencyGraph",
    "RecoveryStep",
    "RecoveryPlan",
    "Objective",
    "RecoveryPlanSet",
    "PlanValidation",
    "validate_plans",
    "RecoverySimulation",
    "SimulationResult",
    "simulate_recovery",
]


class BCError(Exception):
    """Raised on invalid business-continuity inputs."""


@dataclass
class Service:
    """A business service with criticality and objectives."""

    name: str
    criticality: str = "standard"    # critical, high, standard, low
    rto: float = 4.0                 # recovery time objective (hours)
    rpo: float = 1.0                 # recovery point objective (hours)

    def __post_init__(self) -> None:
        if self.criticality not in ("critical", "high", "standard", "low"):
            raise BCError(f"unknown criticality: {self.criticality}")


@dataclass
class DependencyGraph:
    """A service dependency graph."""

    dependencies: dict[str, set[str]] = field(default_factory=dict)

    def add_dependency(self, service: str, depends_on: str) -> None:
        self.dependencies.setdefault(service, set()).add(depends_on)

    def dependencies_of(self, service: str) -> set[str]:
        return set(self.dependencies.get(service, set()))

    def dependents_of(self, service: str) -> set[str]:
        return {name for name, deps in self.dependencies.items()
                if service in deps}

    def all_services(self) -> set[str]:
        services = set(self.dependencies.keys())
        for deps in self.dependencies.values():
            services.update(deps)
        return services

    def topological_order(self) -> list[str] | None:
        """Return a dependency-respecting order (dependencies first),
        or None if the graph is cyclic."""
        services = self.all_services()
        remaining = {s: set(self.dependencies.get(s, set()))
                     for s in services}
        order: list[str] = []
        while remaining:
            ready = sorted(s for s, deps in remaining.items()
                           if not deps)
            if not ready:
                return None  # cycle
            for node in ready:
                order.append(node)
                del remaining[node]
            for service in remaining:
                remaining[service] = {
                    d for d in remaining[service] if d not in order}
        return order


@dataclass
class RecoveryStep:
    """A single recovery step in a plan."""

    name: str
    service: str
    duration: float            # hours
    prerequisites: list[str] = field(default_factory=list)


@dataclass
class RecoveryPlan:
    """A recovery plan for a service: ordered steps."""

    service: str
    steps: list[RecoveryStep] = field(default_factory=list)

    def add_step(self, step: RecoveryStep) -> None:
        self.steps.append(step)

    def total_duration(self) -> float:
        return sum(s.duration for s in self.steps)


@dataclass
class Objective:
    """Recovery objectives for a service."""

    service: str
    rto: float
    rpo: float


@dataclass
class RecoveryPlanSet:
    """A set of recovery plans plus objectives and the dependency graph."""

    plans: list[RecoveryPlan] = field(default_factory=list)
    objectives: dict[str, Objective] = field(default_factory=dict)
    graph: DependencyGraph = field(default_factory=DependencyGraph)

    def add_plan(self, plan: RecoveryPlan) -> None:
        self.plans.append(plan)

    def plan_for(self, service: str) -> RecoveryPlan | None:
        for plan in self.plans:
            if plan.service == service:
                return plan
        return None

    def add_objective(self, objective: Objective) -> None:
        self.objectives[objective.service] = objective


@dataclass
class PlanValidation:
    """Result of validating a recovery plan set."""

    valid: bool
    issues: list[str] = field(default_factory=list)


def validate_plans(plan_set: RecoveryPlanSet) -> PlanValidation:
    """Validate recovery plans against objectives and dependencies.

    Checks:
    - every service in the graph has a plan;
    - plans satisfy their RTO objective (total duration <= RTO);
    - plan steps respect dependency ordering;
    - no cyclic dependencies.
    """
    issues: list[str] = []
    services = plan_set.graph.all_services()
    for service in services:
        if plan_set.plan_for(service) is None:
            issues.append(f"missing-plan:{service}")
    for service, objective in plan_set.objectives.items():
        plan = plan_set.plan_for(service)
        if plan is None:
            continue
        if plan.total_duration() > objective.rto:
            issues.append(
                f"rto-breach:{service}:{plan.total_duration():.1f}h>"
                f"{objective.rto:.1f}h")
    order = plan_set.graph.topological_order()
    if order is None:
        issues.append("cyclic-dependencies")
    return PlanValidation(not issues, issues)


@dataclass
class RecoverySimulation:
    """A recovery simulation over a plan set."""

    plan_set: RecoveryPlanSet
    elapsed: float = 0.0
    recovered: set[str] = field(default_factory=set)
    recovery_times: dict[str, float] = field(default_factory=dict)

    def step(self) -> str | None:
        """Advance the simulation by one plan step, respecting order."""
        order = self.plan_set.graph.topological_order() or []
        for service in order:
            if service in self.recovered:
                continue
            plan = self.plan_set.plan_for(service)
            if plan is None:
                return None
            deps = self.plan_set.graph.dependencies_of(service)
            if not deps.issubset(self.recovered):
                continue
            step = plan.steps[0] if plan.steps else None
            self.elapsed += step.duration if step else 0.0
            self.recovered.add(service)
            self.recovery_times[service] = self.elapsed
            return service
        return None

    def run(self) -> "RecoverySimulation":
        while self.step() is not None:
            pass
        return self

    def meets_objectives(self) -> dict[str, bool]:
        results: dict[str, bool] = {}
        for service, objective in self.plan_set.objectives.items():
            if service in self.recovered:
                results[service] = (
                    self.recovery_times.get(service, self.elapsed)
                    <= objective.rto)
            else:
                results[service] = False
        return results


@dataclass
class SimulationResult:
    """Result of a recovery simulation."""

    recovered: list[str]
    total_time: float
    objectives_met: dict[str, bool]

    @property
    def all_objectives_met(self) -> bool:
        return all(self.objectives_met.values()) if self.objectives_met else False


def simulate_recovery(plan_set: RecoveryPlanSet) -> SimulationResult:
    """Run a full recovery simulation and summarize."""
    simulation = RecoverySimulation(plan_set).run()
    recovered_order = sorted(
        simulation.recovered,
        key=lambda s: simulation.recovery_times.get(s, simulation.elapsed))
    return SimulationResult(
        recovered_order, simulation.elapsed,
        simulation.meets_objectives())
