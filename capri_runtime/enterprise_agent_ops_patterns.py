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
]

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
