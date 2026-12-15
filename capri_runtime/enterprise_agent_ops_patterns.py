"""Enterprise agent ops patterns core (S589).

Deterministic, stdlib-only model of ECC's `enterprise-agent-ops`
skill: operational controls for long-lived or cloud-hosted agent
systems — runtime lifecycle, observability, least-privilege safety
scopes and kill switches, and rollout/rollback change management with
audit logs and success/cost metrics. The adoptable deterministic core
is the **classification, idiom selection, anti-pattern detection, and
review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> ops area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (mutable artifact, overprivileged credentials, no
  timeout budget, no audit log, no rollback, no failure freeze);
* ``EnterpriseAgentOpsReview`` / ``review_enterprise_agent_ops_code(code)``
  -> a deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_LIFECYCLE", "AREA_OBSERVABILITY", "AREA_SAFETY", "AREA_CHANGE",
    "AREA_METRICS", "AREA_INCIDENT",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "EnterpriseAgentOpsReview", "review_enterprise_agent_ops_code",
    "format_review",
"enterprise_agent_ops_patterns_runtime_lifecycle_decision", "enterprise_agent_ops_patterns_observability_decision", "enterprise_agent_ops_patterns_safety_controls_decision", "enterprise_agent_ops_patterns_change_management_decision", "enterprise_agent_ops_patterns_metrics_decision", "enterprise_agent_ops_patterns_incident_response_decision", "enterprise_agent_ops_patterns_anti_mutable_artifact_decision", "enterprise_agent_ops_patterns_anti_overprivileged_credentials_decision", "enterprise_agent_ops_patterns_anti_no_timeout_budget_decision", "enterprise_agent_ops_patterns_anti_no_audit_log_decision", "enterprise_agent_ops_patterns_anti_no_rollback_decision", "enterprise_agent_ops_patterns_anti_no_failure_freeze_decision", ]

AREA_LIFECYCLE = "runtime_lifecycle"
AREA_OBSERVABILITY = "observability"
AREA_SAFETY = "safety_controls"
AREA_CHANGE = "change_management"
AREA_METRICS = "metrics"
AREA_INCIDENT = "incident_response"

PATTERN_AREAS: Dict[str, str] = {
    AREA_LIFECYCLE: "Runtime lifecycle: start, pause, stop, restart controls for running agent systems",
    AREA_OBSERVABILITY: "Observability: logs, metrics, and traces for agent fleets",
    AREA_SAFETY: "Safety controls: least-privilege scopes, permissions, and kill switches",
    AREA_CHANGE: "Change management: rollout, rollback, and audit logging for deployments",
    AREA_METRICS: "Metrics: success rate, retries, recovery time, and cost per successful task",
    AREA_INCIDENT: "Incident response: freeze, capture traces, isolate, patch, and resume gradually",
}

IDIOMS: Dict[str, str] = {
    AREA_LIFECYCLE: "Expose explicit start, pause, stop, and restart controls for every agent",
    AREA_OBSERVABILITY: "Instrument logs, metrics, and traces from day one",
    AREA_SAFETY: "Scope agents to least privilege and keep a tested kill switch",
    AREA_CHANGE: "Roll out with immutable artifacts and a rehearsed rollback",
    AREA_METRICS: "Track success, retries, recovery time, and cost per successful task",
    AREA_INCIDENT: "Freeze rollouts, capture traces, and resume gradually after the fix",
}


def _mutable_artifact(code: str) -> bool:
    return bool(re.search(r"(?i)(deploy|artifact|rollout|immutable)", code)) and bool(
        re.search(r"(?i)(non.?immutable.*artifact|mutable.*deployment.*artifact|artifact.*mutated.*in.*place|mutable.*artifact.*in.*place)", code)
    ) and not bool(re.search(r"(?i)(immutable.*artifact|artifact.*pinned)", code))


def _overprivileged_credentials(code: str) -> bool:
    return bool(re.search(r"(?i)(credential|permission|scope|privilege)", code)) and bool(
        re.search(r"(?i)(overprivileged.*credential|credentials.*beyond.*least.*privilege|scope.*too.*wide)", code)
    ) and not bool(re.search(r"(?i)(least.*privilege.*applied|scope.*narrowed)", code))


def _no_timeout_budget(code: str) -> bool:
    return bool(re.search(r"(?i)(timeout|retry|budget|limit)", code)) and bool(
        re.search(r"(?i)(no.*timeout.*budget|hard.*timeout.*missing|retry.*budget.*not.*set)", code)
    ) and not bool(re.search(r"(?i)(timeout.*budget.*set|hard.*timeout.*configured)", code))


def _no_audit_log(code: str) -> bool:
    return bool(re.search(r"(?i)(audit|log|high.?risk|action)", code)) and bool(
        re.search(r"(?i)(no.*audit.*log|audit.*log.*missing|high.?risk.*action.*unlogged)", code)
    ) and not bool(re.search(r"(?i)(audit.*log.*recorded|high.?risk.*action.*logged)", code))


def _no_rollback(code: str) -> bool:
    return bool(re.search(r"(?i)(rollback|rollout|deploy|change)", code)) and bool(
        re.search(r"(?i)(no.*rollback|rollback.*plan.*missing|rollout.*without.*rollback)", code)
    ) and not bool(re.search(r"(?i)(rollback.*planned|rollback.*rehearsed)", code))


def _no_failure_freeze(code: str) -> bool:
    return bool(re.search(r"(?i)(failure|incident|spike|rollout)", code)) and bool(
        re.search(r"(?i)(failure.*spike.*no.*freeze|rollout.*not.*frozen|incident.*without.*freeze)", code)
    ) and not bool(re.search(r"(?i)(rollout.*frozen|freeze.*applied)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "mutable_artifact": "Deploying mutable, non-immutable artifacts instead of pinned builds",
    "overprivileged_credentials": "Granting agent credentials beyond least-privilege scopes",
    "no_timeout_budget": "Running agents without hard timeout and retry budgets",
    "no_audit_log": "Executing high-risk actions without an audit log",
    "no_rollback": "Rolling out changes with no rollback plan",
    "no_failure_freeze": "Not freezing new rollouts when a failure spike begins",
}

_ANTI_CHECKS = {
    "mutable_artifact": _mutable_artifact,
    "overprivileged_credentials": _overprivileged_credentials,
    "no_timeout_budget": _no_timeout_budget,
    "no_audit_log": _no_audit_log,
    "no_rollback": _no_rollback,
    "no_failure_freeze": _no_failure_freeze,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_LIFECYCLE: ("lifecycle", "start", "pause", "stop", "restart", "runtime"),
        AREA_OBSERVABILITY: ("observability", "log", "metric", "trace", "monitor"),
        AREA_SAFETY: ("safety", "scope", "permission", "kill switch", "privilege"),
        AREA_CHANGE: ("change", "rollout", "rollback", "deploy", "audit"),
        AREA_METRICS: ("metric", "success rate", "retry", "cost", "recovery"),
        AREA_INCIDENT: ("incident", "failure", "spike", "freeze", "isolate"),
    }
    for area in (AREA_LIFECYCLE, AREA_OBSERVABILITY, AREA_SAFETY,
                 AREA_CHANGE, AREA_METRICS, AREA_INCIDENT):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_LIFECYCLE


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_LIFECYCLE])


def detect_anti_pattern(code: str) -> Tuple[str, ...]:
    return tuple(
        name for name, check in _ANTI_CHECKS.items() if check(code)
    )


def enterprise_agent_ops_patterns_runtime_lifecycle_decision(ok: bool) -> dict:
    """Decide the runtime_lifecycle decision.

    Grounded in the enterprise_agent_ops_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"runtime_lifecycle": bool, "reason": str}``.
    """
    if ok:
        return {"runtime_lifecycle": True, "reason": "Expose explicit start, pause, stop, and restart controls for every agent"}
    return {"runtime_lifecycle": False, "reason": "the runtime_lifecycle idiom is not satisfied"}
def enterprise_agent_ops_patterns_observability_decision(ok: bool) -> dict:
    """Decide the observability decision.

    Grounded in the enterprise_agent_ops_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"observability": bool, "reason": str}``.
    """
    if ok:
        return {"observability": True, "reason": "Instrument logs, metrics, and traces from day one"}
    return {"observability": False, "reason": "the observability idiom is not satisfied"}
def enterprise_agent_ops_patterns_safety_controls_decision(ok: bool) -> dict:
    """Decide the safety_controls decision.

    Grounded in the enterprise_agent_ops_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"safety_controls": bool, "reason": str}``.
    """
    if ok:
        return {"safety_controls": True, "reason": "Scope agents to least privilege and keep a tested kill switch"}
    return {"safety_controls": False, "reason": "the safety_controls idiom is not satisfied"}
def enterprise_agent_ops_patterns_change_management_decision(ok: bool) -> dict:
    """Decide the change_management decision.

    Grounded in the enterprise_agent_ops_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"change_management": bool, "reason": str}``.
    """
    if ok:
        return {"change_management": True, "reason": "Roll out with immutable artifacts and a rehearsed rollback"}
    return {"change_management": False, "reason": "the change_management idiom is not satisfied"}
def enterprise_agent_ops_patterns_metrics_decision(ok: bool) -> dict:
    """Decide the metrics decision.

    Grounded in the enterprise_agent_ops_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"metrics": bool, "reason": str}``.
    """
    if ok:
        return {"metrics": True, "reason": "Track success, retries, recovery time, and cost per successful task"}
    return {"metrics": False, "reason": "the metrics idiom is not satisfied"}
def enterprise_agent_ops_patterns_incident_response_decision(ok: bool) -> dict:
    """Decide the incident_response decision.

    Grounded in the enterprise_agent_ops_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"incident_response": bool, "reason": str}``.
    """
    if ok:
        return {"incident_response": True, "reason": "Freeze rollouts, capture traces, and resume gradually after the fix"}
    return {"incident_response": False, "reason": "the incident_response idiom is not satisfied"}
def enterprise_agent_ops_patterns_anti_mutable_artifact_decision(clean: bool) -> dict:
    """Decide the enterprise_agent_ops_patterns anti-mutable_artifact decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Deploying mutable, non-immutable artifacts instead of pinned builds"}
    return {"clean": False, "reason": "anti-pattern present: Deploying mutable, non-immutable artifacts instead of pinned builds"}
def enterprise_agent_ops_patterns_anti_overprivileged_credentials_decision(clean: bool) -> dict:
    """Decide the enterprise_agent_ops_patterns anti-overprivileged_credentials decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Granting agent credentials beyond least-privilege scopes"}
    return {"clean": False, "reason": "anti-pattern present: Granting agent credentials beyond least-privilege scopes"}
def enterprise_agent_ops_patterns_anti_no_timeout_budget_decision(clean: bool) -> dict:
    """Decide the enterprise_agent_ops_patterns anti-no_timeout_budget decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Running agents without hard timeout and retry budgets"}
    return {"clean": False, "reason": "anti-pattern present: Running agents without hard timeout and retry budgets"}
def enterprise_agent_ops_patterns_anti_no_audit_log_decision(clean: bool) -> dict:
    """Decide the enterprise_agent_ops_patterns anti-no_audit_log decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Executing high-risk actions without an audit log"}
    return {"clean": False, "reason": "anti-pattern present: Executing high-risk actions without an audit log"}
def enterprise_agent_ops_patterns_anti_no_rollback_decision(clean: bool) -> dict:
    """Decide the enterprise_agent_ops_patterns anti-no_rollback decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Rolling out changes with no rollback plan"}
    return {"clean": False, "reason": "anti-pattern present: Rolling out changes with no rollback plan"}
def enterprise_agent_ops_patterns_anti_no_failure_freeze_decision(clean: bool) -> dict:
    """Decide the enterprise_agent_ops_patterns anti-no_failure_freeze decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Not freezing new rollouts when a failure spike begins"}
    return {"clean": False, "reason": "anti-pattern present: Not freezing new rollouts when a failure spike begins"}


@dataclass(frozen=True)
class EnterpriseAgentOpsReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_enterprise_agent_ops_code(code: str) -> EnterpriseAgentOpsReview:
    area = classify_pattern_area(code)
    return EnterpriseAgentOpsReview(
        area=area,
        anti_patterns=detect_anti_pattern(code),
        idiom=select_idiom(area),
    )


def format_review(review: EnterpriseAgentOpsReview) -> str:
    lines = [
        "# Enterprise Agent Ops Review",
        "",
        f"- area: {review.area}",
        f"- idiom: {review.idiom}",
        f"- anti-patterns: {', '.join(review.anti_patterns) if review.anti_patterns else 'none'}",
    ]
    return "\n".join(lines)
