"""Deployment patterns core (S435).

Deterministic, stdlib-only model of ECC's `deployment-patterns` skill:
deployment workflows, CI/CD pipeline patterns, Docker containerization,
health checks, rollback strategies, and production readiness checklists
for web applications. The adoptable deterministic core is the
**classification, idiom selection, anti-pattern detection, and review**
machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> deployment
  area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (running as root, :latest tags, single COPY layer, dev
  deps in prod, secrets in image, missing HEALTHCHECK, no rollback
  strategy, backward-incompatible rolling deploy);
* ``DeploymentReview`` / ``review_deployment_code(code)`` -> a
  deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_ROLLING", "AREA_BLUE_GREEN", "AREA_CANARY", "AREA_DOCKER",
    "AREA_CICD", "AREA_HEALTH", "AREA_ROLLBACK", "PATTERN_AREAS", "IDIOMS",
    "ANTI_PATTERNS", "classify_pattern_area", "select_idiom",
    "detect_anti_pattern", "DeploymentReview", "review_deployment_code",
    "format_review",
"deployment_patterns_rolling_deployment_decision", "deployment_patterns_blue_green_decision", "deployment_patterns_canary_decision", "deployment_patterns_docker_decision", "deployment_patterns_ci_cd_decision", "deployment_patterns_health_checks_decision", "deployment_patterns_rollback_strategy_decision", "deployment_patterns_anti_running_as_root_decision", "deployment_patterns_anti_latest_tags_decision", "deployment_patterns_anti_single_copy_layer_decision", "deployment_patterns_anti_dev_deps_in_prod_decision", "deployment_patterns_anti_secrets_in_image_decision", "deployment_patterns_anti_missing_healthcheck_decision", "deployment_patterns_anti_no_rollback_strategy_decision", "deployment_patterns_anti_backward_incompatible_rolling_decision", ]

AREA_ROLLING = "rolling_deployment"
AREA_BLUE_GREEN = "blue_green"
AREA_CANARY = "canary"
AREA_DOCKER = "docker"
AREA_CICD = "ci_cd"
AREA_HEALTH = "health_checks"
AREA_ROLLBACK = "rollback_strategy"

PATTERN_AREAS: Dict[str, str] = {
    AREA_ROLLING: "gradually replacing instances (default)",
    AREA_BLUE_GREEN: "two identical environments with atomic traffic switch",
    AREA_CANARY: "routing a small percentage of traffic to the new version first",
    AREA_DOCKER: "multi-stage Dockerfiles, non-root, layer caching",
    AREA_CICD: "CI/CD pipeline stages and artifact flow",
    AREA_HEALTH: "health endpoints and Kubernetes probes",
    AREA_ROLLBACK: "rollback strategies for failed deployments",
}

IDIOMS: Dict[str, str] = {
    AREA_ROLLING: "Use rolling deployment for backward-compatible changes",
    AREA_BLUE_GREEN: "Use blue-green for critical services needing instant rollback",
    AREA_CANARY: "Use canary for high-traffic or risky changes with feature flags",
    AREA_DOCKER: "Use multi-stage builds, specific tags, non-root user, and HEALTHCHECK",
    AREA_CICD: "Run lint/typecheck/test, build image, deploy staging, smoke test, then prod",
    AREA_HEALTH: "Expose /health and configure liveness/readiness/startup probes",
    AREA_ROLLBACK: "Plan a rollback path (traffic switch or image revert) before release",
}


def _running_as_root(code: str) -> bool:
    return bool(re.search(r"(?i)^USER\s+root|^USER\s+0\b", code, re.MULTILINE)) or bool(
        re.search(r"(?i)useradd|adduser", code) and not bool(re.search(r"(?i)USER\s+\w+", code))
    )


def _latest_tags(code: str) -> bool:
    return bool(re.search(r"(?i)FROM\s+\w+:latest\b", code))


def _single_copy_layer(code: str) -> bool:
    return bool(re.search(r"(?i)^COPY\s+\.\s+\.", code, re.MULTILINE)) and not bool(
        re.search(r"(?i)package.*\.|go\.mod|requirements", code)
    )


def _dev_deps_in_prod(code: str) -> bool:
    return bool(re.search(r"(?i)npm\s+install\s+--(?:save-)?dev|pip\s+install.*dev", code)) and bool(
        re.search(r"(?i)FROM\s+\w+:\d", code)
    )


def _secrets_in_image(code: str) -> bool:
    return bool(re.search(r"(?i)(ENV|ARG)\s+(API_KEY|SECRET|TOKEN|PASSWORD)\s*=\s*[\"']?[A-Za-z0-9_\-]{8,}", code))


def _missing_healthcheck(code: str) -> bool:
    return bool(re.search(r"(?i)FROM\s+\w+:\d", code)) and not bool(re.search(r"(?i)HEALTHCHECK", code))


def _no_rollback_strategy(code: str) -> bool:
    return bool(re.search(r"(?i)(deploy|release|promote)", code)) and not bool(
        re.search(r"(?i)(rollback|revert|switch back|previous version)", code)
    )


def _backward_incompatible_rolling(code: str) -> bool:
    return bool(re.search(r"(?i)(rolling|rollout)", code)) and bool(
        re.search(r"(?i)(breaking|incompatible|schema change|api change)", code)
    )


ANTI_PATTERNS: Dict[str, str] = {
    "running_as_root": "running containers as root",
    "latest_tags": "using :latest base image tags",
    "single_copy_layer": "copying the entire repo in one COPY layer",
    "dev_deps_in_prod": "installing dev dependencies in the production image",
    "secrets_in_image": "storing secrets in the image via ENV/ARG",
    "missing_healthcheck": "Dockerfile without a HEALTHCHECK instruction",
    "no_rollback_strategy": "deploy flow without a rollback plan",
    "backward_incompatible_rolling": "rolling deploy with backward-incompatible changes",
}
_ANTI_CHECKS = {
    "running_as_root": _running_as_root,
    "latest_tags": _latest_tags,
    "single_copy_layer": _single_copy_layer,
    "dev_deps_in_prod": _dev_deps_in_prod,
    "secrets_in_image": _secrets_in_image,
    "missing_healthcheck": _missing_healthcheck,
    "no_rollback_strategy": _no_rollback_strategy,
    "backward_incompatible_rolling": _backward_incompatible_rolling,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower()
    signals = {
        AREA_ROLLING: ("rolling", "rolling deployment", "gradual rollout"),
        AREA_BLUE_GREEN: ("blue-green", "blue green", "atomic traffic switch"),
        AREA_CANARY: ("canary", "canary deployment", "traffic splitting"),
        AREA_DOCKER: ("docker", "dockerfile", "container", "multi-stage", "image"),
        AREA_CICD: ("ci/cd", "cicd", "pipeline", "github actions", "deploy staging"),
        AREA_HEALTH: ("health check", "healthcheck", "readiness", "liveness", "probe"),
        AREA_ROLLBACK: ("rollback", "rollback strategy", "revert", "switch back"),
    }
    for area in (AREA_ROLLING, AREA_BLUE_GREEN, AREA_CANARY, AREA_DOCKER,
                 AREA_CICD, AREA_HEALTH, AREA_ROLLBACK):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_ROLLING


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_ROLLING])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


def deployment_patterns_rolling_deployment_decision(ok: bool) -> dict:
    """Decide the rolling_deployment decision.

    Grounded in the deployment_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"rolling_deployment": bool, "reason": str}``.
    """
    if ok:
        return {"rolling_deployment": True, "reason": "Use rolling deployment for backward-compatible changes"}
    return {"rolling_deployment": False, "reason": "the rolling_deployment idiom is not satisfied"}
def deployment_patterns_blue_green_decision(ok: bool) -> dict:
    """Decide the blue_green decision.

    Grounded in the deployment_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"blue_green": bool, "reason": str}``.
    """
    if ok:
        return {"blue_green": True, "reason": "Use blue-green for critical services needing instant rollback"}
    return {"blue_green": False, "reason": "the blue_green idiom is not satisfied"}
def deployment_patterns_canary_decision(ok: bool) -> dict:
    """Decide the canary decision.

    Grounded in the deployment_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"canary": bool, "reason": str}``.
    """
    if ok:
        return {"canary": True, "reason": "Use canary for high-traffic or risky changes with feature flags"}
    return {"canary": False, "reason": "the canary idiom is not satisfied"}
def deployment_patterns_docker_decision(ok: bool) -> dict:
    """Decide the docker decision.

    Grounded in the deployment_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"docker": bool, "reason": str}``.
    """
    if ok:
        return {"docker": True, "reason": "Use multi-stage builds, specific tags, non-root user, and HEALTHCHECK"}
    return {"docker": False, "reason": "the docker idiom is not satisfied"}
def deployment_patterns_ci_cd_decision(ok: bool) -> dict:
    """Decide the ci_cd decision.

    Grounded in the deployment_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"ci_cd": bool, "reason": str}``.
    """
    if ok:
        return {"ci_cd": True, "reason": "Run lint/typecheck/test, build image, deploy staging, smoke test, then prod"}
    return {"ci_cd": False, "reason": "the ci_cd idiom is not satisfied"}
def deployment_patterns_health_checks_decision(ok: bool) -> dict:
    """Decide the health_checks decision.

    Grounded in the deployment_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"health_checks": bool, "reason": str}``.
    """
    if ok:
        return {"health_checks": True, "reason": "Expose /health and configure liveness/readiness/startup probes"}
    return {"health_checks": False, "reason": "the health_checks idiom is not satisfied"}
def deployment_patterns_rollback_strategy_decision(ok: bool) -> dict:
    """Decide the rollback_strategy decision.

    Grounded in the deployment_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"rollback_strategy": bool, "reason": str}``.
    """
    if ok:
        return {"rollback_strategy": True, "reason": "Plan a rollback path (traffic switch or image revert) before release"}
    return {"rollback_strategy": False, "reason": "the rollback_strategy idiom is not satisfied"}
def deployment_patterns_anti_running_as_root_decision(clean: bool) -> dict:
    """Decide the deployment_patterns anti-running_as_root decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: running containers as root"}
    return {"clean": False, "reason": "anti-pattern present: running containers as root"}
def deployment_patterns_anti_latest_tags_decision(clean: bool) -> dict:
    """Decide the deployment_patterns anti-latest_tags decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: using :latest base image tags"}
    return {"clean": False, "reason": "anti-pattern present: using :latest base image tags"}
def deployment_patterns_anti_single_copy_layer_decision(clean: bool) -> dict:
    """Decide the deployment_patterns anti-single_copy_layer decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: copying the entire repo in one COPY layer"}
    return {"clean": False, "reason": "anti-pattern present: copying the entire repo in one COPY layer"}
def deployment_patterns_anti_dev_deps_in_prod_decision(clean: bool) -> dict:
    """Decide the deployment_patterns anti-dev_deps_in_prod decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: installing dev dependencies in the production image"}
    return {"clean": False, "reason": "anti-pattern present: installing dev dependencies in the production image"}
def deployment_patterns_anti_secrets_in_image_decision(clean: bool) -> dict:
    """Decide the deployment_patterns anti-secrets_in_image decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: storing secrets in the image via ENV/ARG"}
    return {"clean": False, "reason": "anti-pattern present: storing secrets in the image via ENV/ARG"}
def deployment_patterns_anti_missing_healthcheck_decision(clean: bool) -> dict:
    """Decide the deployment_patterns anti-missing_healthcheck decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Dockerfile without a HEALTHCHECK instruction"}
    return {"clean": False, "reason": "anti-pattern present: Dockerfile without a HEALTHCHECK instruction"}
def deployment_patterns_anti_no_rollback_strategy_decision(clean: bool) -> dict:
    """Decide the deployment_patterns anti-no_rollback_strategy decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: deploy flow without a rollback plan"}
    return {"clean": False, "reason": "anti-pattern present: deploy flow without a rollback plan"}
def deployment_patterns_anti_backward_incompatible_rolling_decision(clean: bool) -> dict:
    """Decide the deployment_patterns anti-backward_incompatible_rolling decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: rolling deploy with backward-incompatible changes"}
    return {"clean": False, "reason": "anti-pattern present: rolling deploy with backward-incompatible changes"}


@dataclass(frozen=True)
class DeploymentReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_deployment_code(code: str) -> DeploymentReview:
    area = classify_pattern_area(code)
    return DeploymentReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: DeploymentReview) -> str:
    lines = ["# Deployment Pattern Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
