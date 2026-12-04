"""Prefect workflow orchestration patterns core (S814).

Deterministic, stdlib-only model of Prefect's workflow orchestration
framework for building data pipelines. Prefect composes **flows**
(orchestration entrypoints), **tasks** (units of work inside a flow),
**assets** (typed data products), **deployments** (versioned, scheduled
flow runs), **automations** (event-triggered reactions), plus **caching**,
**retries**, **concurrency limits**, **schedules**, and **events**.

The adoptable deterministic core is the **classification, idiom selection,
anti-pattern detection, and review machinery**:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> the Prefect area
  a concern or component belongs to;
* ``IDIOMS`` / ``select_idiom(area)`` -> the recommended technique for an
  area;
* ``ANTI_PATTERNS`` / ``_ANTI_DEFS`` / ``detect_anti_pattern(text)`` ->
  detect documented Prefect anti-patterns;
* ``PrefectReview`` / ``format_review(review)`` -> render a deterministic
  review.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

__all__ = [
    "AREA_FLOWS",
    "AREA_TASKS",
    "AREA_ASSETS",
    "AREA_DEPLOYMENTS",
    "AREA_AUTOMATIONS",
    "AREA_CACHING",
    "AREA_CONCURRENCY",
    "PATTERN_AREAS",
    "IDIOMS",
    "ANTI_PATTERNS",
    "classify_pattern_area",
    "select_idiom",
    "select_schedule_kind",
    "select_retry_policy",
    "select_cache_policy",
    "select_concurrency_limit",
    "detect_anti_pattern",
    "prefect_flows_decision",
    "prefect_tasks_decision",
    "prefect_assets_decision",
    "prefect_deployments_decision",
    "prefect_automations_decision",
    "prefect_caching_decision",
    "prefect_concurrency_decision",
    "prefect_anti_task_without_result_decision",
    "prefect_anti_flow_without_deployment_decision",
    "prefect_anti_cache_stampede_decision",
    "prefect_anti_unbounded_concurrency_decision",
    "prefect_anti_orphan_asset_decision",
    "PrefectReview",
    "format_review",
    "PrefectPlan",
    "plan_pipeline",
    "format_plan",
]

AREA_FLOWS = "flows"
AREA_TASKS = "tasks"
AREA_ASSETS = "assets"
AREA_DEPLOYMENTS = "deployments"
AREA_AUTOMATIONS = "automations"
AREA_CACHING = "caching"
AREA_CONCURRENCY = "concurrency"

PATTERN_AREAS: Dict[str, str] = {
    AREA_FLOWS: "Define a flow as the orchestration entrypoint that coordinates tasks",
    AREA_TASKS: "Define a task as a unit of work with a clear result and retry policy",
    AREA_ASSETS: "Mark typed data products as assets so downstream work is lineage-tracked",
    AREA_DEPLOYMENTS: "Deploy a flow as a versioned, scheduled, parameterized run target",
    AREA_AUTOMATIONS: "Define event-triggered automations that react to flow/task events",
    AREA_CACHING: "Cache task results to avoid redundant compute",
    AREA_CONCURRENCY: "Bound parallel task execution with concurrency limits",
}

IDIOMS: Dict[str, str] = {
    AREA_FLOWS: "Keep flows thin: orchestration only, delegate work to tasks",
    AREA_TASKS: "Make tasks idempotent with an explicit result and a bounded retry policy",
    AREA_ASSETS: "Mark inputs and outputs as assets so the lineage is explicit and checkable",
    AREA_DEPLOYMENTS: "Version deployments and parameterize them per environment",
    AREA_AUTOMATIONS: "Trigger automations on explicit events, not on ad-hoc polling",
    AREA_CACHING: "Cache by a stable key and respect the cache policy to avoid stale results",
    AREA_CONCURRENCY: "Set a concurrency limit matching the downstream capacity, not the max",
}

_CLASSIFY_SIGNALS = {
    AREA_FLOWS: ("flow", "orchestrat", "entrypoint", "pipeline", "coordinate"),
    AREA_TASKS: ("task", "unit of work", "retry", "result", "idempotent"),
    AREA_ASSETS: ("asset", "data product", "lineage", "downstream", "mark"),
    AREA_DEPLOYMENTS: ("deployment", "schedule", "parameterize", "version", "run target"),
    AREA_AUTOMATIONS: ("automation", "event-triggered", "react", "trigger", "event"),
    AREA_CACHING: ("cache", "caching", "cache key", "stale", "cache policy"),
    AREA_CONCURRENCY: ("concurrency", "parallel", "limit", "bound", "capacity"),
}

# Anti-pattern -> problem.
ANTI_PATTERNS: Dict[str, str] = {
    "task_without_result": "a task produces no explicit result to track or cache",
    "flow_without_deployment": "a flow is never deployed, so it never runs in production",
    "cache_stampede": "a cache miss storm recomputes the same result repeatedly",
    "unbounded_concurrency": "parallel task execution exceeds downstream capacity",
    "orphan_asset": "an asset is declared but never produced or consumed",
}


def classify_pattern_area(concern: str) -> str:
    """Classify a Prefect concern into a Prefect pattern area."""
    c = concern.strip().lower()
    for area in (AREA_FLOWS, AREA_TASKS, AREA_ASSETS, AREA_DEPLOYMENTS,
                 AREA_AUTOMATIONS, AREA_CACHING, AREA_CONCURRENCY):
        if any(sig in c for sig in _CLASSIFY_SIGNALS[area]):
            return area
    return AREA_FLOWS


def select_idiom(area: str) -> str:
    """Return the recommended technique for a Prefect area."""
    return IDIOMS.get(area, IDIOMS[AREA_FLOWS])


def select_schedule_kind(cadence: str) -> str:
    """Select a schedule kind (interval/cron/manual)."""
    c = cadence.strip().lower()
    if "cron" in c or "daily" in c or "hourly" in c or "weekly" in c:
        return "cron"
    if "manual" in c or "on-demand" in c or "trigger" in c:
        return "manual"
    return "interval"


def select_retry_policy(policy: str) -> str:
    """Select a retry policy (exponential/fixed/none)."""
    p = policy.strip().lower()
    if "exponential" in p or "backoff" in p:
        return "exponential"
    if "fixed" in p or "constant" in p:
        return "fixed"
    return "none"


def select_cache_policy(policy: str) -> str:
    """Select a cache policy (persistent/in-memory/none)."""
    p = policy.strip().lower()
    if "persistent" in p or "disk" in p or "durable" in p:
        return "persistent"
    if "memory" in p or "in-memory" in p or "process" in p:
        return "in_memory"
    return "none"


def select_concurrency_limit(capacity: str) -> str:
    """Select a concurrency limit strategy (fixed/dynamic/unbounded)."""
    c = capacity.strip().lower()
    if "dynamic" in c or "scale" in c or "auto" in c:
        return "dynamic"
    if "unbounded" in c or "max" in c or "unlimited" in c:
        return "unbounded"
    return "fixed"


_ANTI_DEFS: Dict[str, Dict[str, Tuple[str, ...]]] = {
    "task_without_result": {
        "affirm": ("task without a result", "task produces no result", "no explicit result", "result not tracked"),
        "guard": ("task has a result", "result tracked", "result returned", "result declared"),
    },
    "flow_without_deployment": {
        "affirm": ("flow without a deployment", "flow never deployed", "no deployment for the flow", "flow not deployed"),
        "guard": ("flow deployed", "deployment exists", "flow deployed to production", "deployment configured"),
    },
    "cache_stampede": {
        "affirm": ("cache miss storm", "cache stampede", "recomputes repeatedly", "cache miss storm recomputes"),
        "guard": ("cache lock", "single flight", "cache guarded", "cache warmed"),
    },
    "unbounded_concurrency": {
        "affirm": ("unbounded concurrency", "parallel exceeds capacity", "no concurrency limit", "concurrency unbounded"),
        "guard": ("concurrency bounded", "limit set", "capacity respected", "concurrency limited"),
    },
    "orphan_asset": {
        "affirm": ("asset declared but never produced", "orphan asset", "asset never consumed", "asset unused"),
        "guard": ("asset produced", "asset consumed", "asset referenced", "asset in lineage"),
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


def prefect_flows_decision(ok: bool) -> dict:
    """Decide the flows decision.

    Grounded in the Prefect idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"flows": bool, "reason": str}``.
    """
    if ok:
        return {"flows": True, "reason": "Keep flows thin: orchestration only, delegate work to tasks"}
    return {"flows": False, "reason": "the flows idiom is not satisfied"}


def prefect_tasks_decision(ok: bool) -> dict:
    """Decide the tasks decision.

    Grounded in the Prefect idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"tasks": bool, "reason": str}``.
    """
    if ok:
        return {"tasks": True, "reason": "Make tasks idempotent with an explicit result and a bounded retry policy"}
    return {"tasks": False, "reason": "the tasks idiom is not satisfied"}


def prefect_assets_decision(ok: bool) -> dict:
    """Decide the assets decision.

    Grounded in the Prefect idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"assets": bool, "reason": str}``.
    """
    if ok:
        return {"assets": True, "reason": "Mark inputs and outputs as assets so the lineage is explicit and checkable"}
    return {"assets": False, "reason": "the assets idiom is not satisfied"}


def prefect_deployments_decision(ok: bool) -> dict:
    """Decide the deployments decision.

    Grounded in the Prefect idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"deployments": bool, "reason": str}``.
    """
    if ok:
        return {"deployments": True, "reason": "Version deployments and parameterize them per environment"}
    return {"deployments": False, "reason": "the deployments idiom is not satisfied"}


def prefect_automations_decision(ok: bool) -> dict:
    """Decide the automations decision.

    Grounded in the Prefect idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"automations": bool, "reason": str}``.
    """
    if ok:
        return {"automations": True, "reason": "Trigger automations on explicit events, not on ad-hoc polling"}
    return {"automations": False, "reason": "the automations idiom is not satisfied"}


def prefect_caching_decision(ok: bool) -> dict:
    """Decide the caching decision.

    Grounded in the Prefect idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"caching": bool, "reason": str}``.
    """
    if ok:
        return {"caching": True, "reason": "Cache by a stable key and respect the cache policy to avoid stale results"}
    return {"caching": False, "reason": "the caching idiom is not satisfied"}


def prefect_concurrency_decision(ok: bool) -> dict:
    """Decide the concurrency decision.

    Grounded in the Prefect idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"concurrency": bool, "reason": str}``.
    """
    if ok:
        return {"concurrency": True, "reason": "Set a concurrency limit matching the downstream capacity, not the max"}
    return {"concurrency": False, "reason": "the concurrency idiom is not satisfied"}


def prefect_anti_task_without_result_decision(clean: bool) -> dict:
    """Decide the prefect anti-task_without_result decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: a task produces no explicit result to track or cache"}
    return {"clean": False, "reason": "anti-pattern present: a task produces no explicit result to track or cache"}


def prefect_anti_flow_without_deployment_decision(clean: bool) -> dict:
    """Decide the prefect anti-flow_without_deployment decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: a flow is never deployed, so it never runs in production"}
    return {"clean": False, "reason": "anti-pattern present: a flow is never deployed, so it never runs in production"}


def prefect_anti_cache_stampede_decision(clean: bool) -> dict:
    """Decide the prefect anti-cache_stampede decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: a cache miss storm recomputes the same result repeatedly"}
    return {"clean": False, "reason": "anti-pattern present: a cache miss storm recomputes the same result repeatedly"}


def prefect_anti_unbounded_concurrency_decision(clean: bool) -> dict:
    """Decide the prefect anti-unbounded_concurrency decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: parallel task execution exceeds downstream capacity"}
    return {"clean": False, "reason": "anti-pattern present: parallel task execution exceeds downstream capacity"}


def prefect_anti_orphan_asset_decision(clean: bool) -> dict:
    """Decide the prefect anti-orphan_asset decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: an asset is declared but never produced or consumed"}
    return {"clean": False, "reason": "anti-pattern present: an asset is declared but never produced or consumed"}


@dataclass(frozen=True)
class PrefectReview:
    """A deterministic Prefect pipeline review."""

    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def format_review(review: PrefectReview) -> str:
    """Render the Prefect pipeline review report."""
    lines = ["# Prefect Pattern Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    if review.anti_patterns:
        lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}")
    else:
        lines.append("- anti-patterns: none")
    return "\n".join(lines) + "\n"


@dataclass(frozen=True)
class PrefectPlan:
    """A deterministic Prefect pipeline plan."""

    concern: str
    area: str
    schedule_kind: str
    retry_policy: str
    cache_policy: str
    concurrency_limit: str
    idiom: str
    anti_pattern: Optional[str]


def plan_pipeline(
    concern: str,
    cadence: str = "",
    policy: str = "",
    cache: str = "",
    capacity: str = "",
) -> PrefectPlan:
    """Compose a deterministic Prefect pipeline plan from the inputs."""
    area = classify_pattern_area(concern)
    cadence_text = cadence or concern
    policy_text = policy or concern
    cache_text = cache or concern
    capacity_text = capacity or concern
    hits = detect_anti_pattern(concern + " " + cadence + " " + policy)
    return PrefectPlan(
        concern=concern,
        area=area,
        schedule_kind=select_schedule_kind(cadence_text),
        retry_policy=select_retry_policy(policy_text),
        cache_policy=select_cache_policy(cache_text),
        concurrency_limit=select_concurrency_limit(capacity_text),
        idiom=select_idiom(area),
        anti_pattern=hits[0] if hits else None,
    )


def format_plan(plan: PrefectPlan) -> str:
    """Render the Prefect pipeline plan."""
    lines = ["# Prefect Pipeline Plan", ""]
    lines.append(f"- concern: {plan.concern}")
    lines.append(f"- area: {plan.area}")
    lines.append(f"- schedule: {plan.schedule_kind}")
    lines.append(f"- retry policy: {plan.retry_policy}")
    lines.append(f"- cache policy: {plan.cache_policy}")
    lines.append(f"- concurrency limit: {plan.concurrency_limit}")
    lines.append(f"- idiom: {plan.idiom}")
    if plan.anti_pattern:
        lines.append(f"- WARNING anti-pattern: {plan.anti_pattern}")
    return "\n".join(lines) + "\n"
