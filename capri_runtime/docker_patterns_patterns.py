"""Docker Patterns patterns core (S678).

Deterministic, stdlib-only model of ECC's `docker-patterns` skill: Docker and Docker Compose patterns for image builds, compose orchestration, volume management, container security, networking, and multi-stage builds The adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented anti-patterns
  (compose_in_prod, ephemeral_data, root_container, latest_tag, missing_healthcheck, host_network);
* ``DockerPatternsReview`` / ``review_docker_patterns_code(code)`` -> a deterministic review;
  ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
"AREA_IMAGE", "AREA_COMPOSE", "AREA_VOLUMES", "AREA_SECURITY", "AREA_NETWORK", "AREA_STAGING",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "DockerPatternsReview", "review_docker_patterns_code", "format_review",
"docker_patterns_patterns_image_build_decision", "docker_patterns_patterns_compose_orchestration_decision", "docker_patterns_patterns_volume_management_decision", "docker_patterns_patterns_security_hardening_decision", "docker_patterns_patterns_networking_decision", "docker_patterns_patterns_multi_stage_builds_decision", "docker_patterns_patterns_anti_compose_in_prod_decision", "docker_patterns_patterns_anti_ephemeral_data_decision", "docker_patterns_patterns_anti_root_container_decision", "docker_patterns_patterns_anti_latest_tag_decision", "docker_patterns_patterns_anti_missing_healthcheck_decision", "docker_patterns_patterns_anti_host_network_decision", ]

AREA_IMAGE = "image_build"
AREA_COMPOSE = "compose_orchestration"
AREA_VOLUMES = "volume_management"
AREA_SECURITY = "security_hardening"
AREA_NETWORK = "networking"
AREA_STAGING = "multi_stage_builds"

PATTERN_AREAS: Dict[str, str] = {
    AREA_IMAGE: 'Image build: multi-stage Dockerfiles, base image selection, and layer optimization',
    AREA_COMPOSE: 'Compose orchestration: service definitions, dependencies, and healthchecks',
    AREA_VOLUMES: 'Volume management: named volumes, bind mounts, and data persistence',
    AREA_SECURITY: 'Security hardening: non-root users, distroless images, and secret handling',
    AREA_NETWORK: 'Networking: custom networks, service discovery, and port mapping',
    AREA_STAGING: 'Multi-stage builds: separating build and runtime environments',
}

IDIOMS: Dict[str, str] = {
    AREA_IMAGE: 'Build multi-stage images with slim base images',
    AREA_COMPOSE: 'Define compose services with explicit dependencies and healthchecks',
    AREA_VOLUMES: 'Use named volumes for persistent data',
    AREA_SECURITY: 'Run containers as non-root with distroless runtime images',
    AREA_NETWORK: 'Use custom compose networks for service isolation',
    AREA_STAGING: 'Separate build and runtime stages to minimize image size',
}

ANTI_PATTERNS: Dict[str, str] = {
    'compose_in_prod': 'Use docker compose in production without orchestration',
    'ephemeral_data': 'Store data in containers without volumes',
    'root_container': 'Run containers as root',
    'latest_tag': 'Use latest base image tags',
    'missing_healthcheck': 'Omit healthcheck from the Dockerfile',
    'host_network': 'Use host networking mode',
}

def _check_compose_in_prod(code: str) -> bool:
    if not re.search(r"docker\ compose\ used\ in\ production\ without\ proper\ orchestration", code, re.IGNORECASE):
        return False
    return not re.search(r"\bproduction\ orchestrated\ with\ kubernetes\ ecs\ or\ swarm\b", code, re.IGNORECASE)

def _check_ephemeral_data(code: str) -> bool:
    if not re.search(r"data\ stored\ in\ containers\ without\ persistent\ volumes", code, re.IGNORECASE):
        return False
    return not re.search(r"\bdata\ persisted\ through\ named\ volumes\b", code, re.IGNORECASE)

def _check_root_container(code: str) -> bool:
    if not re.search(r"containers\ running\ as\ root\ user", code, re.IGNORECASE):
        return False
    return not re.search(r"\bcontainers\ running\ as\ a\ non-root\ user\b", code, re.IGNORECASE)

def _check_latest_tag(code: str) -> bool:
    if not re.search(r"latest\ base\ image\ tags\ used\ instead\ of\ pinned\ versions", code, re.IGNORECASE):
        return False
    return not re.search(r"\bpinned\ base\ image\ versions\ used\ in\ the\ dockerfile\b", code, re.IGNORECASE)

def _check_missing_healthcheck(code: str) -> bool:
    if not re.search(r"healthcheck\ instruction\ omitted\ from\ the\ dockerfile", code, re.IGNORECASE):
        return False
    return not re.search(r"\bhealthcheck\ instruction\ included\ in\ the\ dockerfile\b", code, re.IGNORECASE)

def _check_host_network(code: str) -> bool:
    if not re.search(r"host\ networking\ mode\ used\ in\ container\ configuration", code, re.IGNORECASE):
        return False
    return not re.search(r"\bcustom\ bridge\ networks\ used\ for\ service\ isolation\b", code, re.IGNORECASE)


_ANTI_CHECKS = {
    'compose_in_prod': _check_compose_in_prod,
    'ephemeral_data': _check_ephemeral_data,
    'root_container': _check_root_container,
    'latest_tag': _check_latest_tag,
    'missing_healthcheck': _check_missing_healthcheck,
    'host_network': _check_host_network
}

_CLASSIFY_SIGNALS = {
    AREA_IMAGE: ['image build', 'multi-stage dockerfile', 'base image', 'layer optimization'],
    AREA_COMPOSE: ['compose orchestration', 'service definitions', 'compose dependencies', 'healthchecks'],
    AREA_VOLUMES: ['volume management', 'named volumes', 'bind mounts', 'data persistence'],
    AREA_SECURITY: ['security hardening', 'non-root', 'distroless', 'secret handling'],
    AREA_NETWORK: ['networking', 'custom networks', 'service discovery', 'port mapping'],
    AREA_STAGING: ['multi-stage builds', 'build and runtime stages', 'minimize image size'],
}


def classify_pattern_area(concern: str) -> str:
    """Return the canonical area for a concern string."""
    c = concern.strip().lower()
    for area in (AREA_IMAGE, AREA_COMPOSE, AREA_VOLUMES, AREA_SECURITY, AREA_NETWORK, AREA_STAGING):
        for sig in _CLASSIFY_SIGNALS[area]:
            if sig in c:
                return area
    return AREA_IMAGE


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_IMAGE])


def detect_anti_pattern(code: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            hits.append(name)
    return sorted(hits)


def docker_patterns_patterns_image_build_decision(ok: bool) -> dict:
    """Decide the image_build decision.

    Grounded in the docker_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"image_build": bool, "reason": str}``.
    """
    if ok:
        return {"image_build": True, "reason": "Build multi-stage images with slim base images"}
    return {"image_build": False, "reason": "the image_build idiom is not satisfied"}
def docker_patterns_patterns_compose_orchestration_decision(ok: bool) -> dict:
    """Decide the compose_orchestration decision.

    Grounded in the docker_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"compose_orchestration": bool, "reason": str}``.
    """
    if ok:
        return {"compose_orchestration": True, "reason": "Define compose services with explicit dependencies and healthchecks"}
    return {"compose_orchestration": False, "reason": "the compose_orchestration idiom is not satisfied"}
def docker_patterns_patterns_volume_management_decision(ok: bool) -> dict:
    """Decide the volume_management decision.

    Grounded in the docker_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"volume_management": bool, "reason": str}``.
    """
    if ok:
        return {"volume_management": True, "reason": "Use named volumes for persistent data"}
    return {"volume_management": False, "reason": "the volume_management idiom is not satisfied"}
def docker_patterns_patterns_security_hardening_decision(ok: bool) -> dict:
    """Decide the security_hardening decision.

    Grounded in the docker_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"security_hardening": bool, "reason": str}``.
    """
    if ok:
        return {"security_hardening": True, "reason": "Run containers as non-root with distroless runtime images"}
    return {"security_hardening": False, "reason": "the security_hardening idiom is not satisfied"}
def docker_patterns_patterns_networking_decision(ok: bool) -> dict:
    """Decide the networking decision.

    Grounded in the docker_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"networking": bool, "reason": str}``.
    """
    if ok:
        return {"networking": True, "reason": "Use custom compose networks for service isolation"}
    return {"networking": False, "reason": "the networking idiom is not satisfied"}
def docker_patterns_patterns_multi_stage_builds_decision(ok: bool) -> dict:
    """Decide the multi_stage_builds decision.

    Grounded in the docker_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"multi_stage_builds": bool, "reason": str}``.
    """
    if ok:
        return {"multi_stage_builds": True, "reason": "Separate build and runtime stages to minimize image size"}
    return {"multi_stage_builds": False, "reason": "the multi_stage_builds idiom is not satisfied"}
def docker_patterns_patterns_anti_compose_in_prod_decision(clean: bool) -> dict:
    """Decide the docker_patterns_patterns anti-compose_in_prod decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Use docker compose in production without orchestration"}
    return {"clean": False, "reason": "anti-pattern present: Use docker compose in production without orchestration"}
def docker_patterns_patterns_anti_ephemeral_data_decision(clean: bool) -> dict:
    """Decide the docker_patterns_patterns anti-ephemeral_data decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Store data in containers without volumes"}
    return {"clean": False, "reason": "anti-pattern present: Store data in containers without volumes"}
def docker_patterns_patterns_anti_root_container_decision(clean: bool) -> dict:
    """Decide the docker_patterns_patterns anti-root_container decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Run containers as root"}
    return {"clean": False, "reason": "anti-pattern present: Run containers as root"}
def docker_patterns_patterns_anti_latest_tag_decision(clean: bool) -> dict:
    """Decide the docker_patterns_patterns anti-latest_tag decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Use latest base image tags"}
    return {"clean": False, "reason": "anti-pattern present: Use latest base image tags"}
def docker_patterns_patterns_anti_missing_healthcheck_decision(clean: bool) -> dict:
    """Decide the docker_patterns_patterns anti-missing_healthcheck decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Omit healthcheck from the Dockerfile"}
    return {"clean": False, "reason": "anti-pattern present: Omit healthcheck from the Dockerfile"}
def docker_patterns_patterns_anti_host_network_decision(clean: bool) -> dict:
    """Decide the docker_patterns_patterns anti-host_network decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Use host networking mode"}
    return {"clean": False, "reason": "anti-pattern present: Use host networking mode"}


@dataclass(frozen=True)
class DockerPatternsReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_docker_patterns_code(code: str) -> DockerPatternsReview:
    area = classify_pattern_area(code)
    return DockerPatternsReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: DockerPatternsReview) -> str:
    lines = ["# Docker Patterns Review", ""]
    lines.append(f"area: {review.area}")
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    else:
        lines.append("anti-patterns: none")
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
