"""Kubernetes patterns core (S402).

Deterministic, stdlib-only model of ECC's `kubernetes-patterns` skill:
production-grade workload patterns, resource management, RBAC, probes,
autoscaling, ConfigMap/Secret handling, and kubectl debugging for
deploying, managing, and debugging workloads reliably. The skill ships
copy-pasteable YAML and kubectl commands; the adoptable deterministic core
is the **classification, idiom selection, anti-pattern detection, and
review machinery**:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> the pattern
  area a concern or code snippet belongs to;
* ``IDIOMS`` / ``select_idiom(area)`` -> the recommended technique for an
  area;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> detect documented
  anti-patterns (:latest tag, running as root, no resource limits,
  plaintext secrets in ConfigMaps, ClusterAdmin for app SAs, PDB with
  minAvailable: 0, restartPolicy Always in a Job);
* ``K8sReview`` / ``review_k8s_code(code)`` -> a deterministic review
  combining area classification, detected anti-patterns, and idiom
  recommendations;
* ``format_review(review)`` -> render the review report.

The Kubernetes runtime is external; classification and detection are fully
deterministic and testable.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_WORKLOADS", "AREA_PROBES", "AREA_RESOURCES", "AREA_RBAC",
    "AREA_CONFIG", "AREA_AUTOSCALING", "AREA_DEBUGGING",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "K8sReview", "review_k8s_code", "format_review",
"kubernetes_patterns_workloads_decision", "kubernetes_patterns_probes_decision", "kubernetes_patterns_resource_management_decision", "kubernetes_patterns_rbac_decision", "kubernetes_patterns_config_secrets_decision", "kubernetes_patterns_autoscaling_decision", "kubernetes_patterns_debugging_decision", "kubernetes_patterns_anti_latest_tag_decision", "kubernetes_patterns_anti_running_as_root_decision", "kubernetes_patterns_anti_no_resource_limits_decision", "kubernetes_patterns_anti_plaintext_secrets_configmap_decision", "kubernetes_patterns_anti_cluster_admin_app_decision", "kubernetes_patterns_anti_pdb_min_available_zero_decision", "kubernetes_patterns_anti_job_restart_always_decision", ]

AREA_WORKLOADS = "workloads"
AREA_PROBES = "probes"
AREA_RESOURCES = "resource_management"
AREA_RBAC = "rbac"
AREA_CONFIG = "config_secrets"
AREA_AUTOSCALING = "autoscaling"
AREA_DEBUGGING = "debugging"

PATTERN_AREAS: Dict[str, str] = {
    AREA_WORKLOADS: "Deployments, Services, Ingress, Jobs, CronJobs, rollout strategy",
    AREA_PROBES: "startup, liveness, readiness probes and threshold math",
    AREA_RESOURCES: "resource requests vs limits by workload type",
    AREA_RBAC: "least-privilege ServiceAccount/Role/RoleBinding, token automount",
    AREA_CONFIG: "ConfigMaps, Secrets, envFrom, secret management",
    AREA_AUTOSCALING: "HPA, PodDisruptionBudget, replicas",
    AREA_DEBUGGING: "kubectl logs/exec/describe/events/port-forward, pod churn triage",
}

# Recommended technique per area.
IDIOMS: Dict[str, str] = {
    AREA_WORKLOADS: "Use a RollingUpdate strategy with maxUnavailable 0, pinned immutable images, and restartPolicy OnFailure for Jobs",
    AREA_PROBES: "Use a startupProbe for slow starts, then liveness (restart) and readiness (endpoints) probes with threshold × periodSeconds math",
    AREA_RESOURCES: "Set requests and limits on every container, sizing limits 2-4x requests for web APIs",
    AREA_RBAC: "Use a dedicated ServiceAccount per app, automountServiceAccountToken false unless the API is needed, and grant least privilege",
    AREA_CONFIG: "Put non-sensitive config in ConfigMaps and sensitive data in Secrets via Sealed Secrets or an external secrets operator",
    AREA_AUTOSCALING: "Configure HPA with minReplicas 2+ and a PDB with minAvailable to protect against node drain",
    AREA_DEBUGGING: "Diagnose with describe, logs --previous, get events, and dry-run before rolling back",
}

# Anti-pattern -> detection predicate over code text.
def _latest_tag(code: str) -> bool:
    return bool(re.search(r"\bimage:\s*\S*:latest\b", code, re.IGNORECASE))


def _running_as_root(code: str) -> bool:
    return bool(re.search(r"securityContext\s*:\s*\{\s*\}", code, re.IGNORECASE))


def _no_resource_limits(code: str) -> bool:
    return bool(re.search(r"\bcontainers\s*:", code, re.IGNORECASE)) and not bool(
        re.search(r"\bresources\s*:", code, re.IGNORECASE)
    )


def _plaintext_secrets_configmap(code: str) -> bool:
    return bool(re.search(r"\bkind:\s*ConfigMap\b", code, re.IGNORECASE)) and bool(
        re.search(r"(PASSWORD|SECRET|TOKEN|KEY)\s*:\s*['\"]?\S+['\"]?", code, re.IGNORECASE)
    )


def _cluster_admin_app(code: str) -> bool:
    return bool(re.search(r"\bkind:\s*ClusterRoleBinding\b", code, re.IGNORECASE)) and bool(
        re.search(r"cluster-admin", code, re.IGNORECASE)
    )


def _pdb_min_available_zero(code: str) -> bool:
    return bool(re.search(r"\bminAvailable\s*:\s*0\b", code, re.IGNORECASE))


def _job_restart_always(code: str) -> bool:
    return bool(re.search(r"\bkind:\s*Job\b", code, re.IGNORECASE)) and bool(
        re.search(r"restartPolicy\s*:\s*Always", code, re.IGNORECASE)
    )


ANTI_PATTERNS: Dict[str, str] = {
    "latest_tag": "using the :latest image tag (non-deterministic deployments)",
    "running_as_root": "running containers as root (empty securityContext)",
    "no_resource_limits": "no resource requests/limits on containers",
    "plaintext_secrets_configmap": "storing plaintext secrets in ConfigMaps",
    "cluster_admin_app": "ClusterAdmin grant to an application ServiceAccount",
    "pdb_min_available_zero": "PDB with minAvailable: 0 (defeats the purpose)",
    "job_restart_always": "restartPolicy: Always in a Job (infinite restart loop)",
}
_ANTI_CHECKS = {
    "latest_tag": _latest_tag,
    "running_as_root": _running_as_root,
    "no_resource_limits": _no_resource_limits,
    "plaintext_secrets_configmap": _plaintext_secrets_configmap,
    "cluster_admin_app": _cluster_admin_app,
    "pdb_min_available_zero": _pdb_min_available_zero,
    "job_restart_always": _job_restart_always,
}


def classify_pattern_area(concern: str) -> str:
    """Classify a concern or code snippet into a Kubernetes pattern area.

    Matches keyword signals; defaults to workloads for unrecognized
    input.
    """
    c = concern.strip().lower()
    signals = {
        AREA_WORKLOADS: ("deployment", "workload", "service ", "services", "ingress", "job", "cronjob", "rollout", " replicas"),
        AREA_PROBES: ("probe", "liveness", "readiness", "startup probe", "failurethreshold", "periodseconds"),
        AREA_RESOURCES: ("resource", "requests", "limits", "resource management", "oom"),
        AREA_RBAC: ("rbac", "serviceaccount", "role", "rolebinding", "least privilege", "clusterrole", "token automount"),
        AREA_CONFIG: ("configmap", "secret", "envfrom", "config", "secret management", "sealed secrets"),
        AREA_AUTOSCALING: ("autoscaling", "hpa", "horizontal pod autoscaler", "pod disruption budget", "pdb", "minreplicas"),
        AREA_DEBUGGING: ("debugging", "kubectl", "logs", "describe", "events", "port-forward", "crashloopbackoff", "pod churn"),
    }
    for area in (AREA_WORKLOADS, AREA_PROBES, AREA_RESOURCES, AREA_RBAC,
                 AREA_CONFIG, AREA_AUTOSCALING, AREA_DEBUGGING):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_WORKLOADS


def select_idiom(area: str) -> str:
    """Return the recommended technique for a pattern area."""
    return IDIOMS.get(area, IDIOMS[AREA_WORKLOADS])


def detect_anti_pattern(code: str) -> List[str]:
    """Detect documented Kubernetes anti-patterns in code text."""
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


def kubernetes_patterns_workloads_decision(ok: bool) -> dict:
    """Decide the workloads decision.

    Grounded in the kubernetes_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"workloads": bool, "reason": str}``.
    """
    if ok:
        return {"workloads": True, "reason": "Use a RollingUpdate strategy with maxUnavailable 0, pinned immutable images, and restartPolicy OnFailure for Jobs"}
    return {"workloads": False, "reason": "the workloads idiom is not satisfied"}
def kubernetes_patterns_probes_decision(ok: bool) -> dict:
    """Decide the probes decision.

    Grounded in the kubernetes_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"probes": bool, "reason": str}``.
    """
    if ok:
        return {"probes": True, "reason": "Use a startupProbe for slow starts, then liveness (restart) and readiness (endpoints) probes with threshold \u00d7 periodSeconds math"}
    return {"probes": False, "reason": "the probes idiom is not satisfied"}
def kubernetes_patterns_resource_management_decision(ok: bool) -> dict:
    """Decide the resource_management decision.

    Grounded in the kubernetes_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"resource_management": bool, "reason": str}``.
    """
    if ok:
        return {"resource_management": True, "reason": "Set requests and limits on every container, sizing limits 2-4x requests for web APIs"}
    return {"resource_management": False, "reason": "the resource_management idiom is not satisfied"}
def kubernetes_patterns_rbac_decision(ok: bool) -> dict:
    """Decide the rbac decision.

    Grounded in the kubernetes_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"rbac": bool, "reason": str}``.
    """
    if ok:
        return {"rbac": True, "reason": "Use a dedicated ServiceAccount per app, automountServiceAccountToken false unless the API is needed, and grant least privilege"}
    return {"rbac": False, "reason": "the rbac idiom is not satisfied"}
def kubernetes_patterns_config_secrets_decision(ok: bool) -> dict:
    """Decide the config_secrets decision.

    Grounded in the kubernetes_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"config_secrets": bool, "reason": str}``.
    """
    if ok:
        return {"config_secrets": True, "reason": "Put non-sensitive config in ConfigMaps and sensitive data in Secrets via Sealed Secrets or an external secrets operator"}
    return {"config_secrets": False, "reason": "the config_secrets idiom is not satisfied"}
def kubernetes_patterns_autoscaling_decision(ok: bool) -> dict:
    """Decide the autoscaling decision.

    Grounded in the kubernetes_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"autoscaling": bool, "reason": str}``.
    """
    if ok:
        return {"autoscaling": True, "reason": "Configure HPA with minReplicas 2+ and a PDB with minAvailable to protect against node drain"}
    return {"autoscaling": False, "reason": "the autoscaling idiom is not satisfied"}
def kubernetes_patterns_debugging_decision(ok: bool) -> dict:
    """Decide the debugging decision.

    Grounded in the kubernetes_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"debugging": bool, "reason": str}``.
    """
    if ok:
        return {"debugging": True, "reason": "Diagnose with describe, logs --previous, get events, and dry-run before rolling back"}
    return {"debugging": False, "reason": "the debugging idiom is not satisfied"}
def kubernetes_patterns_anti_latest_tag_decision(clean: bool) -> dict:
    """Decide the kubernetes_patterns anti-latest_tag decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: using the :latest image tag (non-deterministic deployments)"}
    return {"clean": False, "reason": "anti-pattern present: using the :latest image tag (non-deterministic deployments)"}
def kubernetes_patterns_anti_running_as_root_decision(clean: bool) -> dict:
    """Decide the kubernetes_patterns anti-running_as_root decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: running containers as root (empty securityContext)"}
    return {"clean": False, "reason": "anti-pattern present: running containers as root (empty securityContext)"}
def kubernetes_patterns_anti_no_resource_limits_decision(clean: bool) -> dict:
    """Decide the kubernetes_patterns anti-no_resource_limits decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: no resource requests/limits on containers"}
    return {"clean": False, "reason": "anti-pattern present: no resource requests/limits on containers"}
def kubernetes_patterns_anti_plaintext_secrets_configmap_decision(clean: bool) -> dict:
    """Decide the kubernetes_patterns anti-plaintext_secrets_configmap decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: storing plaintext secrets in ConfigMaps"}
    return {"clean": False, "reason": "anti-pattern present: storing plaintext secrets in ConfigMaps"}
def kubernetes_patterns_anti_cluster_admin_app_decision(clean: bool) -> dict:
    """Decide the kubernetes_patterns anti-cluster_admin_app decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: ClusterAdmin grant to an application ServiceAccount"}
    return {"clean": False, "reason": "anti-pattern present: ClusterAdmin grant to an application ServiceAccount"}
def kubernetes_patterns_anti_pdb_min_available_zero_decision(clean: bool) -> dict:
    """Decide the kubernetes_patterns anti-pdb_min_available_zero decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: PDB with minAvailable: 0 (defeats the purpose)"}
    return {"clean": False, "reason": "anti-pattern present: PDB with minAvailable: 0 (defeats the purpose)"}
def kubernetes_patterns_anti_job_restart_always_decision(clean: bool) -> dict:
    """Decide the kubernetes_patterns anti-job_restart_always decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: restartPolicy: Always in a Job (infinite restart loop)"}
    return {"clean": False, "reason": "anti-pattern present: restartPolicy: Always in a Job (infinite restart loop)"}


@dataclass(frozen=True)
class K8sReview:
    """A deterministic Kubernetes code review."""

    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_k8s_code(code: str) -> K8sReview:
    """Review Kubernetes code: classify the area, detect anti-patterns,
    recommend a technique."""
    area = classify_pattern_area(code)
    return K8sReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: K8sReview) -> str:
    """Render the Kubernetes code review report."""
    lines = ["# Kubernetes Pattern Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    if review.anti_patterns:
        lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}")
    else:
        lines.append("- anti-patterns: none")
    return "\n".join(lines) + "\n"
