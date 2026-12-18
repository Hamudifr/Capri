"""Deterministic pattern rules for the uncloud skill (S651).

Adopts the uncloud ECC skill: managing decentralised private-cloud
clusters — Docker daemons over WireGuard with Caddy fronting them and
comprehensive agent control over machine, service, image, volume,
network, and DNS operations.
"""

import re
from dataclasses import dataclass
from typing import Dict, Tuple

__all__ = [
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "AREA_CLI", "AREA_MACHINES", "AREA_SERVICES", "AREA_NETWORK",
    "AREA_COMPOSE", "AREA_DNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "UncloudReview", "review_uncloud_code", "format_review",
"uncloud_patterns_cli_entrypoints_decision", "uncloud_patterns_machine_lifecycle_decision", "uncloud_patterns_service_lifecycle_decision", "uncloud_patterns_network_exposure_decision", "uncloud_patterns_compose_extensions_decision", "uncloud_patterns_dns_provisioning_decision", "uncloud_patterns_anti_caddyfile_edited_directly_decision", "uncloud_patterns_anti_raw_docker_commands_decision", "uncloud_patterns_anti_bad_port_syntax_decision", "uncloud_patterns_anti_immutable_redeploy_decision", "uncloud_patterns_anti_missing_extensions_decision", "uncloud_patterns_anti_dns_placeholder_missing_decision", ]

AREA_CLI = "cli_entrypoints"
AREA_MACHINES = "machine_lifecycle"
AREA_SERVICES = "service_lifecycle"
AREA_NETWORK = "network_exposure"
AREA_COMPOSE = "compose_extensions"
AREA_DNS = "dns_provisioning"

PATTERN_AREAS: Dict[str, str] = {
    AREA_CLI: "CLI entrypoints: use the uc CLI for every resource operation instead of direct host manipulation",
    AREA_MACHINES: "Machine lifecycle: peer, connect, and inventory clusters before deploying services",
    AREA_SERVICES: "Service lifecycle: port and publish services through uc, and manage via service names",
    AREA_NETWORK: "Network exposure: publish ports via uc with exact [host:]port/proto syntax",
    AREA_COMPOSE: "Compose extensions: x-ports, x-caddy, and x-machines for a single deployable unit",
    AREA_DNS: "DNS provisioning: Caddyfile templates with placeholders, never hand-written Caddy configs",
}

IDIOMS: Dict[str, str] = {
    AREA_CLI: "Use the uc CLI for every resource operation instead of direct host manipulation",
    AREA_MACHINES: "Peer, connect, and inventory clusters before deploying services",
    AREA_SERVICES: "Publish and manage services through uc and service names",
    AREA_NETWORK: "Publish ports via uc with exact [host:]port/proto syntax",
    AREA_COMPOSE: "Declare x-ports, x-caddy, and x-machines for a single deployable unit",
    AREA_DNS: "Generate Caddyfile templates with placeholders; never hand-write Caddy configs",
}


def _caddyfile_edited_directly(code: str) -> bool:
    return bool(re.search(r"(?i)(caddy|config)", code)) and bool(
        re.search(r"(?i)(caddyfile.*edited.*directly|caddy.*config.*hand.?written|caddyfile.*modified.*directly)", code)
    ) and not bool(re.search(r"(?i)(caddy.*generated|template.*generated)", code))


def _raw_docker_commands(code: str) -> bool:
    return bool(re.search(r"(?i)(docker|container|uc)", code)) and bool(
        re.search(r"(?i)(raw.*docker.*commands|docker.*instead.*of.*uc|docker.*run.*instead.*of.*uc.*service)", code)
    ) and not bool(re.search(r"(?i)(uc.*service.*create|managed.*through.*uc)", code))


def _bad_port_syntax(code: str) -> bool:
    return bool(re.search(r"(?i)(port|publish)", code)) and bool(
        re.search(r"(?i)(bad.*port.*syntax|port.*syntax.*unsupported|port.*range.*published)", code)
    ) and not bool(re.search(r"(?i)(host.port.*proto|valid.*port.*syntax)", code))


def _immutable_redeploy(code: str) -> bool:
    return bool(re.search(r"(?i)(image|redeploy|mutable)", code)) and bool(
        re.search(r"(?i)(mutable.*tag.*redeploy|redeploy.*without.*immutable|mutable.*image.*tag.*used)", code)
    ) and not bool(re.search(r"(?i)(digest.*pinned|immutable.*tag)", code))


def _missing_extensions(code: str) -> bool:
    return bool(re.search(r"(?i)(compose|extension|x-)", code)) and bool(
        re.search(r"(?i)(missing.*x-extensions|extensions.*skipped|x-ports.*omitted|x-caddy.*omitted)", code)
    ) and not bool(re.search(r"(?i)(x-ports.*declared|extensions.*defined)", code))


def _dns_placeholder_missing(code: str) -> bool:
    return bool(re.search(r"(?i)(dns|placeholder|domain)", code)) and bool(
        re.search(r"(?i)(dns.*placeholder.*missing|placeholder.*not.*substituted|domain.*empty)", code)
    ) and not bool(re.search(r"(?i)(placeholder.*substituted|domain.*resolved)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "caddyfile_edited_directly": "The Caddyfile is edited directly instead of using generated templates",
    "raw_docker_commands": "Raw docker commands run instead of uc-managed operations",
    "bad_port_syntax": "Port publishing uses a range or bad syntax instead of one port/proto per flag",
    "immutable_redeploy": "A mutable image tag is redeployed instead of immutable tags or digests",
    "missing_extensions": "The compose file omits the required x-ports, x-caddy, or x-machines extensions",
    "dns_placeholder_missing": "DNS placeholder substitution is missing, leaving empty domain values",
}

_ANTI_CHECKS = {
    "caddyfile_edited_directly": _caddyfile_edited_directly,
    "raw_docker_commands": _raw_docker_commands,
    "bad_port_syntax": _bad_port_syntax,
    "immutable_redeploy": _immutable_redeploy,
    "missing_extensions": _missing_extensions,
    "dns_placeholder_missing": _dns_placeholder_missing,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_CLI: ("cli", "uc", "entrypoint", "command"),
        AREA_MACHINES: ("machine", "cluster", "peer", "daemon"),
        AREA_SERVICES: ("service", "port.*publish", "restart"),
        AREA_NETWORK: ("network", "port", "wireguard", "exposure"),
        AREA_COMPOSE: ("compose", "extension", "x-ports", "x-caddy"),
        AREA_DNS: ("dns", "domain", "caddyfile", "placeholder"),
    }
    for area in (AREA_CLI, AREA_MACHINES, AREA_SERVICES, AREA_NETWORK,
                 AREA_COMPOSE, AREA_DNS):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_CLI


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_CLI])


def detect_anti_pattern(code: str) -> Tuple[str, ...]:
    return tuple(
        name for name, check in _ANTI_CHECKS.items() if check(code)
    )


def uncloud_patterns_cli_entrypoints_decision(ok: bool) -> dict:
    """Decide the cli_entrypoints decision.

    Grounded in the uncloud_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"cli_entrypoints": bool, "reason": str}``.
    """
    if ok:
        return {"cli_entrypoints": True, "reason": "Use the uc CLI for every resource operation instead of direct host manipulation"}
    return {"cli_entrypoints": False, "reason": "the cli_entrypoints idiom is not satisfied"}
def uncloud_patterns_machine_lifecycle_decision(ok: bool) -> dict:
    """Decide the machine_lifecycle decision.

    Grounded in the uncloud_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"machine_lifecycle": bool, "reason": str}``.
    """
    if ok:
        return {"machine_lifecycle": True, "reason": "Peer, connect, and inventory clusters before deploying services"}
    return {"machine_lifecycle": False, "reason": "the machine_lifecycle idiom is not satisfied"}
def uncloud_patterns_service_lifecycle_decision(ok: bool) -> dict:
    """Decide the service_lifecycle decision.

    Grounded in the uncloud_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"service_lifecycle": bool, "reason": str}``.
    """
    if ok:
        return {"service_lifecycle": True, "reason": "Publish and manage services through uc and service names"}
    return {"service_lifecycle": False, "reason": "the service_lifecycle idiom is not satisfied"}
def uncloud_patterns_network_exposure_decision(ok: bool) -> dict:
    """Decide the network_exposure decision.

    Grounded in the uncloud_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"network_exposure": bool, "reason": str}``.
    """
    if ok:
        return {"network_exposure": True, "reason": "Publish ports via uc with exact [host:]port/proto syntax"}
    return {"network_exposure": False, "reason": "the network_exposure idiom is not satisfied"}
def uncloud_patterns_compose_extensions_decision(ok: bool) -> dict:
    """Decide the compose_extensions decision.

    Grounded in the uncloud_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"compose_extensions": bool, "reason": str}``.
    """
    if ok:
        return {"compose_extensions": True, "reason": "Declare x-ports, x-caddy, and x-machines for a single deployable unit"}
    return {"compose_extensions": False, "reason": "the compose_extensions idiom is not satisfied"}
def uncloud_patterns_dns_provisioning_decision(ok: bool) -> dict:
    """Decide the dns_provisioning decision.

    Grounded in the uncloud_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"dns_provisioning": bool, "reason": str}``.
    """
    if ok:
        return {"dns_provisioning": True, "reason": "Generate Caddyfile templates with placeholders; never hand-write Caddy configs"}
    return {"dns_provisioning": False, "reason": "the dns_provisioning idiom is not satisfied"}
def uncloud_patterns_anti_caddyfile_edited_directly_decision(clean: bool) -> dict:
    """Decide the uncloud_patterns anti-caddyfile_edited_directly decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: The Caddyfile is edited directly instead of using generated templates"}
    return {"clean": False, "reason": "anti-pattern present: The Caddyfile is edited directly instead of using generated templates"}
def uncloud_patterns_anti_raw_docker_commands_decision(clean: bool) -> dict:
    """Decide the uncloud_patterns anti-raw_docker_commands decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Raw docker commands run instead of uc-managed operations"}
    return {"clean": False, "reason": "anti-pattern present: Raw docker commands run instead of uc-managed operations"}
def uncloud_patterns_anti_bad_port_syntax_decision(clean: bool) -> dict:
    """Decide the uncloud_patterns anti-bad_port_syntax decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Port publishing uses a range or bad syntax instead of one port/proto per flag"}
    return {"clean": False, "reason": "anti-pattern present: Port publishing uses a range or bad syntax instead of one port/proto per flag"}
def uncloud_patterns_anti_immutable_redeploy_decision(clean: bool) -> dict:
    """Decide the uncloud_patterns anti-immutable_redeploy decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: A mutable image tag is redeployed instead of immutable tags or digests"}
    return {"clean": False, "reason": "anti-pattern present: A mutable image tag is redeployed instead of immutable tags or digests"}
def uncloud_patterns_anti_missing_extensions_decision(clean: bool) -> dict:
    """Decide the uncloud_patterns anti-missing_extensions decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: The compose file omits the required x-ports, x-caddy, or x-machines extensions"}
    return {"clean": False, "reason": "anti-pattern present: The compose file omits the required x-ports, x-caddy, or x-machines extensions"}
def uncloud_patterns_anti_dns_placeholder_missing_decision(clean: bool) -> dict:
    """Decide the uncloud_patterns anti-dns_placeholder_missing decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: DNS placeholder substitution is missing, leaving empty domain values"}
    return {"clean": False, "reason": "anti-pattern present: DNS placeholder substitution is missing, leaving empty domain values"}


@dataclass(frozen=True)
class UncloudReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_uncloud_code(code: str) -> UncloudReview:
    area = classify_pattern_area(code)
    return UncloudReview(
        area=area,
        anti_patterns=detect_anti_pattern(code),
        idiom=select_idiom(area),
    )


def format_review(review: UncloudReview) -> str:
    lines = [
        "# Uncloud Review",
        "",
        f"- area: {review.area}",
        f"- idiom: {review.idiom}",
        f"- anti-patterns: {', '.join(review.anti_patterns) if review.anti_patterns else 'none'}",
    ]
    return "\n".join(lines)
