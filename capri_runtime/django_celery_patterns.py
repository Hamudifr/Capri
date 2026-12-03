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
]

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
