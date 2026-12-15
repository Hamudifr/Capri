"""Routing security (S132): BGP-route modeling, route-origin
validation, hijack detection, and routing-protocol risk scoring.

A dependency-free reference model of the routing-security layer,
encoded as tested primitives (stdlib only) so it can be trained
against offline.

Covers:
- Route announcements: prefix, origin AS, path, and validity
- Route-origin validation: RPKI/ROV-style validation states
- Prefix ownership: known-prefix registry for hijack detection
- Hijack detection: unexpected-origin and path-anomaly detection
- Rogue-router detection: protocol-violation signals
- Routing risk scoring: validation, hijack, and rogue factors
"""

from __future__ import annotations

import ipaddress
from dataclasses import dataclass, field

__all__ = [
    "RoutingSecurityError",
    "RouteAnnouncement",
    "PrefixRegistry",
    "ValidationVerdict",
    "validate_route",
    "HijackVerdict",
    "detect_hijack",
    "RogueVerdict",
    "detect_rogue",
    "RoutingRisk",
    "score_routing_risk",
]


class RoutingSecurityError(Exception):
    """Raised on invalid routing-security inputs."""


@dataclass
class RouteAnnouncement:
    """A BGP-style route announcement."""

    prefix: str
    origin_as: int
    path: list[int] = field(default_factory=list)
    validated: bool = False

    def __post_init__(self) -> None:
        try:
            ipaddress.ip_network(self.prefix, strict=False)
        except ValueError as exc:
            raise RoutingSecurityError(
                f"invalid prefix: {self.prefix}") from exc
        if self.origin_as < 0:
            raise RoutingSecurityError("invalid origin AS")


@dataclass
class PrefixRegistry:
    """A registry of expected prefix owners."""

    owners: dict[str, int] = field(default_factory=dict)

    def register(self, prefix: str, owner_as: int) -> None:
        self.owners[prefix] = owner_as

    def owner_of(self, prefix: str) -> int | None:
        return self.owners.get(prefix)


@dataclass
class ValidationVerdict:
    """Result of route-origin validation."""

    valid: bool
    state: str


def validate_route(route: RouteAnnouncement) -> ValidationVerdict:
    """Validate a route's origin state (ROV-style)."""
    if route.validated:
        return ValidationVerdict(True, "rpki-valid")
    return ValidationVerdict(False, "unvalidated")


@dataclass
class HijackVerdict:
    """Result of hijack detection."""

    hijacked: bool
    reasons: list[str] = field(default_factory=list)


def detect_hijack(route: RouteAnnouncement,
                  registry: PrefixRegistry) -> HijackVerdict:
    """Detect route hijacks from origin mismatches."""
    reasons: list[str] = []
    owner = registry.owner_of(route.prefix)
    if owner is not None and owner != route.origin_as:
        reasons.append("origin-mismatch")
    if len(route.path) > 6:
        reasons.append("suspicious-path-length")
    return HijackVerdict(bool(reasons), reasons)


@dataclass
class RogueVerdict:
    """Result of rogue-router detection."""

    rogue: bool
    reasons: list[str] = field(default_factory=list)


def detect_rogue(routes: list[RouteAnnouncement]) -> RogueVerdict:
    """Detect rogue-router signals: mass announcements and
    validation absence."""
    reasons: list[str] = []
    if len(routes) > 100:
        reasons.append("mass-announcements")
    if routes and not any(r.validated for r in routes):
        reasons.append("all-unvalidated")
    return RogueVerdict(bool(reasons), reasons)


@dataclass
class RoutingRisk:
    """A routing-risk assessment."""

    score: float
    level: str
    factors: list[str] = field(default_factory=list)


def score_routing_risk(routes: list[RouteAnnouncement],
                       registry: PrefixRegistry) -> RoutingRisk:
    """Score routing risk from validation, hijack, and rogue
    signals."""
    score = 0.0
    factors: list[str] = []
    hijacked = 0
    for route in routes:
        verdict = detect_hijack(route, registry)
        if verdict.hijacked:
            hijacked += 1
            if "origin-mismatch" in verdict.reasons:
                factors.append(f"hijack:{route.prefix}")
    score += min(hijacked * 30.0, 60.0)
    unvalidated = sum(1 for r in routes
                      if not validate_route(r).valid)
    score += min(unvalidated * 10.0, 30.0)
    if unvalidated:
        factors.append("unvalidated-routes")
    rogue = detect_rogue(routes)
    if rogue.rogue:
        score += 10.0
        factors.extend(rogue.reasons)
    score = min(score, 100.0)
    if score >= 70:
        level = "critical"
    elif score >= 40:
        level = "high"
    elif score >= 20:
        level = "medium"
    else:
        level = "low"
    return RoutingRisk(score, level, factors)
