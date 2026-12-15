"""Celery task-queue patterns core (S816).

Deterministic, stdlib-only model of the Celery distributed task queue.
Celery coordinates work between clients and worker processes through a
**message broker**: a client publishes a **task** (a unit of work), brokers
deliver it to **workers** that run it, **routing** assigns tasks to queues,
**Celery Beat** schedules periodic tasks, a **result backend** stores
return values, **retries** handle transient failures, and the **canvas**
composes tasks into chains, groups, and chords.

The adoptable deterministic core is the **classification, idiom selection,
anti-pattern detection, and review machinery**:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> the Celery area a
  concern or component belongs to;
* ``IDIOMS`` / ``select_idiom(area)`` -> the recommended technique for an
  area;
* ``ANTI_PATTERNS`` / ``_ANTI_DEFS`` / ``detect_anti_pattern(text)`` ->
  detect documented Celery anti-patterns;
* ``CeleryReview`` / ``format_review(review)`` -> render a deterministic
  review.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

__all__ = [
    "AREA_TASKS",
    "AREA_ROUTING",
    "AREA_WORKERS",
    "AREA_BEAT",
    "AREA_RESULTS",
    "AREA_RETRIES",
    "AREA_CANVAS",
    "PATTERN_AREAS",
    "IDIOMS",
    "ANTI_PATTERNS",
    "classify_pattern_area",
    "select_idiom",
    "select_task_kind",
    "select_queue_strategy",
    "select_concurrency_model",
    "select_schedule_kind",
    "select_result_backend",
    "select_retry_strategy",
    "select_composition_kind",
    "detect_anti_pattern",
    "celery_tasks_decision",
    "celery_routing_decision",
    "celery_workers_decision",
    "celery_beat_decision",
    "celery_results_decision",
    "celery_retries_decision",
    "celery_canvas_decision",
    "celery_anti_task_without_idempotency_decision",
    "celery_anti_unbounded_retry_decision",
    "celery_anti_sync_in_worker_decision",
    "celery_anti_missing_result_backend_decision",
    "celery_anti_unrouted_task_decision",
    "celery_anti_large_payload_decision",
    "CeleryReview",
    "format_review",
    "CeleryPlan",
    "plan_queue",
    "format_plan",
]

AREA_TASKS = "tasks"
AREA_ROUTING = "routing"
AREA_WORKERS = "workers"
AREA_BEAT = "beat"
AREA_RESULTS = "results"
AREA_RETRIES = "retries"
AREA_CANVAS = "canvas"

PATTERN_AREAS: Dict[str, str] = {
    AREA_TASKS: "Define tasks as idempotent, serializable units of work",
    AREA_ROUTING: "Route tasks to queues and exchanges so workers consume the right work",
    AREA_WORKERS: "Run workers with a tuned concurrency model and prefetch policy",
    AREA_BEAT: "Schedule periodic tasks with Celery Beat cron entries",
    AREA_RESULTS: "Store task results in a result backend and read them back",
    AREA_RETRIES: "Retry transient failures with a bounded backoff strategy",
    AREA_CANVAS: "Compose tasks into chains, groups, and chords with the canvas",
}

IDIOMS: Dict[str, str] = {
    AREA_TASKS: "Write tasks to be idempotent and safe to run more than once",
    AREA_ROUTING: "Bind tasks to named queues and route by priority",
    AREA_WORKERS: "Size worker concurrency and prefetch to the task profile",
    AREA_BEAT: "Define schedules in one place and keep Beat's schedule in sync",
    AREA_RESULTS: "Enable a result backend for tasks that need a return value",
    AREA_RETRIES: "Retry with exponential backoff and a hard max_retries bound",
    AREA_CANVAS: "Compose with chains/groups/chords instead of manual orchestration",
}

_CLASSIFY_SIGNALS = {
    AREA_TASKS: ("task", "unit of work", "@app.task", "task definition", "decorator"),
    AREA_ROUTING: ("routing", "queue", "exchange", "route task", "task routing"),
    AREA_WORKERS: ("worker", "concurrency", "prefetch", "worker process", "pool"),
    AREA_BEAT: ("beat", "schedule", "periodic", "cron", "scheduled task"),
    AREA_RESULTS: ("result", "backend", "asyncresult", "return value", "result store"),
    AREA_RETRIES: ("retry", "retries", "backoff", "autoretry", "max_retries"),
    AREA_CANVAS: ("canvas", "chain", "group", "chord", "composition"),
}

# Anti-pattern -> problem.
ANTI_PATTERNS: Dict[str, str] = {
    "task_without_idempotency": "a task is not idempotent and reruns cause duplicate work",
    "unbounded_retry": "a task retries without a bound or backoff",
    "sync_in_worker": "a task performs a synchronous blocking call",
    "missing_result_backend": "a task needs a result but no backend is enabled",
    "unrouted_task": "a task is published without explicit routing to a queue",
    "large_payload": "a task message carries a large argument payload",
}


def classify_pattern_area(concern: str) -> str:
    """Classify a Celery concern into a Celery pattern area."""
    c = concern.strip().lower()
    for area in (AREA_TASKS, AREA_ROUTING, AREA_WORKERS, AREA_BEAT, AREA_RESULTS,
                 AREA_RETRIES, AREA_CANVAS):
        if any(sig in c for sig in _CLASSIFY_SIGNALS[area]):
            return area
    return AREA_TASKS


def select_idiom(area: str) -> str:
    """Return the recommended technique for a Celery area."""
    return IDIOMS.get(area, IDIOMS[AREA_TASKS])


def select_task_kind(kind: str) -> str:
    """Select a task kind (compute/io/notification/cleanup)."""
    k = kind.strip().lower()
    if "notif" in k or "mail" in k or "email" in k or "push" in k:
        return "notification"
    if "clean" in k or "purge" in k or "gc" in k:
        return "cleanup"
    if "io" in k or "network" in k or "fetch" in k:
        return "io"
    return "compute"


def select_queue_strategy(strategy: str) -> str:
    """Select a queue strategy (priority/fifo/partitioned)."""
    s = strategy.strip().lower()
    if "priority" in s:
        return "priority"
    if "partition" in s or "shard" in s or "split" in s:
        return "partitioned"
    return "fifo"


def select_concurrency_model(model: str) -> str:
    """Select a concurrency model (prefork/eventlet/gevent/solo)."""
    m = model.strip().lower()
    if "eventlet" in m or "green" in m:
        return "eventlet"
    if "gevent" in m:
        return "gevent"
    if "solo" in m or "single" in m:
        return "solo"
    return "prefork"


def select_schedule_kind(kind: str) -> str:
    """Select a schedule kind (cron/interval/solar)."""
    k = kind.strip().lower()
    if "interval" in k or "every" in k:
        return "interval"
    if "solar" in k or "sun" in k:
        return "solar"
    return "cron"


def select_result_backend(backend: str) -> str:
    """Select a result backend (redis/amqp/database/cache)."""
    b = backend.strip().lower()
    if "redis" in b:
        return "redis"
    if "amqp" in b or "rabbit" in b:
        return "amqp"
    if "database" in b or "db" in b or "sql" in b:
        return "database"
    return "cache"


def select_retry_strategy(strategy: str) -> str:
    """Select a retry strategy (exponential/linear/fixed)."""
    s = strategy.strip().lower()
    if "exponential" in s or "exp" in s:
        return "exponential"
    if "linear" in s:
        return "linear"
    return "fixed"


def select_composition_kind(kind: str) -> str:
    """Select a canvas composition kind (chain/group/chord)."""
    k = kind.strip().lower()
    if "group" in k:
        return "group"
    if "chord" in k:
        return "chord"
    return "chain"


_ANTI_DEFS: Dict[str, Dict[str, Tuple[str, ...]]] = {
    "task_without_idempotency": {
        "affirm": ("task not idempotent", "task without idempotency", "task reruns duplicate", "task reruns cause duplicate"),
        "guard": ("task is idempotent", "idempotent task", "task idempotency ensured", "task safe to rerun"),
    },
    "unbounded_retry": {
        "affirm": ("retry without a bound", "retries without a bound", "unbounded retry", "retry without backoff"),
        "guard": ("retry bounded", "max_retries set", "retry with backoff", "retry capped"),
    },
    "sync_in_worker": {
        "affirm": ("synchronous call in a task", "blocking call in a task", "sync call in worker", "task blocks the worker"),
        "guard": ("async call in task", "non-blocking task", "task is async", "task offloads work"),
    },
    "missing_result_backend": {
        "affirm": ("task needs a result without a backend", "result backend missing", "no result backend", "result stored nowhere"),
        "guard": ("result backend enabled", "backend configured", "result backend set", "result backend present"),
    },
    "unrouted_task": {
        "affirm": ("task without routing", "task published unrouted", "unrouted task", "task no queue binding"),
        "guard": ("task routed", "queue bound", "task routed to a queue", "routing configured"),
    },
    "large_payload": {
        "affirm": ("task message carries a large payload", "large payload in task", "task argument payload large", "oversized task payload"),
        "guard": ("payload small", "payload bounded", "payload size limited", "task payload small"),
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


def celery_tasks_decision(ok: bool) -> dict:
    """Decide the tasks decision.

    Grounded in the Celery idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"tasks": bool, "reason": str}``.
    """
    if ok:
        return {"tasks": True, "reason": "Write tasks to be idempotent and safe to run more than once"}
    return {"tasks": False, "reason": "the tasks idiom is not satisfied"}


def celery_routing_decision(ok: bool) -> dict:
    """Decide the routing decision.

    Grounded in the Celery idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"routing": bool, "reason": str}``.
    """
    if ok:
        return {"routing": True, "reason": "Bind tasks to named queues and route by priority"}
    return {"routing": False, "reason": "the routing idiom is not satisfied"}


def celery_workers_decision(ok: bool) -> dict:
    """Decide the workers decision.

    Grounded in the Celery idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"workers": bool, "reason": str}``.
    """
    if ok:
        return {"workers": True, "reason": "Size worker concurrency and prefetch to the task profile"}
    return {"workers": False, "reason": "the workers idiom is not satisfied"}


def celery_beat_decision(ok: bool) -> dict:
    """Decide the beat decision.

    Grounded in the Celery idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"beat": bool, "reason": str}``.
    """
    if ok:
        return {"beat": True, "reason": "Define schedules in one place and keep Beat's schedule in sync"}
    return {"beat": False, "reason": "the beat idiom is not satisfied"}


def celery_results_decision(ok: bool) -> dict:
    """Decide the results decision.

    Grounded in the Celery idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"results": bool, "reason": str}``.
    """
    if ok:
        return {"results": True, "reason": "Enable a result backend for tasks that need a return value"}
    return {"results": False, "reason": "the results idiom is not satisfied"}


def celery_retries_decision(ok: bool) -> dict:
    """Decide the retries decision.

    Grounded in the Celery idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"retries": bool, "reason": str}``.
    """
    if ok:
        return {"retries": True, "reason": "Retry with exponential backoff and a hard max_retries bound"}
    return {"retries": False, "reason": "the retries idiom is not satisfied"}


def celery_canvas_decision(ok: bool) -> dict:
    """Decide the canvas decision.

    Grounded in the Celery idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"canvas": bool, "reason": str}``.
    """
    if ok:
        return {"canvas": True, "reason": "Compose with chains/groups/chords instead of manual orchestration"}
    return {"canvas": False, "reason": "the canvas idiom is not satisfied"}


def celery_anti_task_without_idempotency_decision(clean: bool) -> dict:
    """Decide the celery anti-task_without_idempotency decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: a task is not idempotent and reruns cause duplicate work"}
    return {"clean": False, "reason": "anti-pattern present: a task is not idempotent and reruns cause duplicate work"}


def celery_anti_unbounded_retry_decision(clean: bool) -> dict:
    """Decide the celery anti-unbounded_retry decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: a task retries without a bound or backoff"}
    return {"clean": False, "reason": "anti-pattern present: a task retries without a bound or backoff"}


def celery_anti_sync_in_worker_decision(clean: bool) -> dict:
    """Decide the celery anti-sync_in_worker decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: a task performs a synchronous blocking call"}
    return {"clean": False, "reason": "anti-pattern present: a task performs a synchronous blocking call"}


def celery_anti_missing_result_backend_decision(clean: bool) -> dict:
    """Decide the celery anti-missing_result_backend decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: a task needs a result but no backend is enabled"}
    return {"clean": False, "reason": "anti-pattern present: a task needs a result but no backend is enabled"}


def celery_anti_unrouted_task_decision(clean: bool) -> dict:
    """Decide the celery anti-unrouted_task decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: a task is published without explicit routing to a queue"}
    return {"clean": False, "reason": "anti-pattern present: a task is published without explicit routing to a queue"}


def celery_anti_large_payload_decision(clean: bool) -> dict:
    """Decide the celery anti-large_payload decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: a task message carries a large argument payload"}
    return {"clean": False, "reason": "anti-pattern present: a task message carries a large argument payload"}


@dataclass(frozen=True)
class CeleryReview:
    """A deterministic Celery review."""

    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def format_review(review: CeleryReview) -> str:
    """Render the Celery review report."""
    lines = ["# Celery Pattern Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    if review.anti_patterns:
        lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}")
    else:
        lines.append("- anti-patterns: none")
    return "\n".join(lines) + "\n"


@dataclass(frozen=True)
class CeleryPlan:
    """A deterministic Celery plan."""

    concern: str
    area: str
    task_kind: str
    queue_strategy: str
    concurrency_model: str
    schedule_kind: str
    result_backend: str
    retry_strategy: str
    composition_kind: str
    idiom: str
    anti_pattern: Optional[str]


def plan_queue(
    concern: str,
    kind: str = "",
    queue: str = "",
    worker: str = "",
    schedule: str = "",
    backend: str = "",
    retry: str = "",
    composition: str = "",
) -> CeleryPlan:
    """Compose a deterministic Celery plan from the inputs."""
    area = classify_pattern_area(concern)
    kind_text = kind or concern
    queue_text = queue or concern
    worker_text = worker or concern
    schedule_text = schedule or concern
    backend_text = backend or concern
    retry_text = retry or concern
    composition_text = composition or concern
    hits = detect_anti_pattern(concern + " " + retry + " " + backend)
    return CeleryPlan(
        concern=concern,
        area=area,
        task_kind=select_task_kind(kind_text),
        queue_strategy=select_queue_strategy(queue_text),
        concurrency_model=select_concurrency_model(worker_text),
        schedule_kind=select_schedule_kind(schedule_text),
        result_backend=select_result_backend(backend_text),
        retry_strategy=select_retry_strategy(retry_text),
        composition_kind=select_composition_kind(composition_text),
        idiom=select_idiom(area),
        anti_pattern=hits[0] if hits else None,
    )


def format_plan(plan: CeleryPlan) -> str:
    """Render the Celery plan."""
    lines = ["# Celery Queue Plan", ""]
    lines.append(f"- concern: {plan.concern}")
    lines.append(f"- area: {plan.area}")
    lines.append(f"- task kind: {plan.task_kind}")
    lines.append(f"- queue strategy: {plan.queue_strategy}")
    lines.append(f"- concurrency: {plan.concurrency_model}")
    lines.append(f"- schedule: {plan.schedule_kind}")
    lines.append(f"- result backend: {plan.result_backend}")
    lines.append(f"- retry strategy: {plan.retry_strategy}")
    lines.append(f"- composition: {plan.composition_kind}")
    lines.append(f"- idiom: {plan.idiom}")
    if plan.anti_pattern:
        lines.append(f"- WARNING anti-pattern: {plan.anti_pattern}")
    return "\n".join(lines) + "\n"
