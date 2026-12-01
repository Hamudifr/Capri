"""Deployment strategy selection - rolling/blue-green/canary, deterministic.

ECC's ``deployment-patterns`` skill covers production deployment workflows,
containerization, health checks, and rollback strategies. Its buildable core is
the **deployment-strategy selection model**: choose between rolling (default,
backward-compatible), blue-green (instant rollback, 2x infra, critical
services), and canary (gradual traffic percentage, high-traffic or risky
changes) based on the service's criticality, the change's risk, and whether
traffic-splitting infrastructure is available.

This module turns that into a deterministic model. `Strategy` names the three
strategies. `select_strategy` decides a strategy from: `critical` (whether the
service is critical / zero-tolerance for issues), `risk` (the change's risk:
low / medium / high), and `traffic_splitting` (whether canary infrastructure is
available). The decision is:

- a critical service -> BLUE_GREEN (instant switch-back, clean cutover);
- otherwise a high-risk change -> CANARY when traffic-splitting is available
  (catch issues with real traffic before full rollout), else BLUE_GREEN;
- otherwise -> ROLLING (the default for backward-compatible changes).

`rollback_mode` returns the rollback mechanism for a strategy: BLUE_GREEN
switches traffic back instantly, CANARY re-routes traffic away from the
canary, and ROLLING re-deploys the previous version progressively.
`DeploymentPlan` carries the chosen strategy, its rollback mode, and the
rationale, so "which deployment strategy should I use, and how do I roll it
back?" becomes a computed decision rather than a rule of thumb.

Deterministic, offline, stdlib-only.
"""
from __future__ import annotations

from dataclasses import dataclass


class DeploymentStrategyError(ValueError):
    """deployment-patterns input violates the contract."""


ROLLING = "rolling"
BLUE_GREEN = "blue-green"
CANARY = "canary"
STRATEGIES = (ROLLING, BLUE_GREEN, CANARY)

RISKS = ("low", "medium", "high")

_ROLLBACK = {
    ROLLING: "progressive re-deploy of the previous version",
    BLUE_GREEN: "instant traffic switch-back to the previous environment",
    CANARY: "traffic re-route away from the canary",
}


@dataclass(frozen=True, slots=True)
class DeploymentPlan:
    """The chosen deployment strategy, its rollback mode, and rationale."""

    strategy: str
    rollback: str
    rationale: str

    @property
    def rollback_mode(self) -> str:
        return self.rollback


def rollback_mode(strategy: str) -> str:
    """The rollback mechanism for a strategy."""
    if strategy not in STRATEGIES:
        raise DeploymentStrategyError(
            f"strategy must be one of {STRATEGIES}")
    return _ROLLBACK[strategy]


def select_strategy(critical, risk, traffic_splitting) -> DeploymentPlan:
    """Select a deployment strategy from criticality, risk, and infra.

    ``critical`` is a bool (zero-tolerance service); ``risk`` is one of
    low/medium/high; ``traffic_splitting`` is a bool (canary infra available).
    """
    if type(critical) is not bool:
        raise DeploymentStrategyError("critical must be a bool")
    if risk not in RISKS:
        raise DeploymentStrategyError(f"risk must be one of {RISKS}")
    if type(traffic_splitting) is not bool:
        raise DeploymentStrategyError("traffic_splitting must be a bool")

    if critical:
        return DeploymentPlan(
            BLUE_GREEN, rollback_mode(BLUE_GREEN),
            "critical service requires instant rollback and a clean cutover")
    if risk == "high":
        if traffic_splitting:
            return DeploymentPlan(
                CANARY, rollback_mode(CANARY),
                "high-risk change with traffic-splitting: canary first")
        return DeploymentPlan(
            BLUE_GREEN, rollback_mode(BLUE_GREEN),
            "high-risk change without canary infra: instant rollback")
    return DeploymentPlan(
        ROLLING, rollback_mode(ROLLING),
        "standard backward-compatible change: gradual rollout")
