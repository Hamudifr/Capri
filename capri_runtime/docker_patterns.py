"""Docker / Docker Compose patterns core (S401).

Deterministic, stdlib-only model of ECC's `docker-patterns` skill:
Docker Compose for local development, multi-stage Dockerfiles,
networking, volume strategies, container security, and debugging for
containerized development. The skill ships YAML/Dockerfile examples and
bash snippets; the adoptable deterministic core is the
**classification, idiom selection, anti-pattern detection, and review
machinery**:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> the pattern
  area a concern or code snippet belongs to;
* ``IDIOMS`` / ``select_idiom(area)`` -> the recommended technique for an
  area;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> detect documented
  anti-patterns (compose in production, data without volumes, running as
  root, :latest tag, giant all-in-one container, secrets in
  docker-compose.yml);
* ``DockerReview`` / ``review_docker_code(code)`` -> a deterministic
  review combining area classification, detected anti-patterns, and
  idiom recommendations;
* ``format_review(review)`` -> render the review report.

The Docker runtime is external; classification and detection are fully
deterministic and testable.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_COMPOSE", "AREA_DOCKERFILE", "AREA_NETWORKING",
    "AREA_VOLUMES", "AREA_SECURITY", "AREA_DEBUGGING",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "DockerReview", "review_docker_code", "format_review",
"docker_patterns_compose_decision", "docker_patterns_dockerfile_decision", "docker_patterns_networking_decision", "docker_patterns_volumes_decision", "docker_patterns_security_decision", "docker_patterns_debugging_decision", "docker_patterns_anti_compose_in_production_decision", "docker_patterns_anti_data_without_volumes_decision", "docker_patterns_anti_running_as_root_decision", "docker_patterns_anti_latest_tag_decision", "docker_patterns_anti_giant_container_decision", "docker_patterns_anti_secrets_in_compose_decision", ]

AREA_COMPOSE = "compose"
AREA_DOCKERFILE = "dockerfile"
AREA_NETWORKING = "networking"
AREA_VOLUMES = "volumes"
AREA_SECURITY = "security"
AREA_DEBUGGING = "debugging"

PATTERN_AREAS: Dict[str, str] = {
    AREA_COMPOSE: "docker-compose services, override files, dev vs prod targets",
    AREA_DOCKERFILE: "multi-stage Dockerfiles, non-root users, minimal images",
    AREA_NETWORKING: "service discovery, custom networks, exposing only needed ports",
    AREA_VOLUMES: "named, bind, and anonymous volume strategies",
    AREA_SECURITY: "Dockerfile hardening, compose security, secret management",
    AREA_DEBUGGING: "logs, exec, inspect, network diagnostics, cleanup",
}

# Recommended technique per area.
IDIOMS: Dict[str, str] = {
    AREA_COMPOSE: "Use multi-stage targets (dev/production), healthchecks, and explicit override files",
    AREA_DOCKERFILE: "Use a minimal base image, pin versions, run as non-root, and keep secrets out of layers",
    AREA_NETWORKING: "Use service names for discovery, custom networks, and expose only the ports needed",
    AREA_VOLUMES: "Use named volumes for data persistence and anonymous volumes to protect build cache",
    AREA_SECURITY: "Pin base images, drop capabilities, use read-only rootfs, and inject secrets at runtime",
    AREA_DEBUGGING: "Use compose logs/exec/ps and network inspect to diagnose, then prune unused resources",
}

# Anti-pattern -> detection predicate over code text.
def _compose_in_production(code: str) -> bool:
    return bool(re.search(r"docker\s+compose\s+up", code, re.IGNORECASE)) and bool(
        re.search(r"production|k8s|kubernetes|ecs|swarm", code, re.IGNORECASE)
    )


def _data_without_volumes(code: str) -> bool:
    return bool(re.search(r"(POSTGRES_DATA|DATA|/var/lib/postgresql|pgdata|persistent)", code, re.IGNORECASE)) and not bool(
        re.search(r"\bvolumes\s*:|:\s*/", code)
    )


def _running_as_root(code: str) -> bool:
    return bool(re.search(r"\bUSER\s+root\b", code, re.IGNORECASE)) and not bool(
        re.search(r"\bUSER\s+(?!root\b)\w+", code, re.IGNORECASE)
    )


def _latest_tag(code: str) -> bool:
    return bool(re.search(r"\bFROM\s+\S+:latest\b", code, re.IGNORECASE))


def _giant_container(code: str) -> bool:
    return bool(re.search(r"(one\s+giant|all\s+(services|processes)|monolith)", code, re.IGNORECASE))


def _secrets_in_compose(code: str) -> bool:
    return bool(re.search(r"\b(API_KEY|PASSWORD|SECRET|TOKEN)\s*=\s*(?:['\"][^'\"]+['\"]|[A-Za-z0-9_\-]+)", code, re.IGNORECASE)) and bool(
        re.search(r"docker-compose|compose", code, re.IGNORECASE)
    )


ANTI_PATTERNS: Dict[str, str] = {
    "compose_in_production": "using docker compose in production without orchestration",
    "data_without_volumes": "storing data in containers without volumes",
    "running_as_root": "running containers as root instead of a non-root user",
    "latest_tag": "using the :latest tag instead of pinning versions",
    "giant_container": "one giant container with all services",
    "secrets_in_compose": "putting secrets in docker-compose.yml",
}
_ANTI_CHECKS = {
    "compose_in_production": _compose_in_production,
    "data_without_volumes": _data_without_volumes,
    "running_as_root": _running_as_root,
    "latest_tag": _latest_tag,
    "giant_container": _giant_container,
    "secrets_in_compose": _secrets_in_compose,
}


def classify_pattern_area(concern: str) -> str:
    """Classify a concern or code snippet into a Docker pattern area.

    Matches keyword signals; defaults to compose for unrecognized input.
    """
    c = concern.strip().lower()
    signals = {
        AREA_COMPOSE: ("compose", "docker-compose", "override file", "healthcheck"),
        AREA_DOCKERFILE: ("dockerfile", "multi-stage", "from", "user ", "minimal image", "base image"),
        AREA_NETWORKING: ("networking", "service discovery", "custom network", "ports", "exposing"),
        AREA_VOLUMES: ("volume", "volumes", "named volume", "bind mount", "anonymous volume", "persistent"),
        AREA_SECURITY: ("security", "hardening", "non-root", "capabilities", "secret", "read-only"),
        AREA_DEBUGGING: ("debugging", "logs", "exec", "inspect", "network diagnostics", "prune"),
    }
    for area in (AREA_COMPOSE, AREA_DOCKERFILE, AREA_NETWORKING,
                 AREA_VOLUMES, AREA_SECURITY, AREA_DEBUGGING):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_COMPOSE


def select_idiom(area: str) -> str:
    """Return the recommended technique for a pattern area."""
    return IDIOMS.get(area, IDIOMS[AREA_COMPOSE])


def detect_anti_pattern(code: str) -> List[str]:
    """Detect documented Docker anti-patterns in code text."""
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


def docker_patterns_compose_decision(ok: bool) -> dict:
    """Decide the compose decision.

    Grounded in the docker_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"compose": bool, "reason": str}``.
    """
    if ok:
        return {"compose": True, "reason": "Use multi-stage targets (dev/production), healthchecks, and explicit override files"}
    return {"compose": False, "reason": "the compose idiom is not satisfied"}
def docker_patterns_dockerfile_decision(ok: bool) -> dict:
    """Decide the dockerfile decision.

    Grounded in the docker_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"dockerfile": bool, "reason": str}``.
    """
    if ok:
        return {"dockerfile": True, "reason": "Use a minimal base image, pin versions, run as non-root, and keep secrets out of layers"}
    return {"dockerfile": False, "reason": "the dockerfile idiom is not satisfied"}
def docker_patterns_networking_decision(ok: bool) -> dict:
    """Decide the networking decision.

    Grounded in the docker_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"networking": bool, "reason": str}``.
    """
    if ok:
        return {"networking": True, "reason": "Use service names for discovery, custom networks, and expose only the ports needed"}
    return {"networking": False, "reason": "the networking idiom is not satisfied"}
def docker_patterns_volumes_decision(ok: bool) -> dict:
    """Decide the volumes decision.

    Grounded in the docker_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"volumes": bool, "reason": str}``.
    """
    if ok:
        return {"volumes": True, "reason": "Use named volumes for data persistence and anonymous volumes to protect build cache"}
    return {"volumes": False, "reason": "the volumes idiom is not satisfied"}
def docker_patterns_security_decision(ok: bool) -> dict:
    """Decide the security decision.

    Grounded in the docker_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"security": bool, "reason": str}``.
    """
    if ok:
        return {"security": True, "reason": "Pin base images, drop capabilities, use read-only rootfs, and inject secrets at runtime"}
    return {"security": False, "reason": "the security idiom is not satisfied"}
def docker_patterns_debugging_decision(ok: bool) -> dict:
    """Decide the debugging decision.

    Grounded in the docker_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"debugging": bool, "reason": str}``.
    """
    if ok:
        return {"debugging": True, "reason": "Use compose logs/exec/ps and network inspect to diagnose, then prune unused resources"}
    return {"debugging": False, "reason": "the debugging idiom is not satisfied"}
def docker_patterns_anti_compose_in_production_decision(clean: bool) -> dict:
    """Decide the docker_patterns anti-compose_in_production decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: using docker compose in production without orchestration"}
    return {"clean": False, "reason": "anti-pattern present: using docker compose in production without orchestration"}
def docker_patterns_anti_data_without_volumes_decision(clean: bool) -> dict:
    """Decide the docker_patterns anti-data_without_volumes decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: storing data in containers without volumes"}
    return {"clean": False, "reason": "anti-pattern present: storing data in containers without volumes"}
def docker_patterns_anti_running_as_root_decision(clean: bool) -> dict:
    """Decide the docker_patterns anti-running_as_root decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: running containers as root instead of a non-root user"}
    return {"clean": False, "reason": "anti-pattern present: running containers as root instead of a non-root user"}
def docker_patterns_anti_latest_tag_decision(clean: bool) -> dict:
    """Decide the docker_patterns anti-latest_tag decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: using the :latest tag instead of pinning versions"}
    return {"clean": False, "reason": "anti-pattern present: using the :latest tag instead of pinning versions"}
def docker_patterns_anti_giant_container_decision(clean: bool) -> dict:
    """Decide the docker_patterns anti-giant_container decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: one giant container with all services"}
    return {"clean": False, "reason": "anti-pattern present: one giant container with all services"}
def docker_patterns_anti_secrets_in_compose_decision(clean: bool) -> dict:
    """Decide the docker_patterns anti-secrets_in_compose decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: putting secrets in docker-compose.yml"}
    return {"clean": False, "reason": "anti-pattern present: putting secrets in docker-compose.yml"}


@dataclass(frozen=True)
class DockerReview:
    """A deterministic Docker code review."""

    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_docker_code(code: str) -> DockerReview:
    """Review Docker code: classify the area, detect anti-patterns,
    recommend a technique."""
    area = classify_pattern_area(code)
    return DockerReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: DockerReview) -> str:
    """Render the Docker code review report."""
    lines = ["# Docker Pattern Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    if review.anti_patterns:
        lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}")
    else:
        lines.append("- anti-patterns: none")
    return "\n".join(lines) + "\n"
