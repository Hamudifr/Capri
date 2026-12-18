"""Kubernetes Patterns patterns core (S700).

Deterministic, stdlib-only model of ECC's `kubernetes-patterns` skill: Kubernetes workload patterns for resource management, RBAC, probes, autoscaling, ConfigMap/Secret handling, and kubectl debugging The adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented anti-patterns
  (latest_tag, missing_probes, root_container, missing_resource_limits, over_privileged_rbac, config_in_env);
* ``KubernetesPatternsReview`` / ``review_kubernetes_patterns_code(code)`` -> a deterministic review;
  ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
"AREA_WORKLOADS", "AREA_RESOURCES", "AREA_RBAC", "AREA_PROBES", "AREA_AUTOSCALING", "AREA_CONFIG",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "KubernetesPatternsReview", "review_kubernetes_patterns_code", "format_review",
"kubernetes_patterns_patterns_workload_design_decision", "kubernetes_patterns_patterns_resource_management_decision", "kubernetes_patterns_patterns_rbac_decision", "kubernetes_patterns_patterns_probes_decision", "kubernetes_patterns_patterns_autoscaling_decision", "kubernetes_patterns_patterns_config_secrets_decision", "kubernetes_patterns_patterns_anti_latest_tag_decision", "kubernetes_patterns_patterns_anti_missing_probes_decision", "kubernetes_patterns_patterns_anti_root_container_decision", "kubernetes_patterns_patterns_anti_missing_resource_limits_decision", "kubernetes_patterns_patterns_anti_over_privileged_rbac_decision", "kubernetes_patterns_patterns_anti_config_in_env_decision", ]

AREA_WORKLOADS = "workload_design"
AREA_RESOURCES = "resource_management"
AREA_RBAC = "rbac"
AREA_PROBES = "probes"
AREA_AUTOSCALING = "autoscaling"
AREA_CONFIG = "config_secrets"

PATTERN_AREAS: Dict[str, str] = {
    AREA_WORKLOADS: 'Workload design: Deployments, StatefulSets, Jobs, and pod design',
    AREA_RESOURCES: 'Resource management: requests, limits, and resource quotas',
    AREA_RBAC: 'RBAC: roles, bindings, and least-privilege access',
    AREA_PROBES: 'Probes: liveness, readiness, and startup probes',
    AREA_AUTOSCALING: 'Autoscaling: HPA, VPA, and scaling strategies',
    AREA_CONFIG: 'Config and secrets: ConfigMaps, Secrets, and external configuration',
}

IDIOMS: Dict[str, str] = {
    AREA_WORKLOADS: 'Design workloads with appropriate controller types',
    AREA_RESOURCES: 'Set resource requests and limits for every workload',
    AREA_RBAC: 'Apply least-privilege RBAC with scoped roles',
    AREA_PROBES: 'Configure liveness, readiness, and startup probes',
    AREA_AUTOSCALING: 'Configure autoscaling with HPA or VPA',
    AREA_CONFIG: 'Manage configuration through ConfigMaps and Secrets',
}

ANTI_PATTERNS: Dict[str, str] = {
    'latest_tag': 'Use latest image tags',
    'missing_probes': 'Omit probe configuration',
    'root_container': 'Run containers as root',
    'missing_resource_limits': 'Omit resource requests and limits',
    'over_privileged_rbac': 'Over-privileged RBAC roles',
    'config_in_env': 'Config in environment variables instead of ConfigMaps',
}

def _check_latest_tag(code: str) -> bool:
    if not re.search(r"latest\ image\ tags\ used\ in\ deployments", code, re.IGNORECASE):
        return False
    return not re.search(r"\bpinned\ immutable\ image\ tags\ used\ in\ deployments\b", code, re.IGNORECASE)

def _check_missing_probes(code: str) -> bool:
    if not re.search(r"probe\ configuration\ omitted\ from\ workload\ manifests", code, re.IGNORECASE):
        return False
    return not re.search(r"\bliveness\ and\ readiness\ probes\ configured\ on\ workloads\b", code, re.IGNORECASE)

def _check_root_container(code: str) -> bool:
    if not re.search(r"containers\ running\ as\ root\ in\ pod\ specs", code, re.IGNORECASE):
        return False
    return not re.search(r"\bcontainers\ running\ as\ non-root\ with\ runAsNonRoot\b", code, re.IGNORECASE)

def _check_missing_resource_limits(code: str) -> bool:
    if not re.search(r"resource\ requests\ and\ limits\ omitted\ from\ pod\ specs", code, re.IGNORECASE):
        return False
    return not re.search(r"\bresource\ requests\ and\ limits\ set\ on\ every\ pod\b", code, re.IGNORECASE)

def _check_over_privileged_rbac(code: str) -> bool:
    if not re.search(r"rbac\ roles\ granted\ with\ excessive\ privileges", code, re.IGNORECASE):
        return False
    return not re.search(r"\brbac\ roles\ scoped\ to\ least\ privilege\b", code, re.IGNORECASE)

def _check_config_in_env(code: str) -> bool:
    if not re.search(r"configuration\ stored\ in\ environment\ variables\ instead\ of\ configmaps", code, re.IGNORECASE):
        return False
    return not re.search(r"\bconfiguration\ managed\ through\ configmaps\ and\ secrets\b", code, re.IGNORECASE)


_ANTI_CHECKS = {
    'latest_tag': _check_latest_tag,
    'missing_probes': _check_missing_probes,
    'root_container': _check_root_container,
    'missing_resource_limits': _check_missing_resource_limits,
    'over_privileged_rbac': _check_over_privileged_rbac,
    'config_in_env': _check_config_in_env
}

_CLASSIFY_SIGNALS = {
    AREA_WORKLOADS: ['workload design', 'deployments', 'statefulsets', 'jobs', 'pod design'],
    AREA_RESOURCES: ['resource management', 'requests', 'limits', 'resource quotas'],
    AREA_RBAC: ['rbac', 'roles', 'bindings', 'least-privilege'],
    AREA_PROBES: ['probes', 'liveness', 'readiness', 'startup probes'],
    AREA_AUTOSCALING: ['autoscaling', 'hpa', 'vpa', 'scaling strategies'],
    AREA_CONFIG: ['config and secrets', 'configmaps', 'secrets', 'external configuration'],
}


def classify_pattern_area(concern: str) -> str:
    """Return the canonical area for a concern string."""
    c = concern.strip().lower()
    for area in (AREA_WORKLOADS, AREA_RESOURCES, AREA_RBAC, AREA_PROBES, AREA_AUTOSCALING, AREA_CONFIG):
        for sig in _CLASSIFY_SIGNALS[area]:
            if sig in c:
                return area
    return AREA_WORKLOADS


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_WORKLOADS])


def detect_anti_pattern(code: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            hits.append(name)
    return sorted(hits)


def kubernetes_patterns_patterns_workload_design_decision(ok: bool) -> dict:
    """Decide the workload_design decision.

    Grounded in the kubernetes_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"workload_design": bool, "reason": str}``.
    """
    if ok:
        return {"workload_design": True, "reason": "Design workloads with appropriate controller types"}
    return {"workload_design": False, "reason": "the workload_design idiom is not satisfied"}
def kubernetes_patterns_patterns_resource_management_decision(ok: bool) -> dict:
    """Decide the resource_management decision.

    Grounded in the kubernetes_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"resource_management": bool, "reason": str}``.
    """
    if ok:
        return {"resource_management": True, "reason": "Set resource requests and limits for every workload"}
    return {"resource_management": False, "reason": "the resource_management idiom is not satisfied"}
def kubernetes_patterns_patterns_rbac_decision(ok: bool) -> dict:
    """Decide the rbac decision.

    Grounded in the kubernetes_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"rbac": bool, "reason": str}``.
    """
    if ok:
        return {"rbac": True, "reason": "Apply least-privilege RBAC with scoped roles"}
    return {"rbac": False, "reason": "the rbac idiom is not satisfied"}
def kubernetes_patterns_patterns_probes_decision(ok: bool) -> dict:
    """Decide the probes decision.

    Grounded in the kubernetes_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"probes": bool, "reason": str}``.
    """
    if ok:
        return {"probes": True, "reason": "Configure liveness, readiness, and startup probes"}
    return {"probes": False, "reason": "the probes idiom is not satisfied"}
def kubernetes_patterns_patterns_autoscaling_decision(ok: bool) -> dict:
    """Decide the autoscaling decision.

    Grounded in the kubernetes_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"autoscaling": bool, "reason": str}``.
    """
    if ok:
        return {"autoscaling": True, "reason": "Configure autoscaling with HPA or VPA"}
    return {"autoscaling": False, "reason": "the autoscaling idiom is not satisfied"}
def kubernetes_patterns_patterns_config_secrets_decision(ok: bool) -> dict:
    """Decide the config_secrets decision.

    Grounded in the kubernetes_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"config_secrets": bool, "reason": str}``.
    """
    if ok:
        return {"config_secrets": True, "reason": "Manage configuration through ConfigMaps and Secrets"}
    return {"config_secrets": False, "reason": "the config_secrets idiom is not satisfied"}
def kubernetes_patterns_patterns_anti_latest_tag_decision(clean: bool) -> dict:
    """Decide the kubernetes_patterns_patterns anti-latest_tag decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Use latest image tags"}
    return {"clean": False, "reason": "anti-pattern present: Use latest image tags"}
def kubernetes_patterns_patterns_anti_missing_probes_decision(clean: bool) -> dict:
    """Decide the kubernetes_patterns_patterns anti-missing_probes decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Omit probe configuration"}
    return {"clean": False, "reason": "anti-pattern present: Omit probe configuration"}
def kubernetes_patterns_patterns_anti_root_container_decision(clean: bool) -> dict:
    """Decide the kubernetes_patterns_patterns anti-root_container decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Run containers as root"}
    return {"clean": False, "reason": "anti-pattern present: Run containers as root"}
def kubernetes_patterns_patterns_anti_missing_resource_limits_decision(clean: bool) -> dict:
    """Decide the kubernetes_patterns_patterns anti-missing_resource_limits decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Omit resource requests and limits"}
    return {"clean": False, "reason": "anti-pattern present: Omit resource requests and limits"}
def kubernetes_patterns_patterns_anti_over_privileged_rbac_decision(clean: bool) -> dict:
    """Decide the kubernetes_patterns_patterns anti-over_privileged_rbac decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Over-privileged RBAC roles"}
    return {"clean": False, "reason": "anti-pattern present: Over-privileged RBAC roles"}
def kubernetes_patterns_patterns_anti_config_in_env_decision(clean: bool) -> dict:
    """Decide the kubernetes_patterns_patterns anti-config_in_env decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Config in environment variables instead of ConfigMaps"}
    return {"clean": False, "reason": "anti-pattern present: Config in environment variables instead of ConfigMaps"}


@dataclass(frozen=True)
class KubernetesPatternsReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_kubernetes_patterns_code(code: str) -> KubernetesPatternsReview:
    area = classify_pattern_area(code)
    return KubernetesPatternsReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: KubernetesPatternsReview) -> str:
    lines = ["# Kubernetes Patterns Review", ""]
    lines.append(f"area: {review.area}")
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    else:
        lines.append("anti-patterns: none")
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
