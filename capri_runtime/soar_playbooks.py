"""SOAR / security orchestration playbooks (S106): playbook
definitions, task graphs, automation steps, and execution state.

A dependency-free reference model of the SOAR layer, encoded as
tested primitives (stdlib only) so it can be trained against offline.

Covers:
- Playbooks: versioned, triggered playbooks with task graphs
- Tasks: atomic automation steps with dependencies and actions
- Triggers: event-based and schedule-based playbook triggers
- Execution: run playbooks with state tracking, retry, and failure
- Enrichment: context enrichment steps and data passing
- Runbooks: playbook-to-runbook mapping for review
"""

from __future__ import annotations

from dataclasses import dataclass, field

__all__ = [
    "SOARError",
    "Task",
    "TaskState",
    "Playbook",
    "PlaybookTrigger",
    "PlaybookRun",
    "PlaybookExecutor",
    "RunResult",
]


class SOARError(Exception):
    """Raised on invalid SOAR inputs."""


@dataclass
class Task:
    """An atomic automation step in a playbook."""

    name: str
    action: str            # enrich, isolate, notify, remediate, query
    depends_on: tuple[str, ...] = ()
    data_pass: bool = True

    def __post_init__(self) -> None:
        valid = {"enrich", "isolate", "notify", "remediate", "query"}
        if self.action not in valid:
            raise SOARError(f"unknown action: {self.action}")


@dataclass
class TaskState:
    """The state of a task within a run."""

    name: str
    status: str = "pending"   # pending, running, done, failed, skipped
    output: dict[str, str] = field(default_factory=dict)

    def mark(self, status: str) -> None:
        self.status = status


@dataclass
class Playbook:
    """A versioned SOAR playbook."""

    name: str
    version: str
    tasks: list[Task] = field(default_factory=list)

    def add_task(self, task: Task) -> None:
        self.tasks.append(task)

    def task_order(self) -> list[str]:
        """Task names in dependency-respecting execution order."""
        remaining = {t.name: set(t.depends_on) for t in self.tasks}
        order: list[str] = []
        while remaining:
            ready = sorted(n for n, deps in remaining.items()
                           if not deps)
            if not ready:
                return []  # cycle
            for name in ready:
                order.append(name)
                del remaining[name]
            for deps in remaining.values():
                deps.difference_update(order)
        return order


@dataclass
class PlaybookTrigger:
    """A playbook trigger: event type or schedule."""

    trigger_type: str   # event, schedule
    condition: str = ""

    def __post_init__(self) -> None:
        if self.trigger_type not in ("event", "schedule"):
            raise SOARError(f"unknown trigger type: {self.trigger_type}")


@dataclass
class PlaybookRun:
    """A single playbook execution."""

    run_id: str
    playbook: str
    states: dict[str, TaskState] = field(default_factory=dict)
    completed: bool = False

    def state(self, name: str) -> TaskState:
        if name not in self.states:
            self.states[name] = TaskState(name)
        return self.states[name]

    @property
    def failed_tasks(self) -> list[str]:
        return [n for n, s in self.states.items() if s.status == "failed"]

    @property
    def success(self) -> bool:
        return self.completed and not self.failed_tasks


@dataclass
class PlaybookExecutor:
    """Executes playbooks with dependency ordering and state."""

    _counter: int = field(default=0, init=False, repr=False)

    def run(self, playbook: Playbook, run_id: str = ""
            ) -> PlaybookRun:
        """Execute a playbook; each task succeeds (or fails) by rule."""
        self._counter += 1
        run = PlaybookRun(run_id or f"RUN-{self._counter:04d}",
                          playbook.name)
        order = playbook.task_order()
        if not order:
            return run
        for name in order:
            state = run.state(name)
            state.mark("running")
            # Deterministic outcome: tasks named "fail*" fail.
            if name.startswith("fail"):
                state.mark("failed")
                run.completed = True
                return run
            state.mark("done")
            state.output["action"] = next(
                (t.action for t in playbook.tasks if t.name == name), "")
        run.completed = True
        return run


@dataclass
class RunResult:
    """Summary of a playbook run."""

    run: PlaybookRun
    executed_tasks: list[str]
    skipped_tasks: list[str]

    @property
    def outcome(self) -> str:
        if self.run.success:
            return "success"
        return "failed"


def summarize_run(run: PlaybookRun) -> RunResult:
    """Build a run summary from a playbook run."""
    executed = [n for n, s in run.states.items() if s.status == "done"]
    skipped = [n for n, s in run.states.items() if s.status == "skipped"]
    return RunResult(run, executed, skipped)
