"""Deployment Patterns patterns core (S676).

Deterministic, stdlib-only model of ECC's `deployment-patterns` skill: production deployment patterns covering strategy choice, multi-stage Dockerfiles, health checks, environment config, rollback, and readiness The adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented anti-patterns
  (latest_tags, root_container, no_healthcheck, secrets_in_image, no_rollback_plan, blue_green_no_verify);
* ``DeploymentPatternsReview`` / ``review_deployment_patterns_code(code)`` -> a deterministic review;
  ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
"AREA_STRATEGY", "AREA_DOCKERFILE", "AREA_HEALTH", "AREA_ENV", "AREA_ROLLBACK", "AREA_READY",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "DeploymentPatternsReview", "review_deployment_patterns_code", "format_review",
]

AREA_STRATEGY = "deploy_strategy"
AREA_DOCKERFILE = "dockerfile"
AREA_HEALTH = "health_checks"
AREA_ENV = "environment_config"
AREA_ROLLBACK = "rollback_checklist"
AREA_READY = "readiness_checklist"

PATTERN_AREAS: Dict[str, str] = {
    AREA_STRATEGY: 'Deploy strategy: choose rolling, blue-green, or canary strategy',
    AREA_DOCKERFILE: 'Dockerfile: build a multi-stage Dockerfile for the app',
    AREA_HEALTH: 'Health checks: add health checks and readiness probes',
    AREA_ENV: 'Environment config: configure environment-specific settings',
    AREA_ROLLBACK: 'Rollback checklist: prepare the rollback checklist before release',
    AREA_READY: 'Readiness checklist: run the production readiness checklist',
}

IDIOMS: Dict[str, str] = {
    AREA_STRATEGY: 'Choose a rolling, blue-green, or canary strategy',
    AREA_DOCKERFILE: 'Build a multi-stage Dockerfile for the app',
    AREA_HEALTH: 'Add health checks and readiness probes',
    AREA_ENV: 'Configure environment-specific settings',
    AREA_ROLLBACK: 'Prepare the rollback checklist before release',
    AREA_READY: 'Run the production readiness checklist',
}

ANTI_PATTERNS: Dict[str, str] = {
    'latest_tags': 'Use latest image tags instead of pinned versions',
    'root_container': 'Run containers as root in the production image',
    'no_healthcheck': 'Omit the healthcheck instruction from the Dockerfile',
    'secrets_in_image': 'Store secrets inside the container image',
    'no_rollback_plan': 'Deploy a release without a rollback plan',
    'blue_green_no_verify': 'Switch blue-green traffic without verification',
}

def _check_latest_tags(code: str) -> bool:
    if not re.search(r"latest\ image\ tags\ used\ instead\ of\ pinned\ versions", code, re.IGNORECASE):
        return False
    return not re.search(r"\bspecific\ version\ tags\ used\ in\ dockerfiles\b", code, re.IGNORECASE)

def _check_root_container(code: str) -> bool:
    if not re.search(r"containers\ running\ as\ root\ in\ the\ production\ image", code, re.IGNORECASE):
        return False
    return not re.search(r"\bcontainers\ running\ as\ a\ non\-root\ user\b", code, re.IGNORECASE)

def _check_no_healthcheck(code: str) -> bool:
    if not re.search(r"the\ healthcheck\ instruction\ omitted\ from\ the\ dockerfile", code, re.IGNORECASE):
        return False
    return not re.search(r"\bhealthcheck\ instruction\ included\ in\ the\ dockerfile\b", code, re.IGNORECASE)

def _check_secrets_in_image(code: str) -> bool:
    if not re.search(r"secrets\ stored\ inside\ the\ container\ image", code, re.IGNORECASE):
        return False
    return not re.search(r"\bsecrets\ kept\ in\ env\ vars\ or\ a\ secrets\ manager\b", code, re.IGNORECASE)

def _check_no_rollback_plan(code: str) -> bool:
    if not re.search(r"a\ release\ deployed\ without\ a\ rollback\ plan", code, re.IGNORECASE):
        return False
    return not re.search(r"\brollback\ plan\ documented\ before\ the\ release\b", code, re.IGNORECASE)

def _check_blue_green_no_verify(code: str) -> bool:
    if not re.search(r"blue\-green\ traffic\ switched\ without\ verification", code, re.IGNORECASE):
        return False
    return not re.search(r"\bgreen\ environment\ verified\ before\ traffic\ switch\b", code, re.IGNORECASE)


_ANTI_CHECKS = {
    'latest_tags': _check_latest_tags,
    'root_container': _check_root_container,
    'no_healthcheck': _check_no_healthcheck,
    'secrets_in_image': _check_secrets_in_image,
    'no_rollback_plan': _check_no_rollback_plan,
    'blue_green_no_verify': _check_blue_green_no_verify
}

_CLASSIFY_SIGNALS = {
    AREA_STRATEGY: ['blue-green, or canary', 'rolling, blue-green'],
    AREA_DOCKERFILE: ['multi-stage dockerfile', 'dockerfile for'],
    AREA_HEALTH: ['health checks and', 'readiness probes'],
    AREA_ENV: ['environment-specific', 'configure environment'],
    AREA_ROLLBACK: ['rollback checklist', 'before release'],
    AREA_READY: ['production readiness', 'readiness checklist'],
}


def classify_pattern_area(concern: str) -> str:
    """Return the canonical area for a concern string."""
    c = concern.strip().lower()
    for area in (AREA_STRATEGY, AREA_DOCKERFILE, AREA_HEALTH, AREA_ENV, AREA_ROLLBACK, AREA_READY):
        for sig in _CLASSIFY_SIGNALS[area]:
            if sig in c:
                return area
    return AREA_STRATEGY


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_STRATEGY])


def detect_anti_pattern(code: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            hits.append(name)
    return sorted(hits)


@dataclass(frozen=True)
class DeploymentPatternsReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_deployment_patterns_code(code: str) -> DeploymentPatternsReview:
    area = classify_pattern_area(code)
    return DeploymentPatternsReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: DeploymentPatternsReview) -> str:
    lines = ["# Deployment Patterns Review", ""]
    lines.append(f"area: {review.area}")
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    else:
        lines.append("anti-patterns: none")
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
