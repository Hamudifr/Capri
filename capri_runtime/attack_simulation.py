"""Breach & attack simulation (S100): attack-step models, control
validation, simulation campaigns, and coverage.

A dependency-free reference model of the BAS layer, encoded as tested
primitives (stdlib only) so it can be trained against offline.

Covers:
- Attack techniques: technique models with prerequisites and
  expected impact
- Attack steps: ordered steps that emulate a technique against a
  target
- Controls: security controls with detection/prevention capability
- Simulation campaigns: run attack steps and validate whether
  controls detect or prevent them
- Coverage: which controls were validated by which simulations
- Reports: simulation results with control-efficacy scoring
"""

from __future__ import annotations

from dataclasses import dataclass, field

__all__ = [
    "AttackSimulationError",
    "Control",
    "AttackTechnique",
    "AttackStep",
    "AttackSimulation",
    "StepResult",
    "SimulationReport",
    "Campaign",
]


class AttackSimulationError(Exception):
    """Raised on invalid attack-simulation inputs."""


@dataclass
class Control:
    """A security control with detection/prevention capability."""

    name: str
    kind: str            # preventive, detective, corrective
    detects: frozenset[str] = frozenset()   # technique classes it detects
    prevents: frozenset[str] = frozenset()  # technique classes it prevents


@dataclass
class AttackTechnique:
    """An attack technique model."""

    name: str
    technique_class: str      # e.g. phishing, exploitation, credential
    prerequisites: list[str] = field(default_factory=list)
    impact: str = "medium"    # low, medium, high, critical


@dataclass
class AttackStep:
    """A single simulated attack step."""

    step_id: str
    technique: str
    target: str
    prerequisite_satisfied: bool = True


@dataclass
class StepResult:
    """Result of one simulated attack step."""

    step: AttackStep
    executed: bool
    detected: bool
    prevented: bool
    detected_by: list[str] = field(default_factory=list)
    prevented_by: list[str] = field(default_factory=list)


@dataclass
class AttackSimulation:
    """A single attack simulation over a technique against controls."""

    technique: AttackTechnique
    steps: list[AttackStep] = field(default_factory=list)
    controls: list[Control] = field(default_factory=list)
    results: list[StepResult] = field(default_factory=list)

    def add_step(self, step: AttackStep) -> "AttackSimulation":
        self.steps.append(step)
        return self

    def add_control(self, control: Control) -> "AttackSimulation":
        self.controls.append(control)
        return self

    def run(self) -> "AttackSimulation":
        """Execute the simulation steps against the controls."""
        for step in self.steps:
            if not step.prerequisite_satisfied:
                self.results.append(StepResult(
                    step, False, False, False))
                continue
            detected_by: list[str] = []
            prevented_by: list[str] = []
            for control in self.controls:
                if step.technique in control.detects:
                    detected_by.append(control.name)
                if step.technique in control.prevents:
                    prevented_by.append(control.name)
            executed = not prevented_by
            self.results.append(StepResult(
                step, executed, bool(detected_by), bool(prevented_by),
                detected_by, prevented_by))
        return self

    @property
    def success(self) -> bool:
        """The attack succeeded if any step executed and none prevented."""
        executed = [r for r in self.results if r.executed]
        return bool(executed) and not any(r.executed and r.prevented
                                          for r in self.results)

    @property
    def detection_coverage(self) -> float:
        if not self.results:
            return 0.0
        detected = sum(1 for r in self.results if r.detected)
        return detected / len(self.results)


@dataclass
class SimulationReport:
    """A report over simulation results."""

    simulations: list[AttackSimulation] = field(default_factory=list)

    def add(self, simulation: AttackSimulation) -> None:
        self.simulations.append(simulation)

    @property
    def control_efficacy(self) -> dict[str, float]:
        """Per-control efficacy: fraction of steps it detected."""
        efficacy: dict[str, list[float]] = {}
        for simulation in self.simulations:
            for result in simulation.results:
                for control_name in result.detected_by:
                    efficacy.setdefault(control_name, []).append(1.0)
                for control_name in result.prevented_by:
                    efficacy.setdefault(control_name, []).append(1.0)
                for control in simulation.controls:
                    if control.name not in result.detected_by \
                            and control.name not in result.prevented_by:
                        if result.executed or result.detected:
                            efficacy.setdefault(control.name, []).append(0.0)
        return {name: sum(vals) / len(vals) for name, vals in efficacy.items()}

    @property
    def validated_controls(self) -> set[str]:
        return set(self.control_efficacy.keys())

    def summary(self) -> str:
        total = len(self.simulations)
        succeeded = sum(1 for s in self.simulations if s.success)
        return (f"{total} simulations, {succeeded} succeeded, "
                f"{len(self.validated_controls)} controls validated")


@dataclass
class Campaign:
    """A BAS campaign: multiple simulations."""

    name: str
    report: SimulationReport = field(default_factory=SimulationReport)

    def add(self, simulation: AttackSimulation) -> None:
        self.report.add(simulation)

    def run(self) -> SimulationReport:
        """Run all queued simulations and return the report."""
        for simulation in self.report.simulations:
            simulation.run()
        return self.report
