"""Dagster data-pipeline orchestration patterns core (S815).

Deterministic, stdlib-only model of Dagster's cloud-native data pipeline
orchestrator. Dagster uses a **declarative, asset-centric** programming
model: you declare **assets** (tables, datasets, models, reports) as
Python functions, group them into **graphs**/**jobs**, drive them with
**schedules** (time-based) and **sensors** (event-based), organize them
with **partitions**, and observe the **lineage** between assets.

The adoptable deterministic core is the **classification, idiom selection,
anti-pattern detection, and review machinery**:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> the Dagster area
  a concern or component belongs to;
* ``IDIOMS`` / ``select_idiom(area)`` -> the recommended technique for an
  area;
* ``ANTI_PATTERNS`` / ``_ANTI_DEFS`` / ``detect_anti_pattern(text)`` ->
  detect documented Dagster anti-patterns;
* ``DagsterReview`` / ``format_review(review)`` -> render a deterministic
  review.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

__all__ = [
    "AREA_ASSETS",
    "AREA_OPS",
    "AREA_SCHEDULES",
    "AREA_SENSORS",
    "AREA_PARTITIONS",
    "AREA_GRAPHS",
    "AREA_JOBS",
    "PATTERN_AREAS",
    "IDIOMS",
    "ANTI_PATTERNS",
    "classify_pattern_area",
    "select_idiom",
    "select_schedule_kind",
    "select_partition_strategy",
    "select_sensor_trigger",
    "classify_asset_kind",
    "detect_anti_pattern",
    "dagster_assets_decision",
    "dagster_ops_decision",
    "dagster_schedules_decision",
    "dagster_sensors_decision",
    "dagster_partitions_decision",
    "dagster_graphs_decision",
    "dagster_jobs_decision",
    "dagster_anti_asset_without_owner_decision",
    "dagster_anti_op_without_io_decision",
    "dagster_anti_schedule_without_partition_decision",
    "dagster_anti_sensor_without_cursor_decision",
    "dagster_anti_orphan_asset_decision",
    "dagster_anti_unpartitioned_backfill_decision",
    "DagsterReview",
    "format_review",
    "DagsterPlan",
    "plan_pipeline",
    "format_plan",
]

AREA_ASSETS = "assets"
AREA_OPS = "ops"
AREA_SCHEDULES = "schedules"
AREA_SENSORS = "sensors"
AREA_PARTITIONS = "partitions"
AREA_GRAPHS = "graphs"
AREA_JOBS = "jobs"

PATTERN_AREAS: Dict[str, str] = {
    AREA_ASSETS: "Declare a software-defined asset (table, dataset, model, report) as the unit of data",
    AREA_OPS: "Define an op as a reusable unit of compute that produces or consumes data",
    AREA_SCHEDULES: "Drive asset materialization on a time-based schedule",
    AREA_SENSORS: "Trigger asset materialization on an event-based sensor",
    AREA_PARTITIONS: "Organize assets into partitions for incremental, scoped backfills",
    AREA_GRAPHS: "Group ops into a graph for structured, composable execution",
    AREA_JOBS: "Package a graph/assets into a job for execution and scheduling",
}

IDIOMS: Dict[str, str] = {
    AREA_ASSETS: "Declare assets with explicit dependencies so the lineage is explicit and testable",
    AREA_OPS: "Keep ops pure and composable; pass data explicitly between them",
    AREA_SCHEDULES: "Use schedules for time-driven materialization and bind them to a partition",
    AREA_SENSORS: "Use sensors for event-driven materialization with a persistent cursor",
    AREA_PARTITIONS: "Partition assets by a natural key so backfills are scoped and incremental",
    AREA_GRAPHS: "Compose ops into graphs to model the execution structure, not the data flow",
    AREA_JOBS: "Select the job that matches the execution need: graph for structure, asset for lineage",
}

_CLASSIFY_SIGNALS = {
    AREA_ASSETS: ("asset", "software-defined asset", "materialize", "dataset", "table", "model"),
    AREA_OPS: ("op", "compute", "unit of compute", "reusable", "transform"),
    AREA_SCHEDULES: ("schedule", "time-based", "cron", "interval", "time-driven"),
    AREA_SENSORS: ("sensor", "event-based", "event-driven", "trigger", "poll"),
    AREA_PARTITIONS: ("partition", "backfill", "incremental", "scoped", "partition key"),
    AREA_GRAPHS: ("graph", "composable", "execution structure", "compose ops"),
    AREA_JOBS: ("job", "execution", "package", "run target", "scheduled job"),
}

# Anti-pattern -> problem.
ANTI_PATTERNS: Dict[str, str] = {
    "asset_without_owner": "an asset is declared without a clear owner or dependency",
    "op_without_io": "an op has no defined inputs or outputs",
    "schedule_without_partition": "a schedule materializes without a partition scope",
    "sensor_without_cursor": "a sensor has no persistent cursor and reprocesses events",
    "orphan_asset": "an asset is declared but never produced or consumed",
    "unpartitioned_backfill": "a backfill runs over the whole asset instead of partitions",
}


def classify_pattern_area(concern: str) -> str:
    """Classify a Dagster concern into a Dagster pattern area."""
    c = concern.strip().lower()
    for area in (AREA_ASSETS, AREA_OPS, AREA_SCHEDULES, AREA_SENSORS,
                 AREA_PARTITIONS, AREA_GRAPHS, AREA_JOBS):
        if any(sig in c for sig in _CLASSIFY_SIGNALS[area]):
            return area
    return AREA_ASSETS


def select_idiom(area: str) -> str:
    """Return the recommended technique for a Dagster area."""
    return IDIOMS.get(area, IDIOMS[AREA_ASSETS])


def select_schedule_kind(cadence: str) -> str:
    """Select a schedule kind (cron/interval/manual)."""
    c = cadence.strip().lower()
    if "cron" in c or "daily" in c or "hourly" in c or "weekly" in c:
        return "cron"
    if "manual" in c or "on-demand" in c:
        return "manual"
    return "interval"


def select_partition_strategy(key: str) -> str:
    """Select a partition strategy (time/multi/static)."""
    k = key.strip().lower()
    if "multi" in k or "multiple" in k or "composite" in k:
        return "multi"
    if "static" in k or "fixed" in k or "manual" in k:
        return "static"
    return "time"


def select_sensor_trigger(trigger: str) -> str:
    """Select a sensor trigger (poll/webhook/event)."""
    t = trigger.strip().lower()
    if "webhook" in t or "http" in t or "push" in t:
        return "webhook"
    if "event" in t or "stream" in t or "queue" in t:
        return "event"
    return "poll"


def classify_asset_kind(kind: str) -> str:
    """Classify an asset kind (table/dataset/model/report)."""
    k = kind.strip().lower()
    if "model" in k or "ml" in k or "prediction" in k:
        return "model"
    if "report" in k or "dashboard" in k or "metric" in k:
        return "report"
    if "dataset" in k or "dataframe" in k or "table" in k:
        return "dataset"
    return "table"


_ANTI_DEFS: Dict[str, Dict[str, Tuple[str, ...]]] = {
    "asset_without_owner": {
        "affirm": ("asset without an owner", "asset without dependencies", "unowned asset", "asset with no dependencies"),
        "guard": ("asset has an owner", "dependencies declared", "owner assigned", "asset owned"),
    },
    "op_without_io": {
        "affirm": ("op without inputs", "op without outputs", "op with no io", "op undefined io"),
        "guard": ("op has inputs", "op has outputs", "io defined", "op input/output set"),
    },
    "schedule_without_partition": {
        "affirm": ("schedule without a partition", "schedule no partition scope", "schedule is unpartitioned", "schedule without scope"),
        "guard": ("schedule bound to a partition", "partition scope set", "schedule partitioned", "scope defined"),
    },
    "sensor_without_cursor": {
        "affirm": ("sensor without a cursor", "sensor is without a cursor", "sensor no cursor", "sensor reprocesses events"),
        "guard": ("sensor has a cursor", "cursor persisted", "cursor tracked", "sensor cursor set"),
    },
    "orphan_asset": {
        "affirm": ("asset declared but never produced", "orphan asset", "asset never consumed", "asset unused"),
        "guard": ("asset produced", "asset consumed", "asset referenced", "asset in lineage"),
    },
    "unpartitioned_backfill": {
        "affirm": ("backfill over the whole asset", "backfill runs over the whole asset", "unpartitioned backfill", "full backfill without partition"),
        "guard": ("backfill partitioned", "backfill scoped", "partitioned backfill", "backfill incremental"),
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


def dagster_assets_decision(ok: bool) -> dict:
    """Decide the assets decision.

    Grounded in the Dagster idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"assets": bool, "reason": str}``.
    """
    if ok:
        return {"assets": True, "reason": "Declare assets with explicit dependencies so the lineage is explicit and testable"}
    return {"assets": False, "reason": "the assets idiom is not satisfied"}


def dagster_ops_decision(ok: bool) -> dict:
    """Decide the ops decision.

    Grounded in the Dagster idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"ops": bool, "reason": str}``.
    """
    if ok:
        return {"ops": True, "reason": "Keep ops pure and composable; pass data explicitly between them"}
    return {"ops": False, "reason": "the ops idiom is not satisfied"}


def dagster_schedules_decision(ok: bool) -> dict:
    """Decide the schedules decision.

    Grounded in the Dagster idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"schedules": bool, "reason": str}``.
    """
    if ok:
        return {"schedules": True, "reason": "Use schedules for time-driven materialization and bind them to a partition"}
    return {"schedules": False, "reason": "the schedules idiom is not satisfied"}


def dagster_sensors_decision(ok: bool) -> dict:
    """Decide the sensors decision.

    Grounded in the Dagster idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"sensors": bool, "reason": str}``.
    """
    if ok:
        return {"sensors": True, "reason": "Use sensors for event-driven materialization with a persistent cursor"}
    return {"sensors": False, "reason": "the sensors idiom is not satisfied"}


def dagster_partitions_decision(ok: bool) -> dict:
    """Decide the partitions decision.

    Grounded in the Dagster idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"partitions": bool, "reason": str}``.
    """
    if ok:
        return {"partitions": True, "reason": "Partition assets by a natural key so backfills are scoped and incremental"}
    return {"partitions": False, "reason": "the partitions idiom is not satisfied"}


def dagster_graphs_decision(ok: bool) -> dict:
    """Decide the graphs decision.

    Grounded in the Dagster idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"graphs": bool, "reason": str}``.
    """
    if ok:
        return {"graphs": True, "reason": "Compose ops into graphs to model the execution structure, not the data flow"}
    return {"graphs": False, "reason": "the graphs idiom is not satisfied"}


def dagster_jobs_decision(ok: bool) -> dict:
    """Decide the jobs decision.

    Grounded in the Dagster idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"jobs": bool, "reason": str}``.
    """
    if ok:
        return {"jobs": True, "reason": "Select the job that matches the execution need: graph for structure, asset for lineage"}
    return {"jobs": False, "reason": "the jobs idiom is not satisfied"}


def dagster_anti_asset_without_owner_decision(clean: bool) -> dict:
    """Decide the dagster anti-asset_without_owner decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: an asset is declared without a clear owner or dependency"}
    return {"clean": False, "reason": "anti-pattern present: an asset is declared without a clear owner or dependency"}


def dagster_anti_op_without_io_decision(clean: bool) -> dict:
    """Decide the dagster anti-op_without_io decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: an op has no defined inputs or outputs"}
    return {"clean": False, "reason": "anti-pattern present: an op has no defined inputs or outputs"}


def dagster_anti_schedule_without_partition_decision(clean: bool) -> dict:
    """Decide the dagster anti-schedule_without_partition decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: a schedule materializes without a partition scope"}
    return {"clean": False, "reason": "anti-pattern present: a schedule materializes without a partition scope"}


def dagster_anti_sensor_without_cursor_decision(clean: bool) -> dict:
    """Decide the dagster anti-sensor_without_cursor decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: a sensor has no persistent cursor and reprocesses events"}
    return {"clean": False, "reason": "anti-pattern present: a sensor has no persistent cursor and reprocesses events"}


def dagster_anti_orphan_asset_decision(clean: bool) -> dict:
    """Decide the dagster anti-orphan_asset decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: an asset is declared but never produced or consumed"}
    return {"clean": False, "reason": "anti-pattern present: an asset is declared but never produced or consumed"}


def dagster_anti_unpartitioned_backfill_decision(clean: bool) -> dict:
    """Decide the dagster anti-unpartitioned_backfill decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: a backfill runs over the whole asset instead of partitions"}
    return {"clean": False, "reason": "anti-pattern present: a backfill runs over the whole asset instead of partitions"}


@dataclass(frozen=True)
class DagsterReview:
    """A deterministic Dagster pipeline review."""

    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def format_review(review: DagsterReview) -> str:
    """Render the Dagster pipeline review report."""
    lines = ["# Dagster Pattern Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    if review.anti_patterns:
        lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}")
    else:
        lines.append("- anti-patterns: none")
    return "\n".join(lines) + "\n"


@dataclass(frozen=True)
class DagsterPlan:
    """A deterministic Dagster pipeline plan."""

    concern: str
    area: str
    schedule_kind: str
    partition_strategy: str
    sensor_trigger: str
    asset_kind: str
    idiom: str
    anti_pattern: Optional[str]


def plan_pipeline(
    concern: str,
    cadence: str = "",
    key: str = "",
    trigger: str = "",
    kind: str = "",
) -> DagsterPlan:
    """Compose a deterministic Dagster pipeline plan from the inputs."""
    area = classify_pattern_area(concern)
    cadence_text = cadence or concern
    key_text = key or concern
    trigger_text = trigger or concern
    kind_text = kind or concern
    hits = detect_anti_pattern(concern + " " + cadence + " " + trigger)
    return DagsterPlan(
        concern=concern,
        area=area,
        schedule_kind=select_schedule_kind(cadence_text),
        partition_strategy=select_partition_strategy(key_text),
        sensor_trigger=select_sensor_trigger(trigger_text),
        asset_kind=classify_asset_kind(kind_text),
        idiom=select_idiom(area),
        anti_pattern=hits[0] if hits else None,
    )


def format_plan(plan: DagsterPlan) -> str:
    """Render the Dagster pipeline plan."""
    lines = ["# Dagster Pipeline Plan", ""]
    lines.append(f"- concern: {plan.concern}")
    lines.append(f"- area: {plan.area}")
    lines.append(f"- schedule: {plan.schedule_kind}")
    lines.append(f"- partition strategy: {plan.partition_strategy}")
    lines.append(f"- sensor trigger: {plan.sensor_trigger}")
    lines.append(f"- asset kind: {plan.asset_kind}")
    lines.append(f"- idiom: {plan.idiom}")
    if plan.anti_pattern:
        lines.append(f"- WARNING anti-pattern: {plan.anti_pattern}")
    return "\n".join(lines) + "\n"
