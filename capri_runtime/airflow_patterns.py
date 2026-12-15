"""Apache Airflow workflow patterns core (S816).

Deterministic, stdlib-only model of the Apache Airflow platform for
programmatically authoring, scheduling, and monitoring workflows. Airflow
defines workflows as code in **DAGs** (Directed Acyclic Graphs) of **tasks**;
each task runs an **operator**, **sensors** wait on external events, **hooks**
and **connections** access external systems, the **scheduler** triggers tasks
on a **schedule** (with catchup control), and **dependencies** (upstream/
downstream, branching, XCom) wire tasks together.

The adoptable deterministic core is the **classification, idiom selection,
anti-pattern detection, and review machinery**:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> the Airflow area a
  concern or component belongs to;
* ``IDIOMS`` / ``select_idiom(area)`` -> the recommended technique for an
  area;
* ``ANTI_PATTERNS`` / ``_ANTI_DEFS`` / ``detect_anti_pattern(text)`` ->
  detect documented Airflow anti-patterns;
* ``AirflowReview`` / ``format_review(review)`` -> render a deterministic
  review.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

__all__ = [
    "AREA_DAGS",
    "AREA_TASKS",
    "AREA_OPERATORS",
    "AREA_SENSORS",
    "AREA_HOOKS",
    "AREA_SCHEDULING",
    "AREA_DEPENDENCIES",
    "PATTERN_AREAS",
    "IDIOMS",
    "ANTI_PATTERNS",
    "classify_pattern_area",
    "select_idiom",
    "select_dag_kind",
    "select_task_kind",
    "select_operator_kind",
    "select_sensor_kind",
    "select_hook_kind",
    "select_schedule_kind",
    "select_dependency_kind",
    "detect_anti_pattern",
    "airflow_dags_decision",
    "airflow_tasks_decision",
    "airflow_operators_decision",
    "airflow_sensors_decision",
    "airflow_hooks_decision",
    "airflow_scheduling_decision",
    "airflow_dependencies_decision",
    "airflow_anti_unbounded_catchup_decision",
    "airflow_anti_blocking_sensor_decision",
    "airflow_anti_hardcoded_connection_decision",
    "airflow_anti_task_without_retry_decision",
    "airflow_anti_orphan_task_decision",
    "airflow_anti_dag_without_schedule_decision",
    "AirflowReview",
    "format_review",
    "AirflowPlan",
    "plan_pipeline",
    "format_plan",
]

AREA_DAGS = "dags"
AREA_TASKS = "tasks"
AREA_OPERATORS = "operators"
AREA_SENSORS = "sensors"
AREA_HOOKS = "hooks"
AREA_SCHEDULING = "scheduling"
AREA_DEPENDENCIES = "dependencies"

PATTERN_AREAS: Dict[str, str] = {
    AREA_DAGS: "Author workflows as code in DAGs with parameters and catchup control",
    AREA_TASKS: "Define tasks with clear ownership and a retry policy",
    AREA_OPERATORS: "Select and configure operators for each unit of work",
    AREA_SENSORS: "Wait on external events with sensors that poke without blocking",
    AREA_HOOKS: "Access external systems through hooks and managed connections",
    AREA_SCHEDULING: "Set schedules and catchup bounds so runs are controlled",
    AREA_DEPENDENCIES: "Wire tasks with dependencies, branching, and XCom",
}

IDIOMS: Dict[str, str] = {
    AREA_DAGS: "Write DAGs as code with a stable id and explicit parameters",
    AREA_TASKS: "Give each task a clear owner and a bounded retry policy",
    AREA_OPERATORS: "Pick the right operator and pin its behavior",
    AREA_SENSORS: "Poll with sensors using a soft timeout, not a blocking wait",
    AREA_HOOKS: "Reach external systems through hooks and connection settings",
    AREA_SCHEDULING: "Set the schedule and bound catchup to avoid run storms",
    AREA_DEPENDENCIES: "Express ordering with dependencies and branching explicitly",
}

_CLASSIFY_SIGNALS = {
    AREA_DAGS: ("dag", "workflow", "dag run", "dag definition", "dag id"),
    AREA_TASKS: ("task", "task instance", "task definition", "task retries"),
    AREA_OPERATORS: ("operator", "custom operator", "operator selection", "bashoperator", "pythonoperator"),
    AREA_SENSORS: ("sensor", "sensor poke", "wait on event", "sensor timeout"),
    AREA_HOOKS: ("hook", "connection", "external system", "hook and connection"),
    AREA_SCHEDULING: ("schedule", "catchup", "timetable", "schedule interval", "cron schedule"),
    AREA_DEPENDENCIES: ("dependency", "upstream", "downstream", "branching", "xcom", "task dependency"),
}

# Anti-pattern -> problem.
ANTI_PATTERNS: Dict[str, str] = {
    "unbounded_catchup": "catchup is enabled without bounds, causing a run storm",
    "blocking_sensor": "a sensor blocks the worker instead of poking",
    "hardcoded_connection": "credentials or connections are hardcoded in the DAG",
    "task_without_retry": "a task has no retry policy for transient failures",
    "orphan_task": "a task is not connected to the DAG's dependencies",
    "dag_without_schedule": "a DAG has no schedule or catchup control",
}


def classify_pattern_area(concern: str) -> str:
    """Classify an Airflow concern into an Airflow pattern area."""
    c = concern.strip().lower()
    for area in (AREA_DAGS, AREA_TASKS, AREA_OPERATORS, AREA_SENSORS, AREA_HOOKS,
                 AREA_SCHEDULING, AREA_DEPENDENCIES):
        if any(sig in c for sig in _CLASSIFY_SIGNALS[area]):
            return area
    return AREA_DAGS


def select_idiom(area: str) -> str:
    """Return the recommended technique for an Airflow area."""
    return IDIOMS.get(area, IDIOMS[AREA_DAGS])


def select_dag_kind(kind: str) -> str:
    """Select a DAG kind (batch/streaming/event/custom)."""
    k = kind.strip().lower()
    if "stream" in k or "streaming" in k:
        return "streaming"
    if "event" in k or "event-driven" in k:
        return "event"
    return "batch"


def select_task_kind(kind: str) -> str:
    """Select a task kind (compute/io/transfer/wait)."""
    k = kind.strip().lower()
    if "transfer" in k or "copy" in k or "load" in k:
        return "transfer"
    if "wait" in k or "sensor" in k:
        return "wait"
    if "io" in k or "network" in k or "fetch" in k:
        return "io"
    return "compute"


def select_operator_kind(kind: str) -> str:
    """Select an operator kind (python/bash/sql/sensor/transfer)."""
    k = kind.strip().lower()
    if "bash" in k:
        return "bash"
    if "sql" in k or "database" in k:
        return "sql"
    if "sensor" in k or "wait" in k:
        return "sensor"
    if "transfer" in k or "copy" in k:
        return "transfer"
    return "python"


def select_sensor_kind(kind: str) -> str:
    """Select a sensor kind (file/http/db/custom)."""
    k = kind.strip().lower()
    if "file" in k or "s3" in k or "storage" in k:
        return "file"
    if "http" in k or "web" in k or "url" in k:
        return "http"
    if "db" in k or "database" in k or "sql" in k:
        return "db"
    return "custom"


def select_hook_kind(kind: str) -> str:
    """Select a hook kind (db/cloud/api/custom)."""
    k = kind.strip().lower()
    if "cloud" in k or "s3" in k or "gcs" in k:
        return "cloud"
    if "api" in k or "http" in k or "rest" in k:
        return "api"
    if "db" in k or "database" in k or "sql" in k:
        return "db"
    return "custom"


def select_schedule_kind(kind: str) -> str:
    """Select a schedule kind (cron/interval/once)."""
    k = kind.strip().lower()
    if "cron" in k:
        return "cron"
    if "interval" in k or "timedelta" in k:
        return "interval"
    return "once"


def select_dependency_kind(kind: str) -> str:
    """Select a dependency kind (linear/branch/xcom/cross)."""
    k = kind.strip().lower()
    if "branch" in k or "conditional" in k:
        return "branch"
    if "xcom" in k or "pass data" in k:
        return "xcom"
    if "cross" in k or "cross-dag" in k:
        return "cross"
    return "linear"


_ANTI_DEFS: Dict[str, Dict[str, Tuple[str, ...]]] = {
    "unbounded_catchup": {
        "affirm": ("catchup enabled without bounds", "unbounded catchup", "catchup without a limit", "catchup runs unbounded"),
        "guard": ("catchup bounded", "catchup disabled", "catchup limit set", "catchup controlled"),
    },
    "blocking_sensor": {
        "affirm": ("sensor blocks the worker", "blocking sensor", "sensor blocks instead of poking", "sensor wait blocks"),
        "guard": ("sensor pokes", "sensor non-blocking", "sensor uses poke", "sensor soft timeout"),
    },
    "hardcoded_connection": {
        "affirm": ("credentials hardcoded in the dag", "hardcoded connection", "connection hardcoded", "secrets in the dag"),
        "guard": ("connection managed", "credentials externalized", "connection from settings", "secrets external"),
    },
    "task_without_retry": {
        "affirm": ("task without a retry policy", "task has no retry", "no retry on the task", "task retry missing"),
        "guard": ("task has a retry", "retry policy set", "retry configured", "task retries set"),
    },
    "orphan_task": {
        "affirm": ("task not connected to the dag", "orphan task", "task disconnected from dag", "task absent from dag dependencies"),
        "guard": ("task connected to the dag", "task in dag dependencies", "task wired to dag", "task has dependencies"),
    },
    "dag_without_schedule": {
        "affirm": ("dag without a schedule", "dag has no schedule", "no schedule on the dag", "dag schedule missing"),
        "guard": ("dag has a schedule", "schedule set on the dag", "dag schedule configured", "schedule defined"),
    },
}


def detect_anti_pattern(text: str) -> List[str]:
    """Return the anti-patterns affirmed by text (empty when none or guarded)."""
    t = text.lower()
    found: List[str] = []
    for name, defs in _ANTI_DEFS.items():
        fires = defs["affirm"]
        guards = defs["guard"]
        if any((f.lower() in t for f in fires)) and (not any((g.lower() in t for g in guards))):
            found.append(name)
    return found


def airflow_dags_decision(ok: bool) -> dict:
    """Decide the dags decision.

    Grounded in the Airflow idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"dags": bool, "reason": str}``.
    """
    if ok:
        return {"dags": True, "reason": "Write DAGs as code with a stable id and explicit parameters"}
    return {"dags": False, "reason": "the dags idiom is not satisfied"}


def airflow_tasks_decision(ok: bool) -> dict:
    """Decide the tasks decision.

    Grounded in the Airflow idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"tasks": bool, "reason": str}``.
    """
    if ok:
        return {"tasks": True, "reason": "Give each task a clear owner and a bounded retry policy"}
    return {"tasks": False, "reason": "the tasks idiom is not satisfied"}


def airflow_operators_decision(ok: bool) -> dict:
    """Decide the operators decision.

    Grounded in the Airflow idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"operators": bool, "reason": str}``.
    """
    if ok:
        return {"operators": True, "reason": "Pick the right operator and pin its behavior"}
    return {"operators": False, "reason": "the operators idiom is not satisfied"}


def airflow_sensors_decision(ok: bool) -> dict:
    """Decide the sensors decision.

    Grounded in the Airflow idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"sensors": bool, "reason": str}``.
    """
    if ok:
        return {"sensors": True, "reason": "Poll with sensors using a soft timeout, not a blocking wait"}
    return {"sensors": False, "reason": "the sensors idiom is not satisfied"}


def airflow_hooks_decision(ok: bool) -> dict:
    """Decide the hooks decision.

    Grounded in the Airflow idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"hooks": bool, "reason": str}``.
    """
    if ok:
        return {"hooks": True, "reason": "Reach external systems through hooks and connection settings"}
    return {"hooks": False, "reason": "the hooks idiom is not satisfied"}


def airflow_scheduling_decision(ok: bool) -> dict:
    """Decide the scheduling decision.

    Grounded in the Airflow idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"scheduling": bool, "reason": str}``.
    """
    if ok:
        return {"scheduling": True, "reason": "Set the schedule and bound catchup to avoid run storms"}
    return {"scheduling": False, "reason": "the scheduling idiom is not satisfied"}


def airflow_dependencies_decision(ok: bool) -> dict:
    """Decide the dependencies decision.

    Grounded in the Airflow idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"dependencies": bool, "reason": str}``.
    """
    if ok:
        return {"dependencies": True, "reason": "Express ordering with dependencies and branching explicitly"}
    return {"dependencies": False, "reason": "the dependencies idiom is not satisfied"}


def airflow_anti_unbounded_catchup_decision(clean: bool) -> dict:
    """Decide the airflow anti-unbounded_catchup decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: catchup is enabled without bounds, causing a run storm"}
    return {"clean": False, "reason": "anti-pattern present: catchup is enabled without bounds, causing a run storm"}


def airflow_anti_blocking_sensor_decision(clean: bool) -> dict:
    """Decide the airflow anti-blocking_sensor decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: a sensor blocks the worker instead of poking"}
    return {"clean": False, "reason": "anti-pattern present: a sensor blocks the worker instead of poking"}


def airflow_anti_hardcoded_connection_decision(clean: bool) -> dict:
    """Decide the airflow anti-hardcoded_connection decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: credentials or connections are hardcoded in the DAG"}
    return {"clean": False, "reason": "anti-pattern present: credentials or connections are hardcoded in the DAG"}


def airflow_anti_task_without_retry_decision(clean: bool) -> dict:
    """Decide the airflow anti-task_without_retry decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: a task has no retry policy for transient failures"}
    return {"clean": False, "reason": "anti-pattern present: a task has no retry policy for transient failures"}


def airflow_anti_orphan_task_decision(clean: bool) -> dict:
    """Decide the airflow anti-orphan_task decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: a task is not connected to the DAG's dependencies"}
    return {"clean": False, "reason": "anti-pattern present: a task is not connected to the DAG's dependencies"}


def airflow_anti_dag_without_schedule_decision(clean: bool) -> dict:
    """Decide the airflow anti-dag_without_schedule decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: a DAG has no schedule or catchup control"}
    return {"clean": False, "reason": "anti-pattern present: a DAG has no schedule or catchup control"}


@dataclass(frozen=True)
class AirflowReview:
    """A deterministic Airflow review."""

    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def format_review(review: AirflowReview) -> str:
    """Render the Airflow review report."""
    lines = ["# Airflow Pattern Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    if review.anti_patterns:
        lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}")
    else:
        lines.append("- anti-patterns: none")
    return "\n".join(lines) + "\n"


@dataclass(frozen=True)
class AirflowPlan:
    """A deterministic Airflow plan."""

    concern: str
    area: str
    dag_kind: str
    task_kind: str
    operator_kind: str
    sensor_kind: str
    hook_kind: str
    schedule_kind: str
    dependency_kind: str
    idiom: str
    anti_pattern: Optional[str]


def plan_pipeline(
    concern: str,
    dag: str = "",
    task: str = "",
    operator: str = "",
    sensor: str = "",
    hook: str = "",
    schedule: str = "",
    dependency: str = "",
) -> AirflowPlan:
    """Compose a deterministic Airflow plan from the inputs."""
    area = classify_pattern_area(concern)
    dag_text = dag or concern
    task_text = task or concern
    operator_text = operator or concern
    sensor_text = sensor or concern
    hook_text = hook or concern
    schedule_text = schedule or concern
    dependency_text = dependency or concern
    hits = detect_anti_pattern(concern + " " + schedule + " " + sensor)
    return AirflowPlan(
        concern=concern,
        area=area,
        dag_kind=select_dag_kind(dag_text),
        task_kind=select_task_kind(task_text),
        operator_kind=select_operator_kind(operator_text),
        sensor_kind=select_sensor_kind(sensor_text),
        hook_kind=select_hook_kind(hook_text),
        schedule_kind=select_schedule_kind(schedule_text),
        dependency_kind=select_dependency_kind(dependency_text),
        idiom=select_idiom(area),
        anti_pattern=hits[0] if hits else None,
    )


def format_plan(plan: AirflowPlan) -> str:
    """Render the Airflow plan."""
    lines = ["# Airflow Pipeline Plan", ""]
    lines.append(f"- concern: {plan.concern}")
    lines.append(f"- area: {plan.area}")
    lines.append(f"- dag: {plan.dag_kind}")
    lines.append(f"- task: {plan.task_kind}")
    lines.append(f"- operator: {plan.operator_kind}")
    lines.append(f"- sensor: {plan.sensor_kind}")
    lines.append(f"- hook: {plan.hook_kind}")
    lines.append(f"- schedule: {plan.schedule_kind}")
    lines.append(f"- dependency: {plan.dependency_kind}")
    lines.append(f"- idiom: {plan.idiom}")
    if plan.anti_pattern:
        lines.append(f"- WARNING anti-pattern: {plan.anti_pattern}")
    return "\n".join(lines) + "\n"
