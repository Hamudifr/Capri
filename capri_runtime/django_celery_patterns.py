"""Django Celery patterns core (S585).

Deterministic, stdlib-only model of ECC's `django-celery` skill:
Django + Celery async task patterns — configuration, task design, beat
scheduling, retries, canvas workflows, monitoring, and testing. The
adoptable deterministic core is the **classification, idiom selection,
anti-pattern detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> celery area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (ORM object passed, sync call in view, non-idempotent
  task, missing on-commit, overlapping schedule, no time limit);
* ``DjangoCeleryReview`` / ``review_django_celery_code(code)``
  -> a deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_SETUP", "AREA_TASK_DESIGN", "AREA_RETRY", "AREA_SCHEDULING",
    "AREA_CANVAS", "AREA_MONITORING",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "DjangoCeleryReview", "review_django_celery_code", "format_review",
"django_celery_patterns_project_setup_decision", "django_celery_patterns_task_design_decision", "django_celery_patterns_retry_behavior_decision", "django_celery_patterns_beat_scheduling_decision", "django_celery_patterns_canvas_workflows_decision", "django_celery_patterns_monitoring_decision", "django_celery_patterns_anti_orm_object_passed_decision", "django_celery_patterns_anti_sync_call_in_view_decision", "django_celery_patterns_anti_non_idempotent_task_decision", "django_celery_patterns_anti_missing_on_commit_decision", "django_celery_patterns_anti_overlap_schedule_decision", "django_celery_patterns_anti_no_time_limit_decision", ]

AREA_SETUP = "project_setup"
AREA_TASK_DESIGN = "task_design"
AREA_RETRY = "retry_behavior"
AREA_SCHEDULING = "beat_scheduling"
AREA_CANVAS = "canvas_workflows"
AREA_MONITORING = "monitoring"

PATTERN_AREAS: Dict[str, str] = {
    AREA_SETUP: "Project setup: Celery app, Django settings, broker, serialization, and worker configuration",
    AREA_TASK_DESIGN: "Task design: idempotent tasks, PK arguments, and graceful handling of missing rows",
    AREA_RETRY: "Retry behavior: backoff, jitter, specific exception types, and idempotent retries",
    AREA_SCHEDULING: "Beat scheduling: code-defined and database-defined schedules, and single-scheduler discipline",
    AREA_CANVAS: "Canvas workflows: chain, group, and chord composition",
    AREA_MONITORING: "Monitoring: worker inspection, queue depths, Flower, and failure signals",
}

IDIOMS: Dict[str, str] = {
    AREA_SETUP: "Configure the app, broker, serialization, and time limits before writing tasks",
    AREA_TASK_DESIGN: "Pass PKs instead of model instances and design tasks to be safely re-runnable",
    AREA_RETRY: "Retry only specific transient exceptions with backoff and jitter",
    AREA_SCHEDULING: "Run exactly one scheduler and add a lease when overlap must be prevented",
    AREA_CANVAS: "Compose chains, groups, and chords from idempotent task signatures",
    AREA_MONITORING: "Inspect workers and queues and capture task_failure signals",
}


def _orm_object_passed(code: str) -> bool:
    return bool(re.search(r"(?i)(delay|task|model|instance)", code)) and bool(
        re.search(r"(?i)(pass.*model.*instance|delay.*user.*object|task.*arg.*orm.*object)", code)
    ) and not bool(re.search(r"(?i)(pass.*pk|model.*instance.*replaced.*with.*pk)", code))


def _sync_call_in_view(code: str) -> bool:
    return bool(re.search(r"(?i)(view|request|apply|sync)", code)) and bool(
        re.search(r"(?i)(sync.*task.*call.*in.*view|apply.*in.*production.*view|blocking.*request.*thread)", code)
    ) and not bool(re.search(r"(?i)(delay.*used|apply_async.*used)", code))


def _non_idempotent_task(code: str) -> bool:
    return bool(re.search(r"(?i)(task|retry|idempot)", code)) and bool(
        re.search(r"(?i)(non.?idempotent.*task.*without.*guard|task.*not.*idempotent|charge.*twice.*on.*retry)", code)
    ) and not bool(re.search(r"(?i)(guard.*added|idempotency.*key.*used)", code))


def _missing_on_commit(code: str) -> bool:
    return bool(re.search(r"(?i)(transaction|commit|on_commit|publish)", code)) and bool(
        re.search(r"(?i)(task.*published.*without.*on_commit|publish.*inside.*transaction.*without.*on_commit|on_commit.*skipped)", code)
    ) and not bool(re.search(r"(?i)(delay_on_commit|apply_async_on_commit|transaction.on_commit.*used)", code))


def _overlap_schedule(code: str) -> bool:
    return bool(re.search(r"(?i)(beat|periodic|schedule|overlap)", code)) and bool(
        re.search(r"(?i)(schedule.*overlap.*without.*lock|periodic.*overlap.*unchecked|schedule.*no.*lease|schedule.*overlap.*without.*lease|periodic.*overlap.*without.*lease)", code)
    ) and not bool(re.search(r"(?i)(lease.*claimed|overlap.*prevented.*with.*lease)", code))


def _no_time_limit(code: str) -> bool:
    return bool(re.search(r"(?i)(task|time.?limit|timeout)", code)) and bool(
        re.search(r"(?i)(no.*time.?limit|soft.*time.*limit.*missing|hard.*limit.*not.*set)", code)
    ) and not bool(re.search(r"(?i)(soft_time_limit.*set|time_limit.*configured)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "orm_object_passed": "Passing Django model instances as task arguments instead of primary keys",
    "sync_call_in_view": "Calling tasks synchronously from production views, blocking the request thread",
    "non_idempotent_task": "Designing tasks that can duplicate side effects when retried without guards",
    "missing_on_commit": "Publishing tasks inside a transaction without publishing after commit",
    "overlap_schedule": "Running periodic tasks that may overlap without a lease or lock",
    "no_time_limit": "Running tasks without soft or hard time limits",
}

_ANTI_CHECKS = {
    "orm_object_passed": _orm_object_passed,
    "sync_call_in_view": _sync_call_in_view,
    "non_idempotent_task": _non_idempotent_task,
    "missing_on_commit": _missing_on_commit,
    "overlap_schedule": _overlap_schedule,
    "no_time_limit": _no_time_limit,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_SETUP: ("setup", "config", "celery.py", "broker", "settings", "install"),
        AREA_TASK_DESIGN: ("task design", "idempotent", "pk", "shared_task", "argument"),
        AREA_RETRY: ("retry", "backoff", "jitter", "max_retries", "autoretry"),
        AREA_SCHEDULING: ("beat", "schedule", "periodic", "crontab", "scheduler"),
        AREA_CANVAS: ("canvas", "chain", "group", "chord"),
        AREA_MONITORING: ("monitor", "flower", "inspect", "queue", "signal", "sentry"),
    }
    for area in (AREA_SETUP, AREA_TASK_DESIGN, AREA_RETRY,
                 AREA_SCHEDULING, AREA_CANVAS, AREA_MONITORING):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_SETUP


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_SETUP])


def detect_anti_pattern(code: str) -> Tuple[str, ...]:
    return tuple(
        name for name, check in _ANTI_CHECKS.items() if check(code)
    )


def django_celery_patterns_project_setup_decision(ok: bool) -> dict:
    """Decide the project_setup decision.

    Grounded in the django_celery_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"project_setup": bool, "reason": str}``.
    """
    if ok:
        return {"project_setup": True, "reason": "Configure the app, broker, serialization, and time limits before writing tasks"}
    return {"project_setup": False, "reason": "the project_setup idiom is not satisfied"}
def django_celery_patterns_task_design_decision(ok: bool) -> dict:
    """Decide the task_design decision.

    Grounded in the django_celery_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"task_design": bool, "reason": str}``.
    """
    if ok:
        return {"task_design": True, "reason": "Pass PKs instead of model instances and design tasks to be safely re-runnable"}
    return {"task_design": False, "reason": "the task_design idiom is not satisfied"}
def django_celery_patterns_retry_behavior_decision(ok: bool) -> dict:
    """Decide the retry_behavior decision.

    Grounded in the django_celery_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"retry_behavior": bool, "reason": str}``.
    """
    if ok:
        return {"retry_behavior": True, "reason": "Retry only specific transient exceptions with backoff and jitter"}
    return {"retry_behavior": False, "reason": "the retry_behavior idiom is not satisfied"}
def django_celery_patterns_beat_scheduling_decision(ok: bool) -> dict:
    """Decide the beat_scheduling decision.

    Grounded in the django_celery_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"beat_scheduling": bool, "reason": str}``.
    """
    if ok:
        return {"beat_scheduling": True, "reason": "Run exactly one scheduler and add a lease when overlap must be prevented"}
    return {"beat_scheduling": False, "reason": "the beat_scheduling idiom is not satisfied"}
def django_celery_patterns_canvas_workflows_decision(ok: bool) -> dict:
    """Decide the canvas_workflows decision.

    Grounded in the django_celery_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"canvas_workflows": bool, "reason": str}``.
    """
    if ok:
        return {"canvas_workflows": True, "reason": "Compose chains, groups, and chords from idempotent task signatures"}
    return {"canvas_workflows": False, "reason": "the canvas_workflows idiom is not satisfied"}
def django_celery_patterns_monitoring_decision(ok: bool) -> dict:
    """Decide the monitoring decision.

    Grounded in the django_celery_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"monitoring": bool, "reason": str}``.
    """
    if ok:
        return {"monitoring": True, "reason": "Inspect workers and queues and capture task_failure signals"}
    return {"monitoring": False, "reason": "the monitoring idiom is not satisfied"}
def django_celery_patterns_anti_orm_object_passed_decision(clean: bool) -> dict:
    """Decide the django_celery_patterns anti-orm_object_passed decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Passing Django model instances as task arguments instead of primary keys"}
    return {"clean": False, "reason": "anti-pattern present: Passing Django model instances as task arguments instead of primary keys"}
def django_celery_patterns_anti_sync_call_in_view_decision(clean: bool) -> dict:
    """Decide the django_celery_patterns anti-sync_call_in_view decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Calling tasks synchronously from production views, blocking the request thread"}
    return {"clean": False, "reason": "anti-pattern present: Calling tasks synchronously from production views, blocking the request thread"}
def django_celery_patterns_anti_non_idempotent_task_decision(clean: bool) -> dict:
    """Decide the django_celery_patterns anti-non_idempotent_task decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Designing tasks that can duplicate side effects when retried without guards"}
    return {"clean": False, "reason": "anti-pattern present: Designing tasks that can duplicate side effects when retried without guards"}
def django_celery_patterns_anti_missing_on_commit_decision(clean: bool) -> dict:
    """Decide the django_celery_patterns anti-missing_on_commit decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Publishing tasks inside a transaction without publishing after commit"}
    return {"clean": False, "reason": "anti-pattern present: Publishing tasks inside a transaction without publishing after commit"}
def django_celery_patterns_anti_overlap_schedule_decision(clean: bool) -> dict:
    """Decide the django_celery_patterns anti-overlap_schedule decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Running periodic tasks that may overlap without a lease or lock"}
    return {"clean": False, "reason": "anti-pattern present: Running periodic tasks that may overlap without a lease or lock"}
def django_celery_patterns_anti_no_time_limit_decision(clean: bool) -> dict:
    """Decide the django_celery_patterns anti-no_time_limit decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Running tasks without soft or hard time limits"}
    return {"clean": False, "reason": "anti-pattern present: Running tasks without soft or hard time limits"}


@dataclass(frozen=True)
class DjangoCeleryReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_django_celery_code(code: str) -> DjangoCeleryReview:
    area = classify_pattern_area(code)
    return DjangoCeleryReview(
        area=area,
        anti_patterns=detect_anti_pattern(code),
        idiom=select_idiom(area),
    )


def format_review(review: DjangoCeleryReview) -> str:
    lines = [
        "# Django Celery Review",
        "",
        f"- area: {review.area}",
        f"- idiom: {review.idiom}",
        f"- anti-patterns: {', '.join(review.anti_patterns) if review.anti_patterns else 'none'}",
    ]
    return "\n".join(lines)
