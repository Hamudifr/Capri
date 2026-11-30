"""Security exercises & tabletop modeling (S120): exercise planning,
scenario progression, objective tracking, and after-action scoring.

A dependency-free reference model of the exercise layer, encoded as
tested primitives (stdlib only) so it can be trained against offline.

Covers:
- Exercises: scoped security exercises with types (tabletop,
  simulation, red-team, purple-team)
- Objectives: what the exercise is meant to test
- Scenario events: inject-style events that progress the scenario
- Participants: teams participating with roles
- Response tracking: actions taken by teams against events
- Exercise scoring: objective achievement, response timeliness, and
  after-action ratings
"""

from __future__ import annotations

from dataclasses import dataclass, field

__all__ = [
    "ExerciseError",
    "ExerciseObjective",
    "Exercise",
    "ScenarioEvent",
    "ExerciseParticipant",
    "ResponseAction",
    "ObjectiveResult",
    "ExerciseReport",
    "score_exercise",
]


class ExerciseError(Exception):
    """Raised on invalid exercise inputs."""


@dataclass(frozen=True)
class ExerciseObjective:
    """An objective the exercise is meant to test."""

    name: str
    category: str = "general"    # detection, response, comms, recovery

    def __post_init__(self) -> None:
        valid = {"general", "detection", "response", "comms",
                 "recovery"}
        if self.category not in valid:
            raise ExerciseError(f"unknown category: {self.category}")


@dataclass
class Exercise:
    """A security exercise."""

    name: str
    kind: str = "tabletop"      # tabletop, simulation, red-team
    objectives: list[ExerciseObjective] = field(default_factory=list)
    events: list[ScenarioEvent] = field(default_factory=list)

    def __post_init__(self) -> None:
        if self.kind not in ("tabletop", "simulation", "red-team",
                             "purple-team"):
            raise ExerciseError(f"unknown exercise kind: {self.kind}")

    def add_objective(self, objective: ExerciseObjective) -> None:
        self.objectives.append(objective)

    def add_event(self, event: ScenarioEvent) -> None:
        self.events.append(event)


@dataclass
class ScenarioEvent:
    """A scenario event injected during the exercise."""

    event_id: str
    description: str
    objective: str = ""
    t_minutes: float = 0.0     # simulated minutes since exercise start
    severity: str = "medium"


@dataclass
class ExerciseParticipant:
    """A team participating in the exercise."""

    team: str
    role: str = "responder"    # responder, observer, adversary


@dataclass
class ResponseAction:
    """An action taken by a team in response to an event."""

    team: str
    event_id: str
    objective: str
    at_minutes: float
    correct: bool = True


@dataclass
class ObjectiveResult:
    """The result for one objective."""

    objective: str
    achieved: bool
    latency_minutes: float


@dataclass
class ExerciseReport:
    """An exercise evaluation report."""

    score: float
    level: str
    objective_results: list[ObjectiveResult] = field(default_factory=list)
    findings: list[str] = field(default_factory=list)


def score_exercise(exercise: Exercise,
                   actions: list[ResponseAction],
                   target_latency_minutes: float = 30.0) -> ExerciseReport:
    """Score an exercise from objective achievement and response
    latency."""
    results: list[ObjectiveResult] = []
    findings: list[str] = []
    for objective in exercise.objectives:
        related = [a for a in actions if a.objective == objective.name]
        achieved = any(a.correct for a in related)
        latency = min((a.at_minutes for a in related if a.correct),
                      default=float("inf"))
        if achieved and latency > target_latency_minutes:
            findings.append(
                f"{objective.name}: responded late "
                f"({latency:.1f}m > {target_latency_minutes:.1f}m)")
        if not achieved:
            findings.append(f"{objective.name}: objective not met")
        results.append(ObjectiveResult(objective.name, achieved,
                                       latency if latency !=
                                       float("inf") else -1.0))
    achieved_count = sum(1 for r in results if r.achieved)
    total = len(exercise.objectives) or 1
    objective_score = achieved_count / total * 70.0
    timely = sum(1 for r in results
                 if r.achieved and r.latency_minutes >= 0
                 and r.latency_minutes <= target_latency_minutes)
    timeliness_score = timely / total * 30.0
    score = objective_score + timeliness_score
    if score >= 80:
        level = "excellent"
    elif score >= 60:
        level = "good"
    elif score >= 40:
        level = "fair"
    else:
        level = "poor"
    return ExerciseReport(score, level, results, findings)
