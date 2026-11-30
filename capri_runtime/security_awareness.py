"""Security awareness & human factors (S104): susceptibility
modeling, training effectiveness, reinforcement, and human-risk
scoring.

A dependency-free reference model of the human-factors layer of
security, encoded as tested primitives (stdlib only) so it can be
trained against offline.

Covers:
- User susceptibility: phishing-resistance scoring from signals
  (click behavior, report rate, training completion)
- Training campaigns: modules, completion tracking, due dates
- Reinforcement: spaced-reinforcement schedules and decay
- Human-risk scoring: combining susceptibility and behavior into
  risk levels
- Cohort analysis: group-level awareness metrics
"""

from __future__ import annotations

from dataclasses import dataclass, field

__all__ = [
    "AwarenessError",
    "UserSusceptibility",
    "TrainingModule",
    "TrainingAssignment",
    "TrainingCampaign",
    "ReinforcementSchedule",
    "HumanRiskAssessment",
    "HumanRiskScorer",
    "CohortMetrics",
]


class AwarenessError(Exception):
    """Raised on invalid awareness-model inputs."""


@dataclass
class UserSusceptibility:
    """A user's phishing/awareness susceptibility profile."""

    username: str
    click_rate: float = 0.0        # fraction of phishing clicks
    report_rate: float = 0.0       # fraction of phishing reported
    training_completion: float = 0.0
    last_training_days: int = 999

    def __post_init__(self) -> None:
        if not 0.0 <= self.click_rate <= 1.0:
            raise AwarenessError("click rate must be in [0, 1]")
        if not 0.0 <= self.report_rate <= 1.0:
            raise AwarenessError("report rate must be in [0, 1]")


@dataclass
class TrainingModule:
    """A security-awareness training module."""

    name: str
    duration_minutes: int = 15
    topics: tuple[str, ...] = ()


@dataclass
class TrainingAssignment:
    """A user's assigned training."""

    username: str
    module: str
    due_days: int = 30
    completed: bool = False
    completed_day: int | None = None


@dataclass
class TrainingCampaign:
    """A training campaign tracking assignments."""

    name: str
    assignments: list[TrainingAssignment] = field(default_factory=list)

    def assign(self, assignment: TrainingAssignment) -> None:
        self.assignments.append(assignment)

    def complete(self, username: str, module: str,
                 day: int) -> bool:
        for assignment in self.assignments:
            if assignment.username == username \
                    and assignment.module == module:
                assignment.completed = True
                assignment.completed_day = day
                return True
        return False

    def completion_rate(self) -> float:
        if not self.assignments:
            return 0.0
        done = sum(1 for a in self.assignments if a.completed)
        return done / len(self.assignments)

    def overdue(self, current_day: int) -> list[TrainingAssignment]:
        return [a for a in self.assignments
                if not a.completed
                and current_day > a.due_days]


@dataclass
class ReinforcementSchedule:
    """A spaced-reinforcement schedule for a user."""

    username: str
    interval_days: int = 14
    next_due_day: int = 0

    def due(self, current_day: int) -> bool:
        return current_day >= self.next_due_day

    def reinforce(self, current_day: int) -> int:
        """Mark reinforcement done; returns the next due day."""
        self.next_due_day = current_day + self.interval_days
        return self.next_due_day


@dataclass
class HumanRiskAssessment:
    """A user's human-risk assessment."""

    username: str
    score: float
    level: str
    factors: list[str] = field(default_factory=list)


class HumanRiskScorer:
    """Scores human risk from susceptibility and training state."""

    def score(self, susceptibility: UserSusceptibility,
              completed_training: bool,
              days_since_training: int) -> HumanRiskAssessment:
        """Score a user's human risk.

        Signals: click rate (high weight), report rate (protective),
        training completion, and training recency decay.
        """
        score = 0.0
        factors: list[str] = []
        score += susceptibility.click_rate * 60.0
        factors.append(f"click-rate:{susceptibility.click_rate:.2f}")
        score -= susceptibility.report_rate * 25.0
        factors.append(f"report-rate:{susceptibility.report_rate:.2f}")
        if completed_training:
            score -= 20.0
            factors.append("training-completed")
        # Recency decay: >60 days since training adds risk.
        if days_since_training > 60:
            score += min(days_since_training - 60, 120) * 0.5
            factors.append(f"stale-training:{days_since_training}d")
        score = max(0.0, min(score, 100.0))
        if score >= 60:
            level = "high"
        elif score >= 30:
            level = "medium"
        else:
            level = "low"
        return HumanRiskAssessment(
            susceptibility.username, score, level, factors)


@dataclass
class CohortMetrics:
    """Aggregate awareness metrics for a cohort."""

    cohort: str
    users: int
    avg_susceptibility: float
    training_completion: float

    @property
    def at_risk_users(self) -> int:
        return int(self.users * (self.avg_susceptibility / 100.0))


def cohort_metrics(cohort: str,
                   susceptibilities: list[UserSusceptibility],
                   completion_rate: float) -> CohortMetrics:
    """Build cohort metrics from user susceptibilities."""
    if not susceptibilities:
        return CohortMetrics(cohort, 0, 0.0, completion_rate)
    avg = sum(_susceptibility_score(s) for s in susceptibilities) \
        / len(susceptibilities)
    return CohortMetrics(cohort, len(susceptibilities), avg,
                         completion_rate)


def _susceptibility_score(susceptibility: UserSusceptibility) -> float:
    return max(0.0, min(100.0,
                        susceptibility.click_rate * 60.0
                        - susceptibility.report_rate * 25.0
                        + (10.0 if susceptibility.last_training_days > 60
                           else 0.0)))
